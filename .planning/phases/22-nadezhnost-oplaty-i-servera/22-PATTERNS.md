# Phase 22: Надёжность оплаты и сервера - Pattern Map

**Mapped:** 2026-11-25
**Files analyzed:** 14 (7 изменяемых в `app/`, 3 compose/justfile/скрипт, 4 новых или переписываемых теста)
**Analogs found:** 14 / 14
**Источники:** 22-CONTEXT.md, 22-RESEARCH.md (прочитан целиком), код читан с file:line. Все аналоги — отслеживаемые git-файлы (`app/`, `tests/`, `docker-compose*.yml`, `justfile`); зеркал `.gsd/capabilities` нет.

## File Classification

| Файл | Роль | Поток данных | Ближайший аналог | Качество |
|------|------|--------------|------------------|----------|
| `app/services/payment_service.py` (`ImplausiblePriceError`, проверка цены) | сервис | request-response | `PendingIntentCapError` (:170) + блок резерва (:618-642) | exact |
| `app/services/payment_service.py` (поток + `wait_for` + адаптер, `PaymentCreationTimeout`) | сервис | request-response (внешний вызов) | ветка `YooPayment.create` / `except Exception` (:722-775) | exact |
| `app/pages/billing.py` (ветка `except ImplausiblePriceError`) | страничный обработчик | request-response | ветка `PendingIntentCapError` (:352-360) | exact |
| `app/services/worker_control.py` (new) | сервис-шов | event-driven (Celery) | `ensure_wa_container` (`app/messengers/whatsapp.py:25-42`) + `celery.send_task` (`app/pages/accounts.py:782`) | role-match |
| `app/worker/tasks.py` (`start_wa_worker`, `start_max_worker`) | Celery-задача | event-driven | `manage_wa_containers` (:643-680) | exact |
| `app/pages/accounts.py` (8 конструкций мессенджера → `bridge_url=`) | страничный обработчик | request-response | `WhatsAppMessenger.__init__(bridge_url=)` (`whatsapp.py:20-22`) | role-match |
| `app/pages/admin.py` (`admin_restart_worker`) | страничный обработчик | request-response | сам файл :940-985 (`run_in_threadpool(manager.start_container …)`) | exact |
| `docker-compose.prod.yml`, `docker-compose.yml` | config | — | сервис `celery-worker-default` (сокет остаётся) | exact |
| `justfile` (`prod-backfill-phones`) + `scripts/backfill_account_phones.py` (тексты) | config | batch | сам рецепт :182 | exact |
| `tests/test_infra/test_web_has_no_docker_access.py` (new) | тест-гейт | transform (YAML) | `tests/test_infra/test_web_service_is_single_process.py` + `yaml.safe_load` из `tests/test_pages/test_https_asset_scheme.py:22,47` | role-match |
| `tests/test_services/test_payment_price_plausibility.py` (new) | тест | request-response | `tests/test_services/test_payment_intent_cap.py` (`_sdk`, `_failing_sdk`, `_subscribe`) | exact |
| `tests/test_services/test_payment_sdk_timeout.py` (new, D-06 + отмена + адаптер) | тест | request-response | тот же файл + замер RESEARCH Q-E/Q-D | role-match |
| `tests/test_pages/test_admin_panel.py`, `test_confirm_delete_transport.py` (переписать подмены) | тест | request-response | сами файлы :720-897, :510, AST-гейт :970-1011 | exact |
| `tests/test_scripts/test_backfill_account_phones.py` (:2159-2171, переписать) | тест | transform | сам тест | exact |

## Pattern Assignments

### `app/services/payment_service.py`: проверка цены PAY-04 (service, request-response)

**Analog:** `PendingIntentCapError` (`:170-195`) и блок резерва (`:618-642`).

**Свой тип исключения** — НЕ подкласс `PaymentCreationError` (обработчик поймал бы его веткой «попробуйте ещё раз»). Докстринг в форме аналога: «ЗАЧЕМ СВОЙ ТИП», «ТЕКСТ НА ЭКРАН НЕ УХОДИТ (T-05-47)», фиксированное сообщение без цены.
```python
class PendingIntentCapError(Exception):
    """Мы отказали во втором одновременном подписочном намерении. НЕ ЮKassa.
    ЗАЧЕМ СВОЙ ТИП, А НЕ `PaymentCreationError`. ...
    ТЕКСТ ЭТОГО ИСКЛЮЧЕНИЯ НА ЭКРАН НЕ УХОДИТ (T-05-47, T-05-96). ..."""
```

**Место проверки** — первая инструкция подписочной ветки, ДО `_expire_stale_intents` (он коммитит, :319):
```python
reserved: Payment | None = None
if kind == KIND_SUBSCRIPTION:
    # <-- сюда: проверка цены (D-01), до уборки и резерва
    await _expire_stale_intents(db, user_id, datetime.now(timezone.utc))
    reserved = await _reserve_subscription_intent(...)
_configure_yookassa()
```

**Разбор цены** (Q-G): `re.fullmatch(r"[0-9]+(\.[0-9]{1,2})?", price)` -> `Decimal` -> `is_finite()` -> `>= MIN_PLAUSIBLE_PRICE = Decimal("100.00")` (D-02, именованная константа рядом, не настройка). Нечитаемая, ноль, отрицательная, `NaN` дают отказ, а не исключение `InvalidOperation`.

**Журнал** — по соглашению `error`, свой ключ (`payment_service.py:756-766`):
```python
logger.error("subscription_price_implausible", user_id=user_id, price=price, floor=str(MIN_PLAUSIBLE_PRICE))
raise ImplausiblePriceError("...фиксированный текст...")
```
Вебхук проверку НЕ делает (D-29); стартовой валидации нет (05-28, 05-34).

---

### `app/services/payment_service.py`: таймаут SDK PAY-03 (service, request-response)

**Analog:** `:688-775`. Сохранить без изменений порядок «ключ -> вызов -> ветка отказа -> дозапись id».

**Исходный вызов** (:688, :722-735) — его оборачиваем, тело и позиционные аргументы `(body, idempotency_key)` не менять (подмены `patch("app.services.payment_service.YooPayment.create", ...)` в 73 тестах работают из потока):
```python
idempotency_key = str(uuid.uuid4())
try:
    payment = YooPayment.create({...}, idempotency_key)
except Exception as exc:
    if reserved is not None:
        reserved.status = STATUS_EXPIRED
        await db.commit()
    logger.error("payment_create_failed", user_id=user_id, kind=kind, plan=plan,
                 package_name=package_name, messages=messages_count, amount=price,
                 error_type=type(exc).__name__, error=str(exc))
    raise PaymentCreationError("ЮKassa не создала платёж") from exc
```

**Целевая форма** (RESEARCH Pattern 1, замерено): выделенный `ThreadPoolExecutor(max_workers=8, thread_name_prefix="yookassa")`, `loop.run_in_executor(_YOOKASSA_EXECUTOR, YooPayment.create, body, idempotency_key)` под `asyncio.wait_for(..., YOOKASSA_CALL_TIMEOUT_SECONDS=15.0)`. Не `asyncio.to_thread` (общий пул, им пользуется `app/services/image_upload.py:444`).

Новые ветки `except` строго в порядке: `asyncio.TimeoutError` (до `Exception`; гасит резерв в `expired` БЕЗ `yookassa_payment_id`, `logger.error("payment_create_timeout", user_id, kind, amount, timeout_seconds, idempotency_key)`, `raise PaymentCreationTimeout(...)`, где `PaymentCreationTimeout(PaymentCreationError)` и страница показывает прежний `PAYMENT_FAILED`), затем `asyncio.CancelledError` (резерв в `expired` через `await asyncio.shield(db.commit())`, re-raise), затем прежний `Exception`.

**Адаптер таймаута** (Pattern 2): подкласс `requests.adapters.HTTPAdapter`, `send` подставляет `timeout=(5, 10)` когда не задан; монтируется поверх `ApiClient.get_session` с переносом `retries` штатного адаптера. `Configuration.timeout` НЕ таймаут (Pitfall 3). Закрепить тестом на адаптер сессии (A5).

Решение владельца (RESOLVED, вариант A): никаких ключей идемпотентности в БД, детерминированных ключей и GET/отмены после таймаута (B, C отвергнуты).

---

### `app/pages/billing.py`: ветка отказа (page handler, request-response)

**Analog:** `:352-367`. Ветка `ImplausiblePriceError` стоит ПЕРЕД `PendingIntentCapError`, независима от `PaymentCreationError`:
```python
    except PendingIntentCapError:
        return await respond(request, redirect="/billing", notice=notices.PAYMENT_PENDING)
    except PaymentCreationError:
        return await respond(request, redirect="/billing", notice=notices.PAYMENT_FAILED)
```
Новая: `return await respond(request, redirect="/billing", notice=notices.PAYMENT_DISABLED)`. Код реестра уже есть (`app/pages/notices.py:98-100`), реестр и множество `{"PAYMENT_FAILED","PAYMENT_DISABLED","PAYMENT_PENDING"}` в `test_billing_payment_errors.py:502-516` не меняются. Текст исключения на экран не выходит. Комментарий-обоснование в стиле соседней ветки.

---

### `app/worker/tasks.py`: тонкие задачи (Celery task, event-driven)

**Analog:** `manage_wa_containers` (`:643-660`): импорт менеджера ВНУТРИ функции (подмена в модуле менеджера работает), декоратор `@shared_task(name="app.worker.tasks....")`.
```python
@shared_task(name="app.worker.tasks.manage_wa_containers")
def manage_wa_containers():
    import redis as redis_lib
    from app.services.wa_container_manager import (
        start_container,
        cleanup_exited_containers,
    )
```
Новые `start_wa_worker(account_id: int)` и `start_max_worker(account_id: int)`: только `start_container(account_id)`, секунды, аргумент один `int`. Никаких универсальных задач «запусти образ с такими параметрами» (Anti-Pattern). Ожидание готовности в задаче не делать (`--concurrency=2`).

---

### `app/services/worker_control.py` (new, service-шов без `docker`)

**Analogs:** `ensure_wa_container` (`app/messengers/whatsapp.py:25-42`) как прежняя логика «есть ли жив, иначе стартуем и ждём», и постановка задач `celery.send_task("app.worker.tasks.sync_wa_groups", args=[account_id])` (`app/pages/accounts.py:782`, :1052, :1167).
```python
cached_endpoint = get_wa_endpoint(account_id)       # Redis wa:endpoint:{id}
running_endpoint = get_container_endpoint(account_id)
if cached_endpoint and running_endpoint and wait_for_container_ready(account_id):
    return running_endpoint
endpoint = start_container(account_id)
```
В новом модуле: нет `import docker` и нет импорта менеджеров; `async ensure_worker(channel, id)` читает `wa:endpoint:*`/`max:endpoint:*` из Redis, `GET {endpoint}/health` через `httpx.AsyncClient` + `asyncio.sleep(1)` до 30 с, иначе `send_task("app.worker.tasks.start_wa_worker", [id])` и опрос; провал даёт названное исключение. Для админки `request_restart` = `send_task(...).get(timeout=N)` внутри `run_in_threadpool` (Pitfall 8, A6 проверить тестом). Имена функций БЕЗ подстроки `container` (AST-гейт `test_admin_panel.py:970-1011`). `web` импортирует модуль ЦЕЛИКОМ.

---

### `app/pages/accounts.py` (8 конструкций мессенджера)

**Analog:** конструктор `WhatsAppMessenger(session_id, bridge_url=...)` и свойство, которое при заданном `_bridge_url` Docker не трогает (`whatsapp.py:70-80`):
```python
self._bridge_url = bridge_url.rstrip("/") if bridge_url else None
@property
def bridge_url(self) -> str:
    if self._bridge_url:
        return self._bridge_url
    endpoint = ensure_wa_container(int(self.session_id))
```
Места: строки 708, 762, 981, 1028, 1156/1158, 1348, 1353. Перед каждой: `endpoint = await worker_control.ensure_worker(...)`, затем `Messenger(session_id=..., bridge_url=endpoint)`. Аналог для MAX: `app/messengers/max.py:25-34`. Celery-сторона (`messenger_factory.py:18,20`, `tasks.py:507,514`) остаётся с ленивым `ensure_*`.

---

### `app/pages/admin.py`: `admin_restart_worker`

**Analog:** сам файл `:940-985` (try -> `run_in_threadpool(manager.start_container, account.id)` -> `except Exception` -> `logger.warning("worker_restart_failed", ...)` -> `notices.WORKER_RESTART_FAILED`; успех — `logger.info("worker_restarted", ...)`). Заменить вызов на шов `worker_control`, ОСТАВИТЬ `WORKER_RESTART_FAILED` для обоих отказов (Q2 RESOLVED), различать причину полем в `logger.warning`. `WORKER_RESTART_MANAGERS` (:277) по смыслу «каналов нет» остаётся или заменяется на карту каналов; комментарий «модули целиком» сохранить. Импорт `wa_container_manager`/`max_container_manager` в `admin.py:121` убрать (иначе `'docker' in sys.modules` останется True).

---

### `docker-compose.prod.yml` / `docker-compose.yml`

**Analog:** `celery-worker-default` (сокет остаётся, `:137`). Удалить у `web` (:107-108, dev: `docker-compose.yml:30`):
```yaml
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
```
Блок `web`, команду uvicorn (`:103`, `--forwarded-allow-ips`) и healthcheck не трогать (их читают `test_web_service_is_single_process`, `test_https_asset_scheme`, `test_billing_webhook_proxy_headers`, `test_deploy_applies_migrations_before_serving`). Выкат на бою — шаг владельца.

---

### `justfile` `prod-backfill-phones` и `scripts/backfill_account_phones.py`

**Analog:** `justfile:182`:
```
docker compose -f docker-compose.prod.yml exec -T web uv run python scripts/backfill_account_phones.py --telegram-from-container {{ args }}
```
Заменить `web` на `celery-worker-default`. Тексты «только из боевого контейнера `web`» (докстринг ~31, ~765, справка флага) переписать на «из боевого контейнера»; фрагменты, которые проверяет `test_script_help_runs_and_says_it_writes`, не трогать.

---

### `tests/test_infra/test_web_has_no_docker_access.py` (new, gate по compose)

**Analog:** `tests/test_infra/test_web_service_is_single_process.py` (структура: длинный докстринг-рассуждение «ЗАЧЕМ», «ЗУБЫ ГЕЙТА ДОКАЗАНЫ» контролями `-k control`, отдельное утверждение «область не найдена») и `tests/test_pages/test_https_asset_scheme.py:22,47`:
```python
import yaml
REPO_ROOT = Path(__file__).resolve().parents[2]
PROD_COMPOSE = REPO_ROOT / "docker-compose.prod.yml"
compose = yaml.safe_load(PROD_COMPOSE.read_text(encoding="utf-8"))
```
Отличие от аналога: разбор через `yaml.safe_load` (раскрывает `<<: *app-base`), а не построчный `_service_block` (:116-141), потому что текст не видит наследования (Q-K, Pitfall 10). Параметризовать по `docker-compose.prod.yml` и `docker-compose.yml`. Шесть классов нарушений (сокет в короткой и длинной форме и каталоги с сокетом, `DOCKER_HOST`, `privileged/pid/network_mode/userns_mode: host`, `cap_add`, `devices`, `volumes_from` рекурсивно); зелёный контроль: `celery-worker-default` с сокетом не судится; красные контроли на изменённых копиях (якорь `x-app-base`, `:ro`, `/var/run:/var/run`). Плюс замер субпроцессом `python -I -c "from app.main import create_app; import sys; print('docker' in sys.modules)"` -> False после правки. Прототип: RESEARCH §Code Examples (`offences()`). Ссылка в докстринге на D-07 и OPS-01; границы (`env_file`, именованные тома) выписать.

---

### `tests/test_services/test_payment_price_plausibility.py` (new)

**Analog:** `tests/test_services/test_payment_intent_cap.py`: хелперы `_sdk()` (:83, отдаёт мок наружу), `_failing_sdk()` (:103), `_user` (:114), `_subscribe` (:159), `_rows`:
```python
with _sdk("yoo_new") as create_mock:
    with pytest.raises(ImplausiblePriceError):
        await create_payment(db, user_id=user.id, price="0.05", kind=KIND_SUBSCRIPTION,
                             plan=None, package_name=None, messages_count=None, switch_authorized=None)
assert create_mock.call_count == 0 and await _rows(db, user) == []
```
Образец формы утверждения «отказ не дошёл до SDK»: `test_the_refusal_never_reaches_yookassa`. Значения отказа: `0.05, 1.00, 30.00, -5, NaN, abc, 0, 99.99` + контроли `" 100 "`, `"１００"`, `"1e3"`, `"100_0"`, `"+100"`; проходят `100.00`, `3000.00`. Утверждать запись журнала `subscription_price_implausible` с ценой и порогом. На странице: `302 /billing?notice=payment_disabled`. `_yoo_settings()` из аналога подменять через `app.services.payment_service.get_settings`.

---

### `tests/test_services/test_payment_sdk_timeout.py` (new)

**Analog:** тот же файл, плюс замеры RESEARCH Q-D/Q-E. Образцы: `test_a_failed_sdk_call_expires_its_own_reserve` (:640-661, `rows[0].status == STATUS_EXPIRED`, `yookassa_payment_id is None`) и `test_a_reserve_killed_by_the_sdk_does_not_block_the_next_attempt` (:664-685). Зависающий фейк: `threading.Event.wait(5)` с `release.set()` в `finally`; `/health` мерить от общего `t0` (иначе вакуумно-зелёный, Pitfall 1), порог 0,5 с при блокировке 1,5 с; одновременный запрос только `/health` (фикстура `client` делит одну сессию БД, `tests/conftest.py:56-57`). Тест отмены: `asyncio.create_task(create_payment(...))`, `cancel()` на 0,3 с, ждать `('expired', None)`. Красное на `HEAD` доказывать текстом падения (замеры: `/health` 1,33 с; `('pending', None)`).

---

### Переписываемые тесты (OPS-01)

- `tests/test_pages/test_admin_panel.py:720-897`: подмены `patch("app.services.wa_container_manager.start_container", ...)` -> подмена функции в `app.services.worker_control` (модуль целиком). Расширять, не ослаблять; контроли «чужой источник и неизвестный аккаунт не доходят до шва» сохранить. AST-гейт `test_the_container_api_lives_only_in_the_restart_handler` (:970-1011) не менять, имена шва без `container`.
- `tests/test_pages/test_confirm_delete_transport.py:510`: то же.
- `tests/test_scripts/test_backfill_account_phones.py:2159-2171`: заменить ожидаемую строку на `... exec -T celery-worker-default uv run python scripts/backfill_account_phones.py --telegram-from-container --account-id 7`; локальная часть без изменений.
- Подмены `app.messengers.whatsapp.ensure_wa_container` (`tests/test_whatsapp_routing.py:87-101`, `test_sync_groups.py:682`) остаются валидными для воркерной стороны.

## Shared Patterns

### Названный след в журнале вместо тихого отката
**Source:** `app/services/payment_service.py:756-766` (`logger.error("payment_create_failed", ...)`, `error`, не `warning`).
**Apply to:** `subscription_price_implausible`, `payment_create_timeout`. Текст чужого исключения на экран не идёт (T-05-47).

### Отказ до сети
**Source:** `payment_service.py:618-642`, тест `test_the_refusal_never_reaches_yookassa`.
**Apply to:** проверка цены (до уборки и резерва).

### Коды реестра, не новые слова
**Source:** `app/pages/notices.py:98-100, 206-208`; `respond(request, redirect=..., notice=...)`.
**Apply to:** `PAYMENT_DISABLED` (цена), `PAYMENT_FAILED` (таймаут), `WORKER_RESTART_FAILED` (оба отказа админки).

### Модули менеджеров/швов импортируются целиком
**Source:** `app/pages/admin.py:268-278`.
**Apply to:** `worker_control` в `admin.py` и `accounts.py`, чтобы тест подменял функцию в её модуле.

### Сквозные гейты (называть в КАЖДОМ плане)
`tests/test_pages/test_htmx_post_pairs.py` (`POST_PAIR_CASES_DECLARED = 81`, `PAIRED_302_ASSERTIONS_DECLARED = 193`; поднимать только прогоном), `tests/test_pages/test_htmx_gates.py` (`OWN_RESPONSE_EXITS`), пары `*_degrades_without_htmx`, `test_schedule_invariants.py` (10-55#9), `test_billing_payment_errors.py`, `test_phone_privacy_gate.py`, `test_phone_gates_parity.py`, `tests/test_planning/` (перепись запретов: `uv run python scripts/prohibitions_census.py --seed-registry`; `T-NN` уникальны между планами). Гейт перед коммитом только через `&&`. Полная суита ~46 мин, таймаут 5400.

## No Analog Found

| Файл | Роль | Поток | Причина |
|------|------|-------|---------|
| адаптер `HTTPAdapter` с таймаутом для SDK | утилита | request-response | В проекте нет таймаутов поверх `requests`; брать RESEARCH Pattern 2 |
| выделенный `ThreadPoolExecutor` для SDK | утилита | request-response | Живых аналогов нет (`image_upload.py:444` использует пул по умолчанию); брать RESEARCH Pattern 1 |
| async-ожидание `/health` воркера через `httpx.AsyncClient` | сервис | polling | Прежний `wait_for_container_ready` синхронный (`time.sleep`), в Celery/`web` аналога async нет |

## Metadata

**Analog search scope:** `app/services`, `app/pages`, `app/worker`, `app/messengers`, `tests/test_infra`, `tests/test_services`, `tests/test_pages`, `docker-compose*.yml`, `justfile`
**Files scanned:** ~18 (выборочно, по указателям RESEARCH)
**Pattern extraction date:** 2026-11-25
