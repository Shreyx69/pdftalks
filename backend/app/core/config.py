import os
from pathlib import Path
from dotenv import load_dotenv

# Load root-level environment variables
ROOT_DIR = Path(__file__).resolve().parents[3]

load_dotenv(ROOT_DIR / ".env")

ASTRA_DB_APPLICATION_TOKEN = os.getenv(
    "ASTRA_DB_APPLICATION_TOKEN"
)

ASTRA_DB_API_ENDPOINT = os.getenv(
    "ASTRA_DB_API_ENDPOINT"
)

ASTRA_DB_NAMESPACE = os.getenv(
    "ASTRA_DB_NAMESPACE", "default_keyspace"
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")


# Validate required environment variables
required_variables = {
    "ASTRA_DB_APPLICATION_TOKEN": ASTRA_DB_APPLICATION_TOKEN,
    "ASTRA_DB_API_ENDPOINT": ASTRA_DB_API_ENDPOINT,
    "GROQ_API_KEY": GROQ_API_KEY
}

missing_variables = [
    key for key, value in required_variables.items()
    if not value
]

if missing_variables:
    raise ValueError(
        f"Missing environment variables: {missing_variables}"
    )