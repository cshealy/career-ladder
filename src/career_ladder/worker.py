import asyncio

from temporalio.client import Client
from temporalio.worker import Worker

from career_ladder.activities.llm_activities import evaluate_guess, generate_hint
from career_ladder.logging_config import LogConfig, get_logger, setup_logging
from career_ladder.settings import settings
from career_ladder.workflows.career_ladder_workflow import CareerLadderWorkflow

# Set up logging
setup_logging(LogConfig(level=settings.log_level, format=settings.log_format))
logger = get_logger(__name__)


async def main() -> None:
    logger.info("starting_career_ladder_worker")

    # Create client connected to server at the given address
    client = await Client.connect(
        settings.temporal_address,
        namespace=settings.temporal_namespace,
    )
    logger.info(
        "connected_to_temporal",
        address=settings.temporal_address,
        namespace=settings.temporal_namespace,
    )

    # Run the worker
    worker = Worker(
        client,
        task_queue=settings.task_queue,
        workflows=[CareerLadderWorkflow],
        activities=[evaluate_guess, generate_hint],
    )

    logger.info(
        "worker_started",
        task_queue=settings.task_queue,
        workflows=["CareerLadderWorkflow"],
        activities=["evaluate_guess", "generate_hint"],
    )

    try:
        await worker.run()
    except Exception as e:
        logger.error("worker_error", error=str(e), exc_info=True)
        raise


if __name__ == "__main__":
    asyncio.run(main())
