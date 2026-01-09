"""Shared Istari Digital client configuration."""

import os
from istari_digital_client import Client, Configuration

# Load from environment variables
PAT = os.environ.get("ISTARI_PAT", "")
REGISTRY_URL = os.environ.get("ISTARI_REGISTRY_URL", "https://registry.stage.istari.app")


def get_client() -> Client:
    """Return an authenticated Istari Digital client."""
    if not PAT:
        raise ValueError(
            "ISTARI_PAT environment variable is required. "
            "Set it with: export ISTARI_PAT='your-token-here'"
        )
    config = Configuration(
        registry_url=REGISTRY_URL,
        registry_auth_token=PAT,
    )
    return Client(config=config)
