import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

USPTO_API_KEY = os.getenv("USPTO_API_KEY")
DATABASE_PATH = Path(os.getenv("IP_DATABASE_PATH") or PROJECT_ROOT / "db/ip_managemnet.db")
ACCESS_USERNAME = os.getenv("IP_ACCESS_USERNAME")
ACCESS_PASSWORD = os.getenv("IP_ACCESS_PASSWORD")

if bool(ACCESS_USERNAME) != bool(ACCESS_PASSWORD):
    raise ValueError("Set both IP_ACCESS_USERNAME and IP_ACCESS_PASSWORD to enable authentication")
