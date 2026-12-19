from astrapy import DataAPIClient

from src.config import (
    ASTRA_DB_APPLICATION_TOKEN,
    ASTRA_DB_API_ENDPOINT,
    ASTRA_DB_NAMESPACE
)

client = DataAPIClient(ASTRA_DB_APPLICATION_TOKEN)

database = client.get_database(
    ASTRA_DB_API_ENDPOINT
)

print("Astra DB Connected Successfully!")

print("Database Information:")
print(database.info())

print("Namespace:", ASTRA_DB_NAMESPACE)

