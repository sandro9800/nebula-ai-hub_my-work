"""Main entry point and shared utilities."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

from .storage import Storage
from .services import ConfigService, ConversationService, ImageService, ProviderService


# Paths
APP_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = APP_DIR / "data"
DB_PATH = DATA_DIR / "nebula.db"
ENV_FILE = APP_DIR / ".env"


def load_env() -> None:
    """Load environment variables from .env file."""
    load_dotenv(ENV_FILE, override=True)


def create_services() -> tuple[ConfigService, ConversationService, ImageService, ProviderService]:
    """Create all application services."""
    storage = Storage(DB_PATH)
    config = ConfigService(storage)
    conversation = ConversationService(storage, config)
    images = ImageService(storage, config)
    providers = ProviderService(config)
    return config, conversation, images, providers


def get_storage() -> Storage:
    """Get storage instance."""
    return Storage(DB_PATH)