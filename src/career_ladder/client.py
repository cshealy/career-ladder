import asyncio
import uuid

from temporalio.client import Client

from career_ladder.logging_config import LogConfig, get_logger, setup_logging
from career_ladder.models import GuessInput
from career_ladder.settings import settings
from career_ladder.workflows.career_ladder_workflow import (
    CareerLadderWorkflow,
    CareerLadderWorkflowInput,
)

# Set up logging
setup_logging(LogConfig(level=settings.log_level, format=settings.log_format))
logger = get_logger(__name__)


async def main() -> None:
    logger.info("starting_career_ladder_client")

    # Connect to Temporal
    client = await Client.connect(
        settings.temporal_address,
        namespace=settings.temporal_namespace,
    )
    logger.info("connected_to_temporal", address=settings.temporal_address)

    # Start a new workflow
    workflow_id = f"career-ladder-{uuid.uuid4()}"
    target_role = input("Enter the target job title for the game: ")

    logger.info(
        "starting_workflow",
        workflow_id=workflow_id,
        target_role=target_role,
        time_limit_seconds=120,
    )

    handle = await client.start_workflow(
        CareerLadderWorkflow.run,
        CareerLadderWorkflowInput(target_role=target_role),
        id=workflow_id,
        task_queue=settings.task_queue,
    )

    print("\n🎮 Career Ladder Game Started!")
    print("You have 2 minutes to guess the job title.")
    print("You'll get a hint every 3 attempts.\n")

    # Game loop
    attempt_count = 0
    while True:
        try:
            # Get time remaining
            time_remaining = await handle.query(CareerLadderWorkflow.get_time_remaining)
            print(f"\n⏱️  Time remaining: {int(time_remaining)}s")

            # Get user input
            guess = input("Your guess: ").strip()
            if not guess:
                continue

            # Submit guess
            logger.info(
                "submitting_guess",
                workflow_id=workflow_id,
                guess=guess,
                attempt_number=attempt_count + 1,
            )
            await handle.signal(CareerLadderWorkflow.submit_guess, GuessInput(guess=guess))

            attempt_count += 1

            # Wait a bit for the workflow to process
            await asyncio.sleep(0.5)

            # Get result
            result = await handle.query(CareerLadderWorkflow.get_last_result)
            if result:
                logger.info(
                    "guess_result",
                    workflow_id=workflow_id,
                    correct=result.correct,
                    attempt_number=attempt_count,
                )
                print(f"\n{result.feedback}")

                if result.correct:
                    workflow_result = await handle.result()
                    logger.info(
                        "game_won",
                        workflow_id=workflow_id,
                        total_attempts=workflow_result.total_attempts,
                        target_role=target_role,
                    )
                    print(
                        f"\n✨ Congratulations! You won in {workflow_result.total_attempts} attempts!"
                    )
                    break

            # Check for hints
            if attempt_count % 3 == 0:
                hint = await handle.query(CareerLadderWorkflow.get_last_hint)
                if hint:
                    logger.info(
                        "hint_generated",
                        workflow_id=workflow_id,
                        attempt_number=attempt_count,
                    )
                    print(f"\n{hint}")

        except KeyboardInterrupt:
            logger.info("game_cancelled_by_user", workflow_id=workflow_id)
            print("\n\n👋 Thanks for playing!")
            await handle.cancel()
            break
        except Exception as e:
            # Check if workflow completed (timeout)
            try:
                workflow_result = await handle.result()
                if "Time's up!" in workflow_result.final_feedback:
                    logger.info(
                        "game_timeout",
                        workflow_id=workflow_id,
                        total_attempts=workflow_result.total_attempts,
                        target_role=target_role,
                    )
                print(f"\n{workflow_result.final_feedback}")
                break
            except Exception:
                logger.error(
                    "client_error",
                    workflow_id=workflow_id,
                    error=str(e),
                    exc_info=True,
                )
                print(f"\n❌ Error: {e}")
                break


if __name__ == "__main__":
    asyncio.run(main())
