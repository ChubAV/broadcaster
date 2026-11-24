import re
from unittest.mock import AsyncMock, patch

import pytest

from app.services.email_service import send_password_reset_email, send_verification_email


@pytest.mark.asyncio
async def test_send_verification_email_calls_smtp():
    with patch("app.services.email_service.aiosmtplib.send", new_callable=AsyncMock) as mock_send:
        mock_send.return_value = ({}, "OK")
        await send_verification_email(
            to_email="user@example.com",
            code="123456",
            smtp_host="smtp.test.com",
            smtp_port=587,
            smtp_user="sender@test.com",
            smtp_password="pass",
            smtp_from="noreply@test.com",
            smtp_use_tls=True,
        )
        mock_send.assert_called_once()
        call_kwargs = mock_send.call_args
        message = call_kwargs.args[0]
        assert "123456" in str(message)
        assert message["To"] == "user@example.com"
        assert message["From"] == "noreply@test.com"


@pytest.mark.asyncio
async def test_send_password_reset_email_calls_smtp():
    with patch("app.services.email_service.aiosmtplib.send", new_callable=AsyncMock) as mock_send:
        mock_send.return_value = ({}, "OK")
        await send_password_reset_email(
            to_email="user@example.com",
            code="654321",
            smtp_host="smtp.test.com",
            smtp_port=587,
            smtp_user="sender@test.com",
            smtp_password="pass",
            smtp_from="noreply@test.com",
            smtp_use_tls=True,
        )
        mock_send.assert_called_once()
        call_kwargs = mock_send.call_args
        message = call_kwargs.args[0]
        assert "654321" in str(message)
        assert message["To"] == "user@example.com"
        assert "Сброс" in message["Subject"]


@pytest.mark.asyncio
async def test_send_registration_attempt_email_calls_smtp():
    """Письмо владельцу занятого адреса — о попытке регистрации, БЕЗ кода (261124-ei9, QD-5)."""
    from app.services.email_service import send_registration_attempt_email

    with patch("app.services.email_service.aiosmtplib.send", new_callable=AsyncMock) as mock_send:
        mock_send.return_value = ({}, "OK")
        await send_registration_attempt_email(
            to_email="owner@example.com",
            smtp_host="smtp.test.com",
            smtp_port=587,
            smtp_user="sender@test.com",
            smtp_password="pass",
            smtp_from="noreply@test.com",
            smtp_use_tls=True,
        )
        mock_send.assert_called_once()
        message = mock_send.call_args.args[0]
        assert message["To"] == "owner@example.com"
        assert message["From"] == "noreply@test.com"
        assert "Попытка регистрации" in message["Subject"]
        assert "Broadcaster" in message["Subject"]
        body = message.get_content()
        assert "уже есть" in body, "письмо не говорит, что учётная запись уже есть"
        assert "войдите" in body.lower() and "восстановите пароль" in body
        assert not re.search(r"\d{6}", message["Subject"] + body), (
            "в письме о попытке есть шестизначная последовательность цифр — код"
        )
