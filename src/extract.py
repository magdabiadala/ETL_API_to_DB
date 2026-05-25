import backoff
import logging
from typing import Any, Mapping, MutableMapping, Sequence
import requests

class CouldNotAccessAPI(Exception): ...
class ClientError(Exception): ...
class CouldNotFetchDataError(Exception): ...
class JSONDecodeError(Exception):...


logger = logging.getLogger(__name__)


def get_users_batch(
    skip: int, 
    BASE_URL: str, 
    USER_ENDPOINT: str, 
    USER_BATCH_SIZE: int, 
    USER_ATTRIBUTES: Sequence[str]
) -> tuple[list[MutableMapping[str, Any]], int]:
    """Fetch a batch of users from API."""
    logger.info(
        f"Fetching users: {skip + 1} - {skip + USER_BATCH_SIZE}."
    )
    try:
        users_batch = fetch_data(
            BASE_URL,
            url_endpoint=USER_ENDPOINT,
            limit=USER_BATCH_SIZE,
            skip=skip,
            columns=USER_ATTRIBUTES,
        )
    except ConnectionError:
        logger.error(
            f"Could not fetch data for users: {skip} - "
            f"{skip + USER_BATCH_SIZE}."
        )
        raise CouldNotFetchDataError(
            f"Could not fetch data for users: {skip} - "
            f"{skip + USER_BATCH_SIZE}."
        )
    print(f"Users batch fetched: {users_batch}")
    # validate_users_batch(users_batch)
    users_total = users_batch["total"]
    users_batch_list = users_batch["users"]
    return users_batch_list, users_total

@backoff.on_exception(backoff.expo,
                      requests.exceptions.RequestException,
                      max_time=120)
def fetch_data(
    url: str,
    url_endpoint: str,
    limit: int | None,
    skip: int | None,
    columns: Sequence[str],
) -> Mapping[str, Any]:
    """
    Fetches data from the server.

    If there is no response from the server throws an error. Else,
    returns a list of resources. The full URL of the website is
    concatenated as:
    url + url_endpoint.

    Limit and skip can be used for pagination. Columns list is used
    to select which attributes of the resource are retrieved from the
    website.

    Attributes:
        url (str): Url address of the website.
        url_endpoint (str): A specific endpoint of the website.
        limit (int): Max number of resources to fetch.
          Setting limit=0 gets all the resources in one batch.
        skip (int): Skips n first resources.
        columns (list): Attributes of the resource to be fetched.
    """
    params = {"limit": limit, "skip": skip, "select": columns}
    full_url = f"{url}/{url_endpoint}"
    r = get_url(full_url, params)
    if not r.ok:
        raise CouldNotAccessAPI(
            "The website could not be accessed due to server error."
        )
    if r.status_code != 200:
        raise ClientError(
            "The website could not be accessed due to client error."
        )
    else:
        try:
            r_dict = r.json()
            print(f"Response from API: {r_dict}")
            return r_dict
        except Exception as e:
            raise JSONDecodeError("Could not decode JSON.")
            

@backoff.on_predicate(
    backoff.runtime,
    predicate=lambda r: r.status_code == 429,
    value=lambda r: int(r.headers.get("Retry-After")),
    jitter=None,
)            
def get_url(url, params):
    return requests.get(url, params)

def validate_users_batch(users_batch):
    pass

