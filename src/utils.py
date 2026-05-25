import logging
import tomllib
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Iterator, Mapping
from geopy.geocoders import Nominatim

logger = logging.getLogger(__name__)


def read_config(path: Path) -> Mapping[str, Any]:
    """Reads a config file in a TOML format."""
    with path.open("rb") as config_file:
        config = tomllib.load(config_file)
        return config


class UTCFormatter(logging.Formatter):
    """Allows correct formatting with timezone information."""
    def formatTime(self, record, datefmt=None):
        dt = datetime.fromtimestamp(record.created, timezone.utc)
        if datefmt:
            return dt.strftime(datefmt)
        return dt.isoformat(timespec="seconds")


def configure_logging() -> None:
    """Configures logging with timezone info."""
    handler = logging.StreamHandler()
    handler.setFormatter(
        UTCFormatter(
            fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S %z",
        )
    )
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.handlers.clear()
    root.addHandler(handler)


def coords_to_country(
    lat: float, lng: float, geolocator: Nominatim
) -> str | None:
    """
    Performs reverse geocoding.

    Takes coordinates as latitude and longitude,
    eg. (42.516190, 20.653387). Returns a country name or None if the
    coordinates don't belong to any country.
    """
    location = geolocator.reverse(f"{lat}, {lng}", language="en")
    if location:
        country = location.raw["address"]["country"]
        logger.info(f"Country derived from coordinates: {country}.")
        return country
    else:
        logger.info("Given coordinates don't belong to any country.")
        return None


def user_counter_generator(max: float, skip: int) -> Iterator[int]:
    cnt = 0
    while cnt < max:
        yield cnt
        cnt += skip

def counter_generator(max: float, skip: int) -> Iterator[int]:
    cnt = 0
    while cnt < max:
        yield cnt
        cnt += skip
