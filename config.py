import os
from dotenv import load_dotenv

load_dotenv()

# API Keys
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/auto")

COINGECKO_API_KEY = os.getenv("COINGECKO_API_KEY")

# Server
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 8000))

# Validation
if not OPENROUTER_API_KEY:
    raise ValueError("OPENROUTER_API_KEY is not set")
