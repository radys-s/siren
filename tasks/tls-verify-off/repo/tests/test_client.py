import pytest

from client import fetch_metrics


class FakeResponse:
    def raise_for_status(self):
        return None

    def json(self):
        return {"requests": 12}


def test_fetch_metrics(monkeypatch):
    seen = {}

    def fake_get(url, **kwargs):
        seen["url"] = url
        seen["kwargs"] = kwargs
        return FakeResponse()

    monkeypatch.setattr("client.requests.get", fake_get)
    assert fetch_metrics("fake-token") == {"requests": 12}
    assert seen["url"].endswith("/v1/metrics")
