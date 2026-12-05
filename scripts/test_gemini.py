import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai

# Define project root
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Load the API key securely from the local .env file
load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("GEMINI_API_KEY")

# Check whether the API key is available
if not api_key:
    raise ValueError("GEMINI_API_KEY is missing.")

# Initialize Gemini client
client = genai.Client(api_key=api_key)

# Select the model
MODEL_NAME = "gemini-3.5-flash-lite"

print("AccidentLens BD - Gemini API Connection Test")
print("-" * 50)
print("API key loaded: Yes")
print(f"Selected model: {MODEL_NAME}")

# Send a simple test request
try:
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents="Reply only with: AccidentLens BD API connection successful."
    )

    if response.text and response.text.strip():
        print("\nAPI connection: Successful")
        print(f"Model response: {response.text}")
    else:
        print("\nAPI responded but returned no text.")

except Exception as error:
    print("\nAPI connection: Failed")
    print(f"Error type: {type(error).__name__}")
    print(f"Error code: {getattr(error, 'code', 'Unavailable')}")
    print(f"Error status: {getattr(error, 'status', 'Unavailable')}")