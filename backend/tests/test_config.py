from src.config import (
    ASTRA_DB_APPLICATION_TOKEN,
    ASTRA_DB_API_ENDPOINT,
    ASTRA_DB_NAMESPACE,
    GROQ_API_KEY
)

print("Astra Token Loaded:", bool(ASTRA_DB_APPLICATION_TOKEN))
print("Astra Endpoint Loaded:", bool(ASTRA_DB_API_ENDPOINT))
print("Astra Namespace:", ASTRA_DB_NAMESPACE)
print("Groq API Key Loaded:", bool(GROQ_API_KEY))

print("Configuration test completed!")
