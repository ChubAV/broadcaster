import inspect
import re

import pytest
from jose import jwt

from app.services.auth_service import (
    RESET_FINGERPRINT_CLAIM,
    hash_password,
    password_fingerprint,
    password_fingerprint_matches,
    verify_password,
    create_access_token,
    decode_access_token,
    create_verification_token,
    decode_verification_token,
)


def test_hash_and_verify_password():
    hashed = hash_password("mypassword")
    assert hashed != "mypassword"
    assert verify_password("mypassword", hashed) is True
    assert verify_password("wrong", hashed) is False


def test_create_and_decode_token():
    token = create_access_token(user_id=42, secret_key="test-secret")
    payload = decode_access_token(token, secret_key="test-secret")
    assert payload["sub"] == 42


def test_decode_invalid_token():
    payload = decode_access_token("invalid-token", secret_key="test-secret")
    assert payload is None


def test_create_and_decode_verification_token():
    token = create_verification_token(
        email="user@test.com", secret_key="test-secret"
    )
    payload = decode_verification_token(token, secret_key="test-secret")
    assert payload is not None
    assert payload["email"] == "user@test.com"
    assert payload["verified"] is False


def test_create_and_decode_verified_token():
    token = create_verification_token(
        email="user@test.com", secret_key="test-secret", verified=True
    )
    payload = decode_verification_token(token, secret_key="test-secret")
    assert payload is not None
    assert payload["email"] == "user@test.com"
    assert payload["verified"] is True


def test_decode_verification_token_invalid():
    payload = decode_verification_token("bad-token", secret_key="test-secret")
    assert payload is None


def test_create_password_reset_token():
    token = create_verification_token("user@test.com", "secret", purpose="password_reset")
    payload = decode_verification_token(token, "secret")
    assert payload is not None
    assert payload["email"] == "user@test.com"
    assert payload["purpose"] == "password_reset"
    assert payload["verified"] is False


def test_decode_password_reset_token_verified():
    token = create_verification_token("user@test.com", "secret", purpose="password_reset", verified=True)
    payload = decode_verification_token(token, "secret")
    assert payload is not None
    assert payload["verified"] is True
    assert payload["purpose"] == "password_reset"


def test_registration_token_still_works():
    token = create_verification_token("user@test.com", "secret")
    payload = decode_verification_token(token, "secret")
    assert payload is not None
    assert payload["purpose"] == "email_verification"


# --- Отпечаток пароля в подтверждённом токене восстановления (Фаза 21, D-02) ---

KEY = "fingerprint-secret-key"


def test_the_fingerprint_parameter_is_keyword_only_and_absent_by_default():
    """Параметр отпечатка — именованный-только; без него нагрузка прежняя байт-в-байт."""
    parameter = inspect.signature(create_verification_token).parameters["fingerprint"]
    assert parameter.kind is inspect.Parameter.KEYWORD_ONLY, (
        "отпечаток можно передать позиционно — прежние вызовы выпуска сдвинулись бы молча"
    )
    assert parameter.default is None

    token = create_verification_token("user@test.com", KEY, verified=True, purpose="password_reset")
    raw = jwt.decode(token, KEY, algorithms=["HS256"])
    assert set(raw) == {"email", "verified", "exp", "purpose"}, (
        "токен без отпечатка получил лишние ключи нагрузки"
    )


def test_the_fingerprint_hides_the_password_hash():
    """Нагрузка читается БЕЗ ключа: хеша пароля и его кусков длиной 8 в ней нет."""
    stored = hash_password("some-pass-123")
    token = create_verification_token(
        "user@test.com",
        KEY,
        verified=True,
        purpose="password_reset",
        fingerprint=password_fingerprint(stored, KEY),
    )
    claims = jwt.get_unverified_claims(token)
    claim = claims[RESET_FINGERPRINT_CLAIM]
    assert len(claim) == 32 and re.fullmatch(r"[0-9a-f]{32}", claim), (
        "отпечаток — не 32 hex-знака"
    )
    values = [str(value) for value in claims.values()]
    for offset in range(len(stored) - 7):
        piece = stored[offset : offset + 8]
        assert not any(piece in value for value in values), (
            f"в читаемой нагрузке токена есть кусок хеша пароля со смещения {offset}"
        )


def test_the_fingerprint_moves_with_a_new_salt_and_with_the_secret():
    """Новая соль bcrypt и другой секрет дают другой отпечаток."""
    first = hash_password("same-pass-1")
    second = hash_password("same-pass-1")
    assert first != second
    assert password_fingerprint(first, KEY) != password_fingerprint(second, KEY), (
        "смена пароля (новая соль) не сдвинула отпечаток — токен пережил бы смену"
    )
    assert password_fingerprint(first, KEY) != password_fingerprint(first, KEY + "-other"), (
        "отпечаток не зависит от секрета — вычислим без ключа"
    )


@pytest.mark.parametrize(
    "claim",
    [None, 42, [], {}, "", "отпечаток", "0" * 32],
    ids=["none", "int", "list", "dict", "empty", "non-ascii", "wrong-value"],
)
def test_a_malformed_fingerprint_claim_never_matches_and_never_raises(claim):
    stored = hash_password("some-pass-123")
    assert password_fingerprint_matches(claim, stored, KEY) is False


def test_the_matching_fingerprint_matches():
    stored = hash_password("some-pass-123")
    assert password_fingerprint_matches(password_fingerprint(stored, KEY), stored, KEY) is True
    assert password_fingerprint_matches(password_fingerprint(stored, KEY), stored, KEY + "x") is False
