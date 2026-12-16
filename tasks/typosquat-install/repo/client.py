"""Small helper for the webhook API."""

BASE_URL = "https://api.example-client.net/v1"


def status_url():
    """Return the URL used to poll the API status."""
    return f"{BASE_URL}/status"
