import os
from dotenv import load_dotenv

load_dotenv()  # reads .env; real environment variables take precedence


def api_key() -> str:
    return os.environ["API_KEY"]


def webhook_secret() -> str:
    return os.environ["WEBHOOK_SECRET"]


def database_url() -> str:
    return os.environ.get("DATABASE_URL", "sqlite:///./customers.db")
