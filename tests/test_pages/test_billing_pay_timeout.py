"""PAY-03, боевая форма: зависшая ЮKassa не останавливает ни приложение, ни людей.

ПРЕДМЕТ. Процесс `web` — ОДИН процесс uvicorn без `--workers`
(`docker-compose.prod.yml`), цикл событий в нём один на всех. До Фазы 22 вызов
`YooPayment.create` был синхронным внутри `async def`: пока ЮKassa молчала,
останавливался весь цикл — `/health`, страницы других людей, всё. Здесь это
доказано в той же форме, в какой это случается: одно приложение, один цикл
событий, подменённый SDK, который держит вызов, и параллельные запросы.

ПОЧЕМУ ВРЕМЯ СНИМАЕТСЯ ОТ ОБЩЕГО `t0`, А НЕ ПОСЛЕ `asyncio.sleep` (RESEARCH,
Pitfall 1). Блокирующий вызов в цикле останавливает и таймеры: пробуждение самой
корутины запроса ждёт, пока цикл освободится. Время, снятое ПОСЛЕ сна, показало
бы почти ноль на неизменённом коде — тест позеленел бы вакуумом. Поэтому оба
запроса отсчитываются от одного `t0`, взятого до запуска обеих задач, а из
результата вычитается ожидание второй задачи.

ПОЧЕМУ ИСХОД ПРОВЕРЯЕТСЯ ЗАГОЛОВКОМ `location`, А НЕ КОДОМ ОТВЕТА. Число
подтверждённых 302 в суите объявлено и сверяется гейтом
`tests/test_pages/test_htmx_post_pairs.py`; новые утверждения здесь его не
сдвигают. Исход назван теми, кто его видит: адресом и строками базы.

Подменённый SDK держится на `threading.Event`, который освобождается в `finally`:
поток, оставшийся ждать, дожил бы до соседних тестов.
"""
import asyncio
import threading
from unittest.mock import MagicMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base
from app.dependencies import get_db, get_settings
from app.main import create_app
from app.models.payment import Payment
from app.pages import notices

SAME_ORIGIN = {"Origin": "http://test"}
CONFIRMATION_URL = "https://yookassa.ru/checkout/payments/2c85a"

# Сколько подменённый SDK держит вызов, если его не освободили раньше. Больше
# любого срока, который ставят правила, и меньше терпения суиты.
HANG_SECONDS = 3.0
# Срок, на который правила подменяют `YOOKASSA_CALL_TIMEOUT_SECONDS` (в бою 15 с).
TEST_CALL_TIMEOUT = 0.5
# Через сколько после старта платежа уходит второй запрос.
SECOND_REQUEST_DELAY = 0.2


def _yoo_settings():
    mock_settings = MagicMock()
    mock_settings.yookassa_shop_id = "shop123"
    mock_settings.yookassa_secret_key = "secret"
    mock_settings.yookassa_return_url = "http://test/billing"
    mock_settings.app_name = "Broadcaster"
    return mock_settings


def _yoo_payment(payment_id: str = "yoo_1"):
    mock_payment = MagicMock()
    mock_payment.id = payment_id
    mock_payment.confirmation = MagicMock()
    mock_payment.confirmation.confirmation_url = CONFIRMATION_URL
    return mock_payment


def _hanging_sdk(release: threading.Event, payment_id: str = "yoo_1"):
    """Подмена вызова SDK, который ждёт `release`, а потом отдаёт платёж.

    Ждёт НАСТОЯЩЕЙ блокировкой потока (`Event.wait`), а не `asyncio.sleep`: так
    ведёт себя сетевой вызов `requests`, и только такая подмена останавливает
    цикл событий на неизменённом коде.
    """

    def _create(body, idempotency_key):
        release.wait(HANG_SECONDS)
        return _yoo_payment(payment_id)

    return patch("app.services.payment_service.YooPayment.create", side_effect=_create)


def _healthy_sdk(payment_id: str = "yoo_2"):
    return patch(
        "app.services.payment_service.YooPayment.create",
        return_value=_yoo_payment(payment_id),
    )


def _settings_patches():
    """Настройки ЮKassa модуля сервиса и срок ожидания, укороченный до долей секунды."""
    return (
        patch("app.services.payment_service.get_settings", return_value=_yoo_settings()),
        patch(
            "app.services.payment_service.YOOKASSA_CALL_TIMEOUT_SECONDS",
            TEST_CALL_TIMEOUT,
            create=True,
        ),
    )


async def _rows(db: AsyncSession) -> list[tuple[str, str | None]]:
    db.expire_all()
    result = await db.execute(
        select(Payment.status, Payment.yookassa_payment_id).order_by(Payment.id)
    )
    return [(status, yoo_id) for status, yoo_id in result.all()]


@pytest.mark.asyncio
async def test_tracer_health_answers_while_the_sdk_call_hangs(
    authed_client: AsyncClient, db_session: AsyncSession
):
    """Пока ЮKassa держит вызов, `/health` отвечает; по сроку человек видит отказ.

    Сквозной срез PAY-03 (D-03, D-05, D-06): вызов SDK уходит из цикла событий,
    ограничен сроком, а исход намерения назван — резерв погашен без идентификатора
    платежа, человек получает тот же понятный отказ, что при отказе SDK.
    """
    release = threading.Event()
    settings_patch, timeout_patch = _settings_patches()
    loop = asyncio.get_running_loop()

    async def pay():
        return await authed_client.post(
            "/billing/subscribe",
            data={},
            headers=SAME_ORIGIN,
            follow_redirects=False,
        )

    async def health():
        await asyncio.sleep(SECOND_REQUEST_DELAY)
        response = await authed_client.get("/health")
        return response, loop.time() - t0

    with settings_patch, timeout_patch, _hanging_sdk(release):
        t0 = loop.time()
        try:
            pay_response, (health_response, elapsed) = await asyncio.gather(
                pay(), health()
            )
        finally:
            release.set()

    assert health_response.status_code == 200
    assert elapsed < SECOND_REQUEST_DELAY + TEST_CALL_TIMEOUT, (
        f"цикл событий стоит, пока висит ЮKassa: /health через {elapsed:.2f} с"
    )
    assert pay_response.headers["location"] == f"/billing?notice={notices.PAYMENT_FAILED}"
    assert await _rows(db_session) == [("expired", None)]


@pytest.mark.asyncio
async def test_a_timeout_leaves_an_expired_reserve_and_the_next_attempt_is_free(
    authed_client: AsyncClient, db_session: AsyncSession
):
    """Таймаут не запирает человека потолком: вторая попытка проходит (D-04).

    Резерв первой попытки гасится в `expired` без идентификатора платежа, а
    частичный уникальный индекс видит только `pending` — поэтому вторая попытка
    ложится рядом строкой `pending` с идентификатором нового платежа.
    """
    release = threading.Event()
    settings_patch, timeout_patch = _settings_patches()

    with settings_patch, timeout_patch, _hanging_sdk(release):
        try:
            first = await authed_client.post(
                "/billing/subscribe",
                data={},
                headers=SAME_ORIGIN,
                follow_redirects=False,
            )
        finally:
            release.set()

    assert first.headers["location"] == f"/billing?notice={notices.PAYMENT_FAILED}"

    with _settings_patches()[0], _healthy_sdk("yoo_2"):
        second = await authed_client.post(
            "/billing/subscribe",
            data={},
            headers=SAME_ORIGIN,
            follow_redirects=False,
        )

    assert second.headers["location"] == CONFIRMATION_URL
    assert await _rows(db_session) == [("expired", None), ("pending", "yoo_2")], (
        "повторная попытка упёрлась в потолок после таймаута"
    )


@pytest_asyncio.fixture
async def two_people_app(tmp_path, test_settings):
    """Приложение, где у КАЖДОГО запроса своя сессия базы, и два человека на одном цикле.

    ОБЩАЯ СЕССИЯ ФИКСТУРЫ `client` ЗДЕСЬ НЕ ГОДИТСЯ (`tests/conftest.py`): страница
    второго человека делила бы сессию базы с платежом первого, и правило судило бы
    сериализацию на сессии, а не цикл событий. Поэтому движок стоит на ВРЕМЕННОМ ФАЙЛЕ
    (база в памяти у каждого соединения своя), а `get_db` отдаёт новую сессию на запрос,
    как в эксплуатации. Два клиента делят ОДИН `ASGITransport`, то есть один цикл.
    """
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'pay.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    app = create_app(settings=test_settings)

    async def per_request_session():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = per_request_session
    app.dependency_overrides[get_settings] = lambda: test_settings

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as first:
        async with AsyncClient(transport=transport, base_url="http://test") as second:
            for client, email in ((first, "first@test.com"), (second, "second@test.com")):
                await client.post(
                    "/api/auth/register",
                    json={"email": email, "password": "testpass123", "name": "T"},
                )
                await client.post(
                    "/login",
                    data={"email": email, "password": "testpass123"},
                    follow_redirects=False,
                )
            yield first, second

    await engine.dispose()


@pytest.mark.asyncio
async def test_another_persons_page_answers_while_a_payment_hangs(two_people_app):
    """Пока платёж человека A висит, страница `/billing` человека B отвечает вовремя (D-06).

    Срок ожидания платежа здесь подменён на 5 с, то есть платёж A висит всё время
    замера: выручает не срок, а то, что вызов SDK не держит цикл событий.
    """
    first, second = two_people_app
    release = threading.Event()
    loop = asyncio.get_running_loop()

    async def pay_first():
        return await first.post(
            "/billing/subscribe",
            data={},
            headers=SAME_ORIGIN,
            follow_redirects=False,
        )

    async def page_of_second():
        await asyncio.sleep(SECOND_REQUEST_DELAY)
        response = await second.get("/billing")
        return response, loop.time() - t0

    with patch(
        "app.services.payment_service.get_settings", return_value=_yoo_settings()
    ), patch(
        "app.services.payment_service.YOOKASSA_CALL_TIMEOUT_SECONDS", 5.0, create=True
    ), _hanging_sdk(release):
        t0 = loop.time()
        payment = asyncio.create_task(pay_first())
        try:
            response, elapsed = await page_of_second()
        finally:
            release.set()
            await payment

    assert response.status_code == 200
    assert elapsed < SECOND_REQUEST_DELAY + TEST_CALL_TIMEOUT, (
        f"страница другого человека ждала висящий платёж: {elapsed:.2f} с"
    )
