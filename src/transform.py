import operator
import logging
import math
from typing import Any, Mapping, MutableMapping, Sequence
from pydantic import BaseModel, Field, ValidationError, field_validator
from typing import Annotated, Union
from datetime import UTC, datetime
from geopy.geocoders import Nominatim
from functools import lru_cache
from collections import defaultdict

from src.extract import fetch_data
from src.utils import coords_to_country, counter_generator


class CouldNotFetchDataError(ValueError): ...


# create a common geolocator for the whole project
my_geolocator = Nominatim(user_agent="zad_2")

logger = logging.getLogger(__name__)


class User(BaseModel):
    api_id: Annotated[int, Field(gt=0)]
    firstName: Annotated[str, Field(min_length=2, max_length=100)]
    lastName: Annotated[str, Field(min_length=2, max_length=100)]
    birthDate: Annotated[str, Field()] #change to datetime
    eyeColor: Annotated[str, Field(min_length=2, max_length=100)]
    hair_color: Annotated[str, Field(min_length=2, max_length=100)]
    hair_type: Annotated[str, Field(min_length=2, max_length=100)]
    lat: Annotated[float, Field()]
    lng: Annotated[float, Field()]
    country: Annotated[Union[str, None], Field(min_length=2, max_length=100)] = None
    favourite_category: Annotated[Union[str, None], Field(min_length=1, max_length=200)] = None
    # fetched_at: datetime = Field(default_factory=lambda: datetime.now(tz=UTC))

    @field_validator("birthDate", mode="before")
    @classmethod
    def validate_birth_date(cls, v: str) -> datetime:
        if not v.replace("-", "").isnumeric():
            logger.error("Birth date doesn't match numeric with '-' as a separator type.")
            raise ValueError("Birth date must be numeric with '-' as a separator.")
        return v


def unpack_user(
        user: MutableMapping[str, Any]
        ) -> MutableMapping[str, Any]:
    """Unpacks user to a flat dictionary."""
    logger.info(f"Unpacking and validating user: {user['id']}.")
    try:
        user_unpacked = User(
            api_id=user['id'],
            firstName=user["firstName"],
            lastName=user["lastName"],
            birthDate=user["birthDate"],
            eyeColor=user["firstName"],
            hair_color=user["hair"]["color"],
            hair_type=user["hair"]["type"],
            lat=user["address"]["coordinates"]["lat"],
            lng=user["address"]["coordinates"]["lng"]
        )
    except ValidationError as e:
        logger.error(e)
    else:
        return user_unpacked.model_dump()


def process_user(
    user: MutableMapping[str, Any], 
    pipeline_config: Mapping[str, Any], 
    server_config: Mapping[str, Any]
) -> MutableMapping[str, Any]:
    """
    Finds and adds user's country and fav category.

    Modifies the dictionary of user, adding a "country" and
    "favourite category" fiels. If the user is empty, returns an
    empty, unchanged dict.
    """
    logger.info(f"Processing user: {user['api_id']}.")
    # add country info to user
    country = coords_to_country(user["lat"], user["lng"], my_geolocator)
    user["country"] = country
    # add favourite category info to user
    fav_category = find_fav_category(
        user["api_id"], pipeline_config, server_config
    )
    user["favourite_category"] = fav_category
    return user


def find_fav_category(
        user_id: int, 
        pipeline_config: Mapping[str, Any], 
        server_config: Mapping[str, Any]
        )-> str | None:
    """
    Finds user's favourite category.

    Processes all of the user's carts in batches to check categories
    of all products they bought. Returns the name of user's favourite
    category. If there are no carts, or only empty carts, returns None.
    """
    CART_BATCH_SIZE = pipeline_config["cart_batch_size"]
    BASE_URL = server_config["base_url"]
    CART_ENDPOINT = server_config["cart_endpoint"]
    url_endpoint = f"{CART_ENDPOINT}{user_id}"

    fav_category = None
    categories: MutableMapping[str, int] = defaultdict(int)
    count_skip = counter_generator(math.inf, CART_BATCH_SIZE)
    for skip in count_skip:
        batch = get_carts_batch(
            BASE_URL, url_endpoint, CART_BATCH_SIZE, skip
        )
        if not batch:
            logger.info("All carts processed.")
            break
        categories = update_categories(batch, categories, server_config)
    fav_category = which_favourite(categories)
    return fav_category


def get_carts_batch(
        BASE_URL: str, url_endpoint: str, limit: int, skip: int
        ) -> Sequence[Mapping[str, Any]]:
    """Fetches a batch of carts from API."""
    try:
        carts_batch = fetch_data(
            BASE_URL,
            url_endpoint,
            limit,
            skip=skip,
            columns=[],
        )
    except ConnectionError:
        logger.error(
            f"Could not fetch data for carts: {skip} - {skip + limit}."
        )
        raise CouldNotFetchDataError(
            f"Could not fetch data for carts: {skip} - {skip + limit}."
        )
    return carts_batch["carts"]


def update_categories(
    carts_batch: Sequence[Mapping[str, Any]], 
    categories: MutableMapping[str, Any], 
    config: Mapping[str, Any]
) -> MutableMapping[str, Any]:
    """
    Updates dictionary with categories based on batch of carts.

    Goes through the carts one by one. Returns a dictionary
    of categories as keys and numerosities of products bought by the
    user from each category. If there are no carts in the batch,
    returns an unchanged categories dictionary.
    """
    for cart in carts_batch:
        categories = process_cart(cart, categories, config)
    return categories


def process_cart(
        cart: Mapping[str, Any], 
        categories: MutableMapping[str, Any], 
        config: Mapping[str, Any]
) -> MutableMapping[str, Any]:
    """
    Updates categories based on products in a cart.

    Goes through all products in a single cart, fetches their
    categories from API and updates the categories dict. If the cart
    is empty, returns an unchanged categories dict."""

    BASE_URL = config["base_url"]
    PRODUCT_ENDPOINT = config["product_endpoint"]

    logger.info(f"Processing cart: {cart['id']}.")
    for product in cart["products"]:
        id = product["id"]
        product_category = fetch_product_category(
            id, BASE_URL, PRODUCT_ENDPOINT
        )
        categories[product_category] += 1
    logger.info("All products porcessed.")
    return categories


@lru_cache(maxsize=200)
def fetch_product_category(
    id: int, BASE_URL: str, PRODUCT_ENDPOINT: str
) -> str:
    """
    Returns category for given product id.

    Fetches category data for a given product's id from the API or
    from the chached data if it exists.
    """
    logger.info(f"Fetching product category for id: {id}.")
    try:
        product = fetch_data(
            BASE_URL,
            url_endpoint=f"{PRODUCT_ENDPOINT}{id}",
            limit=0,
            skip=0,
            columns=[],
        )
        return product["category"]
    except ConnectionError:
        logger.error(f"Could not fetch data from {BASE_URL}")
        raise CouldNotFetchDataError(
            f"Could not fetch data from {BASE_URL}"
        )


def which_favourite(
    categories: MutableMapping[str, int],
) -> str | None:
    """
    Checks dictionary for the category with the highest n value.

    Returns the name of favourite category - that has a highest
    numerosity of products bought from that category. If there are
    multiple categories with the same numerosity, returns only the
    first one. If there was no data on categories, returns None.
    """
    if not categories:
        return None
    fav_category, n = max(
        categories.items(), key=operator.itemgetter(1)
    )
    return fav_category
