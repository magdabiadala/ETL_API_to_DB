import csv
import logging
import sqlite3
from pathlib import Path
from typing import Any, Mapping, MutableMapping, Iterable

logger = logging.getLogger(__name__)

class NoConnectionError(ValueError): ...


class DBConnectionManager:
    """
    Manages connection to the database.

    Context manager that allows operations on the database safely.
    Returns connection handler. In case any error happens, closes the
    connection to the database and propagates the error.
    """

    def __init__(self, db_name: str):
        self.db_name = db_name
        self.connection = None

    def __enter__(self):
        self.connection = sqlite3.connect(self.db_name)
        return self.connection

    def __exit__(self, exc_type, exc_value, exc_traceback):
        if self.connection:
            self.connection.close()
            self.connection = None
        if exc_type:
            logger.error(f"Exception {exc_type} occurred: {exc_value}")
            logger.error(f"Traceback: {exc_traceback}")
        return False  # Propagate any exceptions if they occur


def create_table(self, query_file: Path) -> None:
    """
    Creates table in the database usinga given SQL query.

    If the database doesn't exist, the function creates it. Then, an
    empty table is initialized if it didn't exist yet. ID is
    a new id that increases monotonically and ensures a unique primary
    key. api_id is the id of the user from the external API and
    the .csv results file. Rolls back changes in the database if an
    error occurs.
    """
    if not isinstance(self, sqlite3.Connection):
        logger.error("No or invalid connection to the database.")
        raise NoConnectionError(
            "No or invalid connection to the database."
        )
    with open(query_file, "r") as sql_file:
        query = sql_file.read()
        try:
            self.execute(query)
        except sqlite3.Error as e:
            # Roll back changes if there's an error
            self.conn.rollback()
            logger.error(
                f"During execution of query: {query}, "
                f"an error occurred: {e}"
            )
        else:
            self.commit()
            logger.info(f"Query: {query} successfully executed.")


def insert(
        conn: sqlite3.Connection, 
        query_file: Path, 
        data: Iterable[MutableMapping[str, Any]]
        ) -> None:
    """
    Appends a list of processed users as new records to the database.

    Takes each user and adds their data as a row to the database. Uses
    a pre-specified SQL parametrized query, preventing SQL injection.
    Rolls back changes in the database if an error occurs.
    """
    if not isinstance(conn, sqlite3.Connection):
        logger.error("No or invalid connection to the database.")
        raise NoConnectionError(
            "No or invalid connection to the database."
        )
    with open(query_file, "r") as sql_file:
        query = sql_file.read()
        try:
            conn.execute(query, data)
        except sqlite3.Error as e:
            # Roll back changes if there's an error
            conn.rollback()
            logger.error(
                f"During execution of query: {query}, "
                f"an error occurred: {e}"
            )
        else:
            conn.commit()
            logger.info(f"Query: {query} successfully executed.")


def select(conn: sqlite3.Connection, query_file: Path) -> None:
    """Prints entries of the database as in a given query."""
    if not isinstance(conn, sqlite3.Connection):
        logger.error("No or invalid connection to the database.")
        raise NoConnectionError(
            "No or invalid connection to the database."
        )
    with open(query_file, "r") as sql_file:
        query = sql_file.read()
        logger.info(f"Executing query: {query}")
        try:
            cur = conn.execute(query)
        except sqlite3.Error as e:
            logger.error(
                f"During execution of query: {query}, "
                f"an error occurred: {e}"
            )
        else:
            logger.info(f"Query: {query} successfully executed.")
            for row in cur.fetchall():
                print(row)


def write_csv_header(config: Mapping[str, Any]) -> None:
    """Writes column names in the result file."""
    filepath = config["filepath"]
    first_row = config["first_row"]

    csv_file = Path(filepath)
    with csv_file.open("+a") as results_file:
        content = results_file.readline()
        if not content:
            logger.info("Creating file for processing results.")
            writer = csv.writer(results_file)
            writer.writerow(first_row)
        else:
            logger.info("File with results already has content.")


def user_to_csv(
        user: Mapping[str, Any], config: Mapping[str, Any]
        ) -> None:
    """Writes user data with processing results to a .csv file."""
    logger.info(f"Writing data of user: {user['api_id']}.")
    results_file_path = Path(config["filepath"])
    with results_file_path.open("a", newline='') as results_file:
        row = (
            f"{user['api_id']},"
            f"{user['firstName']},"
            f"{user['lastName']},"
            f"{user['birthDate']},"
            f"{user['eyeColor']},"
            f"{user['hair_color']},"
            f"{user['hair_type']},"
            f"{user['lat']},"
            f"{user['lng']},"
            f"{user['country']},"
            f"{user['favourite_category']}\n"
        )
        results_file.write(row)
