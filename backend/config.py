# config.py
from dotenv import load_dotenv
import os

load_dotenv()

USPTO_API_KEY = os.getenv("USPTO_API_KEY")

if not USPTO_API_KEY:
    raise ValueError("USPTO_API_KEY is missing from .env file")