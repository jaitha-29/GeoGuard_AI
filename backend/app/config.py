import os
from pathlib import Path

from dotenv import load_dotenv


# Locate the backend .env file
BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND_DIR / ".env"

# Load environment variables
load_dotenv(ENV_FILE)


# Copernicus credentials
COPERNICUS_CLIENT_ID = os.getenv("COPERNICUS_CLIENT_ID")
COPERNICUS_CLIENT_SECRET = os.getenv("COPERNICUS_CLIENT_SECRET")


def check_copernicus_credentials():
    if not COPERNICUS_CLIENT_ID or not COPERNICUS_CLIENT_SECRET:
        return False

    return True