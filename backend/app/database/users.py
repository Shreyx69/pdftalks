import logging
from functools import lru_cache

from astrapy import DataAPIClient

from app.core.config import (
    ASTRA_DB_APPLICATION_TOKEN,
    ASTRA_DB_API_ENDPOINT,
    ASTRA_DB_NAMESPACE,
)

USERS_COLLECTION = "pdftalks_users"

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_users_collection():
    client = DataAPIClient(ASTRA_DB_APPLICATION_TOKEN)

    database = client.get_database(
        ASTRA_DB_API_ENDPOINT,
        keyspace=ASTRA_DB_NAMESPACE or None,
    )

    if USERS_COLLECTION not in database.list_collection_names():
        database.create_collection(USERS_COLLECTION)
        logger.info("Users collection created")

    return database.get_collection(USERS_COLLECTION)


def get_user_by_email(email):
    collection = get_users_collection()

    return collection.find_one({
        "email": email.lower().strip()
    })


def get_user_by_id(user_id):
    collection = get_users_collection()

    return collection.find_one({
        "user_id": user_id
    })


def create_user(user):
    collection = get_users_collection()

    collection.insert_one(user)

    return user