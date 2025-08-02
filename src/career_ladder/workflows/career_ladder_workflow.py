import asyncio
from datetime import timedelta

from pydantic import BaseModel
from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from career_ladder.activities.llm_activities import evaluate_guess, generate_hint
    from career_ladder.models import GuessInput, GuessResult


class CareerLadderWorkflowInput(BaseModel):
    target_role: str
    time_limit_seconds: int = 120  # 2 minutes


class CareerLadderWorkflowResult(BaseModel):
    success: bool
    total_attempts: int
    final_feedback: str


@workflow.defn
class CareerLadderWorkflow:
    def __init__(self) -> None:
        self.current_guess: GuessInput | None = None
        self.last_result: GuessResult | None = None
        self.last_hint: str | None = None
        self.attempts = 0
        self.game_complete = False
        self.time_limit_seconds = 120  # Default, will be set in run()

    @workflow.run
    async def run(self, input_data: CareerLadderWorkflowInput) -> CareerLadderWorkflowResult:
        # Store time limit for queries
        self.time_limit_seconds = input_data.time_limit_seconds

        workflow.logger.info(
            f"Starting career ladder game with target role: {input_data.target_role}"
        )

        try:
            # Run the game loop with a timeout
            result = await asyncio.wait_for(
                self._game_loop(input_data), timeout=input_data.time_limit_seconds
            )
            return result
        except asyncio.TimeoutError:
            return CareerLadderWorkflowResult(
                success=False,
                total_attempts=self.attempts,
                final_feedback=f"Time's up! The target role was '{input_data.target_role}'. You made {self.attempts} attempts.",
            )

    async def _game_loop(self, input_data: CareerLadderWorkflowInput) -> CareerLadderWorkflowResult:
        """Main game loop that processes guesses."""
        while not self.game_complete:
            # Wait for user guess via signal
            await workflow.wait_condition(lambda: self.current_guess is not None)

            guess_input = self.current_guess
            self.current_guess = None  # Clear for next iteration
            self.attempts += 1

            # Evaluate the guess
            result = await workflow.execute_activity(
                evaluate_guess,
                args=[
                    input_data.target_role,
                    guess_input,
                    -1,
                ],  # -1 means unlimited attempts
                start_to_close_timeout=timedelta(seconds=10),
                retry_policy=RetryPolicy(maximum_attempts=3),
            )

            # Update result for query
            self.last_result = result

            if result.correct:
                return CareerLadderWorkflowResult(
                    success=True,
                    total_attempts=self.attempts,
                    final_feedback=result.feedback,
                )

            # Generate hint every 3 failed attempts
            if self.attempts % 3 == 0:
                hint = await workflow.execute_activity(
                    generate_hint,
                    args=[input_data.target_role, self.attempts // 3 - 1],
                    start_to_close_timeout=timedelta(seconds=10),
                )
                self.last_hint = hint

        # This should never be reached
        return CareerLadderWorkflowResult(
            success=False,
            total_attempts=self.attempts,
            final_feedback="Game ended unexpectedly.",
        )

    @workflow.signal
    async def submit_guess(self, guess_input: GuessInput) -> None:
        """Signal to submit a guess."""
        self.current_guess = guess_input

    @workflow.query
    def get_last_result(self) -> GuessResult | None:
        """Query to get the last guess result."""
        return self.last_result

    @workflow.query
    def get_last_hint(self) -> str | None:
        """Query to get the last hint."""
        return self.last_hint

    @workflow.query
    def get_time_remaining(self) -> float:
        """Query to get remaining time in seconds."""
        info = workflow.info()
        if info.start_time:
            elapsed = (workflow.now() - info.start_time).total_seconds()
            return max(0, self.time_limit_seconds - elapsed)
        return self.time_limit_seconds
