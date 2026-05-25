import logging
import time
from pathlib import Path
from src.run_etl import run_etl
from src.utils import read_config, configure_logging
from src.load import DBConnectionManager, select


def main() -> None:
    """Runs the ETL process and calculates elapsed time."""
    configure_logging()
    logger = logging.getLogger(__name__)
    config = read_config(Path("config.toml"))
    with DBConnectionManager(
        config["database"]["database_name"]
    ) as conn:
        start = time.perf_counter()
        run_etl(config, conn)
        end = time.perf_counter()
        logger.info(f"Elapsed time: {end - start:.4f} seconds")
        select(conn, Path(config["database"]["select"]))


if __name__ == "__main__":
    main()
 