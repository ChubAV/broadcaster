from email.message import EmailMessage

import aiosmtplib


async def send_verification_email(
    to_email: str,
    code: str,
    smtp_host: str,
    smtp_port: int,
    smtp_user: str,
    smtp_password: str,
    smtp_from: str,
    smtp_use_tls: bool = True,
) -> None:
    """Send a verification code email via SMTP."""
    msg = EmailMessage()
    msg["From"] = smtp_from
    msg["To"] = to_email
    msg["Subject"] = f"Код подтверждения: {code}"
    msg.set_content(
        f"Ваш код подтверждения для регистрации в Broadcaster: {code}\n\n"
        f"Код действителен 10 минут.\n\n"
        f"Если вы не запрашивали этот код, проигнорируйте это письмо."
    )

    # use_tls=True → implicit SSL (port 465)
    # start_tls=True → STARTTLS (port 587)
    use_tls = smtp_use_tls and smtp_port == 465
    start_tls = smtp_use_tls and smtp_port != 465

    await aiosmtplib.send(
        msg,
        hostname=smtp_host,
        port=smtp_port,
        username=smtp_user,
        password=smtp_password,
        use_tls=use_tls,
        start_tls=start_tls,
        timeout=10,
    )


async def send_password_reset_email(
    to_email: str,
    code: str,
    smtp_host: str,
    smtp_port: int,
    smtp_user: str,
    smtp_password: str,
    smtp_from: str,
    smtp_use_tls: bool = True,
) -> None:
    """Send a password reset code email via SMTP."""
    msg = EmailMessage()
    msg["From"] = smtp_from
    msg["To"] = to_email
    msg["Subject"] = f"Сброс пароля: {code}"
    msg.set_content(
        f"Код для сброса пароля в Broadcaster: {code}\n\n"
        f"Код действителен 10 минут.\n\n"
        f"Если вы не запрашивали сброс пароля, проигнорируйте это письмо."
    )

    use_tls = smtp_use_tls and smtp_port == 465
    start_tls = smtp_use_tls and smtp_port != 465

    await aiosmtplib.send(
        msg,
        hostname=smtp_host,
        port=smtp_port,
        username=smtp_user,
        password=smtp_password,
        use_tls=use_tls,
        start_tls=start_tls,
        timeout=10,
    )


async def send_registration_attempt_email(
    to_email: str,
    smtp_host: str,
    smtp_port: int,
    smtp_user: str,
    smtp_password: str,
    smtp_from: str,
    smtp_use_tls: bool = True,
) -> None:
    """Send a "someone tried to register with your address" email via SMTP.

    Уходит владельцу адреса, который уже занят, когда кто-то начинает на него
    регистрацию (quick-задача 261124-ei9, QD-5). ⚠️ КОДА И ССЫЛОК С ТОКЕНАМИ В
    ПИСЬМЕ НЕТ: шаг адреса регистрации не различает занятый и свободный адрес, и
    письмо — единственное место, где владелец узнаёт, что учётная запись уже
    есть. Завершить регистрацию на занятый адрес по этому письму нельзя.
    """
    msg = EmailMessage()
    msg["From"] = smtp_from
    msg["To"] = to_email
    msg["Subject"] = "Попытка регистрации в Broadcaster"
    msg.set_content(
        "Кто-то попытался зарегистрироваться в Broadcaster с вашим адресом.\n\n"
        "Учётная запись с этим адресом уже есть — войдите в неё или восстановите "
        "пароль через «Забыли пароль?» на экране входа.\n\n"
        "Если это были не вы — проигнорируйте это письмо: доступа к вашей "
        "учётной записи никто не получил."
    )

    use_tls = smtp_use_tls and smtp_port == 465
    start_tls = smtp_use_tls and smtp_port != 465

    await aiosmtplib.send(
        msg,
        hostname=smtp_host,
        port=smtp_port,
        username=smtp_user,
        password=smtp_password,
        use_tls=use_tls,
        start_tls=start_tls,
        timeout=10,
    )
