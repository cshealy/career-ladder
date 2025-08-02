import pytest
from temporalio import activity
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from career_ladder.models import GuessInput, GuessResult
from career_ladder.workflows.career_ladder_workflow import (
    CareerLadderWorkflow,
    CareerLadderWorkflowInput,
    CareerLadderWorkflowResult,
)


# Mock activities for testing
@activity.defn(name="evaluate_guess")
async def mock_evaluate_guess(
    target_role: str, guess_input: GuessInput, attempts: int
) -> GuessResult:
    is_correct = guess_input.guess.lower() == target_role.lower()
    return GuessResult(
        correct=is_correct,
        feedback="Correct!" if is_correct else "Try again!",
        attempts_remaining=-1,
    )


@activity.defn(name="generate_hint")
async def mock_generate_hint(target_role: str, attempt_number: int) -> str:
    return f"💡 Hint: It starts with {target_role[0]}"


@pytest.mark.asyncio
async def test_workflow_correct_guess() -> None:
    """Test workflow with a correct guess."""
    async with (
        await WorkflowEnvironment.start_time_skipping() as env,
        Worker(
            env.client,
            task_queue="test-queue",
            workflows=[CareerLadderWorkflow],
            activities=[mock_evaluate_guess, mock_generate_hint],
        ),
    ):
        # Start the workflow
        handle = await env.client.start_workflow(
            CareerLadderWorkflow.run,
            CareerLadderWorkflowInput(target_role="Software Engineer"),
            id="test-workflow-1",
            task_queue="test-queue",
        )

        # Submit a correct guess
        await handle.signal(
            CareerLadderWorkflow.submit_guess, GuessInput(guess="Software Engineer")
        )

        # Get the result
        result = await handle.result()

        assert isinstance(result, CareerLadderWorkflowResult)
        assert result.success is True
        assert result.total_attempts == 1
        assert "Correct!" in result.final_feedback


@pytest.mark.asyncio
async def test_workflow_multiple_wrong_guesses() -> None:
    """Test workflow with multiple wrong guesses and hints."""
    async with (
        await WorkflowEnvironment.start_time_skipping() as env,
        Worker(
            env.client,
            task_queue="test-queue",
            workflows=[CareerLadderWorkflow],
            activities=[mock_evaluate_guess, mock_generate_hint],
        ),
    ):
        # Start the workflow
        handle = await env.client.start_workflow(
            CareerLadderWorkflow.run,
            CareerLadderWorkflowInput(target_role="DevOps Engineer"),
            id="test-workflow-2",
            task_queue="test-queue",
        )

        # Submit wrong guesses
        for i in range(3):
            await handle.signal(
                CareerLadderWorkflow.submit_guess, GuessInput(guess=f"Wrong Guess {i}")
            )
            await env.sleep(0.1)

        # Check that hint was generated after 3 attempts
        hint = await handle.query(CareerLadderWorkflow.get_last_hint)
        assert hint is not None
        assert "💡 Hint:" in hint

        # Submit correct guess
        await handle.signal(CareerLadderWorkflow.submit_guess, GuessInput(guess="DevOps Engineer"))

        result = await handle.result()
        assert result.success is True
        assert result.total_attempts == 4


@pytest.mark.asyncio
async def test_workflow_timeout() -> None:
    """Test workflow timeout after 2 minutes."""
    async with (
        await WorkflowEnvironment.start_time_skipping() as env,
        Worker(
            env.client,
            task_queue="test-queue",
            workflows=[CareerLadderWorkflow],
            activities=[mock_evaluate_guess, mock_generate_hint],
        ),
    ):
        # Start the workflow with short timeout
        handle = await env.client.start_workflow(
            CareerLadderWorkflow.run,
            CareerLadderWorkflowInput(target_role="Data Scientist", time_limit_seconds=5),
            id="test-workflow-3",
            task_queue="test-queue",
        )

        # Submit wrong guesses
        await handle.signal(CareerLadderWorkflow.submit_guess, GuessInput(guess="Data Analyst"))

        # Wait for timeout
        await env.sleep(6)

        # Get the result
        result = await handle.result()

        assert isinstance(result, CareerLadderWorkflowResult)
        assert result.success is False
        assert "Time's up!" in result.final_feedback
        assert "Data Scientist" in result.final_feedback


@pytest.mark.asyncio
async def test_workflow_queries() -> None:
    """Test workflow query methods."""
    async with (
        await WorkflowEnvironment.start_time_skipping() as env,
        Worker(
            env.client,
            task_queue="test-queue",
            workflows=[CareerLadderWorkflow],
            activities=[mock_evaluate_guess, mock_generate_hint],
        ),
    ):
        # Start the workflow
        handle = await env.client.start_workflow(
            CareerLadderWorkflow.run,
            CareerLadderWorkflowInput(target_role="Product Manager"),
            id="test-workflow-4",
            task_queue="test-queue",
        )

        # Submit a guess
        await handle.signal(CareerLadderWorkflow.submit_guess, GuessInput(guess="Project Manager"))

        # Small delay to ensure signal is processed
        await env.sleep(1)

        # Query last result
        last_result = await handle.query(CareerLadderWorkflow.get_last_result)
        assert last_result is not None
        assert last_result.correct is False

        # Query time remaining
        time_remaining = await handle.query(CareerLadderWorkflow.get_time_remaining)
        assert time_remaining > 0
        assert time_remaining <= 120


@pytest.mark.asyncio
async def test_workflow_hint_generation() -> None:
    """Test that hints are generated every 3 attempts."""
    async with (
        await WorkflowEnvironment.start_time_skipping() as env,
        Worker(
            env.client,
            task_queue="test-queue",
            workflows=[CareerLadderWorkflow],
            activities=[mock_evaluate_guess, mock_generate_hint],
        ),
    ):
        # Start the workflow
        handle = await env.client.start_workflow(
            CareerLadderWorkflow.run,
            CareerLadderWorkflowInput(target_role="ML Engineer"),
            id="test-workflow-5",
            task_queue="test-queue",
        )

        # No hint initially
        hint = await handle.query(CareerLadderWorkflow.get_last_hint)
        assert hint is None

        # Submit 3 wrong guesses
        for i in range(3):
            await handle.signal(CareerLadderWorkflow.submit_guess, GuessInput(guess=f"Guess {i}"))
            await env.sleep(0.1)

        # Hint should be generated after 3 attempts
        hint = await handle.query(CareerLadderWorkflow.get_last_hint)
        assert hint is not None
        assert "💡 Hint: It starts with M" in hint
