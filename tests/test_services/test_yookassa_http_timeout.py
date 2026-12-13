"""Verify the timeout on the real SDK session without opening a connection."""

import pytest
from requests.adapters import HTTPAdapter
from yookassa import Configuration
from yookassa.client import ApiClient

from app.services import payment_service


@pytest.fixture
def sdk_client(monkeypatch):
    monkeypatch.setattr(Configuration, "account_id", "test-shop")
    monkeypatch.setattr(Configuration, "secret_key", "test-key")
    return ApiClient()


@pytest.fixture
def sent_timeouts(monkeypatch):
    timeouts = []

    def record_send(self, request, **kwargs):
        timeouts.append(kwargs["timeout"])
        raise _Sent

    monkeypatch.setattr(HTTPAdapter, "send", record_send)
    return timeouts


class _Sent(Exception):
    pass


def test_the_sdk_session_sends_with_a_default_timeout(sdk_client, sent_timeouts):
    with sdk_client.get_session() as session, pytest.raises(_Sent):
        session.post("https://api.yookassa.invalid/v3/payments", json={})

    assert sent_timeouts == [(5.0, 10.0)], "сессия SDK шлёт запрос без HTTP-таймаута"


def test_an_explicit_timeout_is_not_overridden(sdk_client, sent_timeouts):
    with sdk_client.get_session() as session, pytest.raises(_Sent):
        session.post("https://api.yookassa.invalid/v3/payments", json={}, timeout=3)

    assert sent_timeouts == [3]


def test_the_sdk_retries_survive_the_adapter_swap(sdk_client):
    with sdk_client.get_session() as session:
        adapter = session.get_adapter("https://")
        assert isinstance(adapter, payment_service._TimeoutAdapter)
        assert adapter.max_retries.total == Configuration.max_attempts
        assert 202 in adapter.max_retries.status_forcelist
        assert "POST" in adapter.max_retries.allowed_methods


def test_the_install_is_idempotent(sdk_client):
    installed = ApiClient.get_session
    payment_service._install_yookassa_http_timeout()

    assert ApiClient.get_session is installed
    assert installed._broadcaster_http_timeout is True
    with sdk_client.get_session() as session:
        assert isinstance(session.get_adapter("https://"), payment_service._TimeoutAdapter)
