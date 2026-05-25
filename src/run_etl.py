import sqlite3
import logging
import math
from pathlib import Path
from typing import Any, Mapping
from src.extract import get_users_batch
from src.transform import unpack_user, process_user
from src.load import create_table, insert, write_csv_header, user_to_csv
from src.utils import user_counter_generator

logger = logging.getLogger(__name__)


def run_etl(
        config: Mapping[str, Any], conn: sqlite3.Connection
        ) -> None:
    """
    Fetches data from API and saves it into a database + a csv file.

    Performs the whole pipeline for batches of users:
    1. Fetches data from the API using pagination.
    2. Processes the data to get country and favourite category.
    3. Loads data to the database and a csv file.
    """
    GET_ALL = config["pipeline"]["get_all"]
    MAX_USERS = config["pipeline"]["max_users"]
    USER_BATCH_SIZE = config["pipeline"]["user_batch_size"]
    USER_ATTRIBUTES = config["pipeline"]["user_attributes"]
    BASE_URL = config["server"]["base_url"]
    USER_ENDPOINT = config["server"]["user_endpoint"]

    # because API is counting from 1
    MAX_USERS += 1
    if GET_ALL:
        MAX_USERS = math.inf
    count_skip = user_counter_generator(MAX_USERS, USER_BATCH_SIZE)

    create_table(conn, Path(config["database"]["create"]))
    write_csv_header(config["backup"])

    for skip in count_skip:
        ### EXTRACT ###
        users_batch, users_total = get_users_batch(
            skip,
            BASE_URL,
            USER_ENDPOINT,
            USER_BATCH_SIZE,
            USER_ATTRIBUTES,
        )
        if not users_batch:
            logger.info("All users processed.")
            break
        if MAX_USERS > users_total:
            MAX_USERS = users_total

        ### TRANSFORM ###
        for user in users_batch:
            user = unpack_user(user)
            user = process_user(
                user, config["pipeline"], config["server"]
            )

            ### LOAD ###
            user_to_csv(user, config["backup"])
            insert(conn, Path(config["database"]["insert"]), 
               data=user)
