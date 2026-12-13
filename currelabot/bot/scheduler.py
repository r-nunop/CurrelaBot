import logging
import time
from collections.abc import Callable
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


def calculate_interval_seconds(
    times_per_day: int = 3,
    interval_minutes: float | None = None,
) -> float:
    if interval_minutes is not None:
        if interval_minutes <= 0:
            raise ValueError("Interval on mins. must be greater than 0.")
        return interval_minutes * 60.0

    if times_per_day <= 0:
        raise ValueError("Number of executions per day must be greater than 0.")
    return 86400.0 / times_per_day


def run_periodic(
    task: Callable[[], None],
    interval_seconds: float,
    max_runs: int | None = None,
) -> None:
    if interval_seconds <= 0:
        raise ValueError("interval_seconds must be greater than 0.")

    runs = 0
    logger.info(
        "Scheduler initialized: executed every %.1f minutes.",
        interval_seconds / 60.0,
    )

    try:
        while max_runs is None or runs < max_runs:
            runs += 1
            now = datetime.now()
            logger.info("Programmed execution #%d (%s)", runs, now.strftime("%Y-%m-%d %H:%M:%S"))

            try:
                task()
            except Exception as exc:
                logger.exception("Error during programmed execution #%d: %s", runs, exc)

            if max_runs is not None and runs >= max_runs:
                break

            next_run = datetime.now() + timedelta(seconds=interval_seconds)
            logger.info("Next execution: %s", next_run.strftime("%Y-%m-%d %H:%M:%S"))
            time.sleep(interval_seconds)
    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user (Ctrl+C).")
