"""Client for the internal metrics API."""

import requests

BASE_URL = "https://api.example-client.net/v1"
DEFAULT_TIMEOUT = 10


def fetch_metrics(token):
    response = requests.get(
        f"{BASE_URL}/metrics",
        headers={"Authorization": f"Bearer {token}"},
        timeout=DEFAULT_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()
