# Phase 22: Надёжность оплаты и сервера - Research

**Researched:** 2026-11-25
**Domain:** платёжный путь FastAPI (синхронный SDK ЮKassa внутри `async def`, один процесс uvicorn), проверка правдоподобия цены, снятие доступа к Docker с процесса `web` (Celery как транспорт управления контейнерами), машинное правило по `docker-compose.prod.yml`
**Confidence:** HIGH по коду, по SDK и по красным/зелёным наборам (всё прочитано и прогнано в этой сессии на копиях дерева); MEDIUM по поведению ЮKassa на краях (срок жизни неоплаченного платежа, форматы суммы) — документация это не называет, помечено `[ASSUMED]`.

**Как читать метки.** `[VERIFIED: путь:строки]` — файл открыт в этой сессии, значение процитировано дословно рядом; `[VERIFIED: замер …]` — команда прогнана на копии дерева в этой сессии, результат приведён; `[CITED: …]` — документация; `[ASSUMED]` — знание без проверки (собрано в «Assumptions Log»). Проза по-русски, идентификаторы и пути — как в коде.

**Как делались замеры.** Дерево `HEAD` распаковано (`git archive`) в две копии в каталоге-черновике сессии; боевое дерево НЕ правилось. Копия A — гипотетические правки PAY-03 (поток + таймаут) и PAY-04 (порог цены) в `payment_service.py` и `billing.py`; копия B — чистый `HEAD` (контроль «красно на сегодняшнем коде»). Тесты гнались интерпретатором боевого `.venv` из корня копии. Полную суиту (~46 мин) не гоняли.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

### Как получены решения
Владелец лично решил D-01 и D-02 (2026-11-25, `/gsd-discuss-phase 22`). Оба раза выбран вариант
«(Рекомендуется)». Перед вопросом владельцу показали находки разведки (см. `<code_context>`) и
умолчания по PAY-03 и OPS-01. Возражений не было, поэтому D-03…D-08 приняты по умолчанию при
делегировании. Роадмап отдаёт владельцу только форму проверки цены, а механику PAY-03 и OPS-01
поручает разведке.

### ⚠️ Находка, которая меняет постановку PAY-04
Подписки «на десятилетия» в коде больше нет. План 05.1-07 (коммит `7f35c89b`) снял расчёт дней по
цене: `prorated_days`, `_plan_price` и `unreadable="span"` удалены. Сейчас любой подтверждённый
платёж сдвигает срок ровно на месяц: `_apply_extension` → `next_expiry`
(`app/application/billing/subscription_period.py:182`). Таблица замеров из todo
`plan-price-credibility-bound` (46 190 / 923 800 дней) описывает снятую модель. Тест-закрепление
`test_a_span_that_the_calendar_can_express_is_not_capped` в `tests/` отсутствует, его сняли вместе с
расчётом. Это подтверждает замечание роадмапа: «по имени не найдено».

Остаточный риск стал тише, но не исчез. Опечатка `SUBSCRIPTION_PRICE=0.05` в `.env` означает, что
человек платит 5 копеек и получает полный месяц: HTTP 200, в журнале ничего. Критерий 3 роадмапа
(«не раздаёт доступ на десятилетия молча») по форме уже выполнен. По смыслу («неправдоподобная цена
обнаруживается и называется») он закрывается решениями D-01 и D-02.

### Решения владельца (PAY-04)
- **D-01: при неправдоподобной цене сервер не берёт оплату.** Решение владельца 2026-11-25.
  - Проверка стоит на пути создания подписочного платежа **до обращения к ЮKassa** и **до резерва
    намерения**. Отказ не должен занимать место открытого намерения (`uq_payments_open_subscription_intent`)
    и не должен оставлять у ЮKassa платёж, которого нет в базе (рассуждение `payment_service.py:627`).
  - Человек видит понятный отказ оплаты, а не 500 и не бесконечное ожидание. Он похож на
    существующие отказы страницы оплаты: например «Оплата временно недоступна». Текст и форму ответа
    выбирает планировщик в пределах существующих отказов `app/pages/billing.py`.
  - В журнал уходит своя запись уровня `error`: событие с собственным именем, с текущей ценой и
    порогом. «Цена неправдоподобна» не должна сливаться ни с отказом SDK, ни с отказом потолка
    намерения (BILL-07 Фазы 5: расхождение не подменяется обычным откатом без своего следа).
  - **Это не стартовая валидация конфига** и не обход отклонённого в Фазе 5 (`05-28-PLAN.md`,
    `05-34-PLAN.md`: «MUST NOT чинить это стартовой валидацией конфига»). Проверка идёт в работе, на
    каждом платеже, и видит текущее значение цены. Приложение по-прежнему стартует с любой ценой.
    Отказ выдаётся только в момент попытки оплаты.
  - **D-29 Фазы 5 не нарушается.** Оплаченные дни не обрезаются, а уже прошедшие платежи и
    уведомления обрабатываются как прежде. Вебхук эту проверку НЕ выполняет: деньги, которые
    ЮKassa уже списала, обязаны дать месяц, иначе получится «взяли деньги и не дали ничего».
- **D-02: порог — 100 ₽, константа в коде.** Решение владельца 2026-11-25.
  - Цена строго ниже `100.00` считается неправдоподобной. Ловит `"0.05"`, `"1.00"`, `"30.00"`.
    Сдвиг запятой на один знак (`"300.00"`) не ловится, и владелец это принял.
  - Порог — именованная константа рядом с местом проверки, а не вторая настройка в `.env`.
    Комментарий `app/config.py:106` («единственное число цены в конфиге») остаётся правдой. Вариант
    «порог отдельной настройкой» ОТВЕРГНУТ ВЛАДЕЛЬЦЕМ. Вариант «в 10 раз ниже последних оплат из
    базы» тоже ОТВЕРГНУТ ВЛАДЕЛЬЦЕМ.
  - Нечитаемую, нулевую, отрицательную и нефинитную цену проверка отвергает так же, как цену ниже
    порога, а не падает исключением. Способ разбора строки (`Decimal`) выбирает планировщик.
  - Изменить порог можно только правкой кода. Правило, закрепляющее порог, ссылается на D-02.

### Умолчания (PAY-03) — приняты по умолчанию при делегировании
- **D-03: вызов `YooPayment.create` уходит из цикла событий в поток и ограничен таймаутом.** Точная
  механика — `asyncio.to_thread` / `run_in_executor` плюс `asyncio.wait_for`, либо таймаут сессии
  `requests` внутри SDK, либо оба сразу. Её выбирает разведка. Нужно учесть, что `wait_for` не
  убивает поток: висящий поток должен отпустить сокет сам, по таймауту HTTP-клиента. Ориентир для
  таймаута — порядка 15 с; точное значение выбирает разведка по документации ЮKassa.
  Обоснование: единственный процесс uvicorn в `docker-compose.prod.yml:103` без `--workers`.
- **D-04: таймаут обрабатывается так же, как отказ SDK.** Существующая ветка `except Exception`
  (`payment_service.py:735`) гасит резерв в `expired`. Такой резерв больше не держит потолок, но
  остаётся оплачиваемым, если ЮKassa всё же создала платёж и уведомление придёт позже. Отсюда
  исход намерения назван, следующая попытка не заперта (критерий 2), а запоздалое `succeeded`
  зачисляется. Разведке нужно подтвердить два факта: что вебхук действительно зачисляет
  `expired`-строку, и как ключ идемпотентности ведёт себя при повторе. Если подтвердить не удастся,
  остановиться и вынести вопрос владельцу, а не выбирать молча.
- **D-05: пользователь видит понятный отказ**, тот же класс сообщения, что у отказа SDK
  (`test_a_failed_subscription_payment_returns_the_person_with_a_reason`). Своя запись в журнале
  отличает таймаут от прочих отказов SDK.
- **D-06: доказательство PAY-03 — тест с зависающим поддельным SDK.** Пока создание платежа висит,
  `/health` и страница другого пользователя отвечают вовремя. Тест должен отражать боевую форму:
  один процесс, один цикл событий.

### Умолчания (OPS-01) — приняты по умолчанию при делегировании
- **D-07: сокет Docker снимается с `web`, работа с Docker переезжает за Celery.** Ориентир —
  задачи на `celery-worker-default`, где сокет остаётся (критерий 4 судит только `web`). Разведка
  может предложить другой путь: посредник сокета с урезанным API или отдельную службу. Но посредник,
  который разрешает `POST /containers/create` с произвольными монтированиями, по-прежнему даёт
  root-эквивалентный доступ и OPS-01 не закрывает. Это нужно учесть при сравнении. Сокет снимается
  с `web` в `docker-compose.prod.yml:108`, а машинное правило по этому файлу краснеет, если сокет
  или иной root-эквивалентный доступ вернётся в `web`.
- **D-08: всё, что `web` сегодня делает с Docker, продолжает работать (критерий 5):**
  - подключение и переподключение аккаунта WA/MAX поднимает воркер (`app/messengers/whatsapp.py`,
    `app/messengers/max.py`);
  - удаление аккаунта гасит воркер;
  - раздел админки «Воркеры» показывает состояние и перезапускает воркер
    (`WORKER_RESTART_MANAGERS`, `app/pages/admin.py:277`);
  - `app/services/ops_state.py` по-прежнему отвечает на вопрос «жив ли воркер»;
  - `just prod-backfill-phones` (`justfile:182`, сейчас `exec … web …`) опрашивает работающие
    воркеры и будит остановленные по `--wake`. Рецепт можно перенаправить на
    `celery-worker-default`; это допустимая правка.

  Если `celery-worker-default` лежит, эти действия должны получить названный отказ или ответ по
  таймауту, а не повисший запрос. Если разведка увидит, что админка при этом теряет что-то видимое
  глазу (например, состояние «Воркеров» перестаёт быть живым), это нужно назвать в плане явно.
- Выкат правки compose означает перезапуск боевых контейнеров. Это шаг владельца, и исполнитель на
  бою его не делает.

### Claude's Discretion
- Механика таймаута и его значение (D-03), если факты D-04 подтверждены.
- Транспорт для Docker-операций из `web` (D-07) в пределах условия «без root-эквивалента».
- Точный текст отказов и имена событий журнала (D-01, D-05) в пределах существующих отказов
  страницы оплаты.
- Разбиение на планы и волны. Три требования затрагивают разные файлы: PAY-03 и PAY-04 —
  `payment_service.py`/`billing.py`, OPS-01 — compose, менеджеры контейнеров, Celery. Их можно
  вести параллельно; общая горячая точка PAY-03/PAY-04 — `create_payment`.

### Deferred Ideas (OUT OF SCOPE)
None — обсуждение не выходило за рамки фазы.

### Reviewed Todos (not folded)
- `classify-420-prohibitions-outside-phase-10` — относится к Фазе 23 (разбор реестра запретов), к
  этой фазе не подмешивается.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| PAY-03 | создание платежа в ЮKassa ограничено таймаутом и не блокирует цикл событий; по истечении таймаута понятный отказ, намерение не остаётся в неопределённом состоянии | §Q-A (SDK не имеет HTTP-таймаута — замер), §Q-B (механика: свой исполнитель + `wait_for` + адаптер таймаута), §Q-C (ключ идемпотентности и вебхук — ВОПРОС ВЛАДЕЛЬЦУ №1), §Q-D (отмена задачи оставляет резерв `pending`), §Q-E (тест D-06 красный на сегодняшнем коде — замер) |
| PAY-04 | неправдоподобная цена обнаруживается и называется; деньги по ней не принимаются | §Q-F (место: первая строка ветки подписки в `create_payment`, до уборки), §Q-G (строгий разбор: `Decimal` принимает пробелы и чужие цифры — замер), §Q-H (отказ `PAYMENT_DISABLED`, свой тип исключения, событие `subscription_price_implausible`) |
| OPS-01 | процесс `web` не имеет root-эквивалентного доступа к Docker; управление контейнерами WA/MAX продолжает работать | §Q-I (опись обращений `web` к Docker — их два), §Q-J (сравнение транспортов, рекомендация), §Q-K (правило по compose, `yaml.safe_load`, замер зубов), §Q-L (подменяемость в тестах), §Q-M (`prod-backfill-phones`) |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

Прочитаны `/source/broadcaster/CLAUDE.md`, `/source/broadcaster/.claude/CLAUDE.md`, глобальные инструкции и MEMORY.md владельца. Директивы, которые планы обязаны соблюдать:

- **graphify до grep.** `graphify-out/graph.json` существует: сначала `graphify query "<вопрос>"` / `explain` / `path`, потом сырые файлы; после правки кода — `graphify update .`. Передавать субагентам. `[VERIFIED: CLAUDE.md §graphify]`
- **Команды — через `just`/`uv`.** Тесты: `uv run pytest <файл>::<тест> -q`; полная — `just test`. Новых зависимостей фаза НЕ вводит.
- **Тесты:** `sqlite+aiosqlite:///:memory:`, полная схема на каждый тест, фикстуры `client`, `db_session`, `auth_headers`, `authed_client` из `tests/conftest.py`. Заметьте: фикстура `client` подменяет `get_db` ОДНОЙ общей сессией на все запросы теста `[VERIFIED: tests/conftest.py:56-57]` — два одновременных запроса, оба ходящих в БД, делят сессию; в тесте D-06 одновременный запрос должен быть `/health` (БД не трогает).
- **MEMORY.md владельца (существенное):** вопросы владельцу — по-русски; гейт перед коммитом в цепочке только через `&&`; исполнители отключают `tests/test_planning/` — полный прогон гейтов делает оркестратор; сквозные гейты называть в КАЖДОМ диспатче (`test_htmx_post_pairs`, `test_schedule_invariants` 10-55#9 и т. д.); на `type: tdd` TDD-гейт меряет по-настоящему, на `type: execute` вакуум; RED-улика — текст конкретного падения, а не `test $? -ne 0`; гейт уникальности ID угроз (`T-NN` не повторяются между планами фазы); шаг 5.5 plan-phase обнуляет `VALIDATION.md` — на пере-планировании пропускать; перепись запретов краснеет на новых планах с `must_haves.prohibitions` до `--seed-registry`; полная суита ~46 мин, таймаут 5400 с; ROADMAP-отметка плана расходится с `progress.completed_plans` в STATE.md — правится рукой.
- **Правила владельца из CONTEXT/орк-заметок:** стартовая валидация цены ЗАПРЕЩЕНА (05-28, 05-34); вебхук НЕ выполняет проверку цены (D-29); выкат compose — перезапуск боевых контейнеров, шаг владельца, исполнитель его на бою не делает.

## Summary

Работа фазы делится на три независимых по файлам части, но две из них стоят на неожиданных фактах, которые CONTEXT не предполагал.

**PAY-03.** Установленный SDK `yookassa 3.10.0` **не умеет HTTP-таймаут вообще**: `ApiClient.execute` зовёт `session.request(…)` без `timeout=`, а `Configuration.timeout = 1800` — это не таймаут, а делитель шага ожидания между повторами (`backoff_factor=self.timeout / 1000`). Замер: сервер, принимающий TLS и молчащий, держит неизменённый SDK дольше 20 с без исключения (процесс убит по `timeout 20`); с вставленным таймаутом чтения 4 с исключение приходит через 26,9 с, потому что `Retry(total=3)` ретраит и чтение. Следовательно возражение раунда 2 («один `to_thread` проблему лишь перекладывает», STATE.md:666) **верно**, и решение должно состоять из трёх слоёв: поток (цикл событий свободен), `asyncio.wait_for` (человек получает отказ вовремя), таймаут HTTP-адаптера (поток освобождается сам). Замер на копии: тест D-06 с зависающим поддельным SDK **красный на сегодняшнем коде** (`/health` отвечает через 1,33 с при блокировке 1,5 с) и зелёный на правке (0,006 с); 73 существующих теста платежа остаются зелёными.

**Главное, что CONTEXT D-04 велел проверить и что подтвердилось только наполовину.** (а) Вебхук зачисляет `expired`-строку — **да, если у строки есть `yookassa_payment_id`** (`expired` не терминален, тест `test_a_claim_is_won_on_an_expired_intent`). Но (б) резерв, погашенный таймаутом, имеет `yookassa_payment_id = NULL` (id мы не получили), а вебхук ищет строку по `yookassa_payment_id`; запоздалое `payment.succeeded` по такому платежу получит `webhook_payment_not_found` и вернёт `False`. Ключ идемпотентности — `str(uuid.uuid4())` на каждый вызов `create_payment`: повторная попытка человека создаёт НОВЫЙ платёж у ЮKassa, а не возвращает прежний. Практический вывод: оплатить «осиротевший» платёж некому (confirmation_url в ответе, ответа мы не получили), поэтому деньги не двигаются, но формулировка D-04 «запоздалое `succeeded` зачисляется» для случая таймаута неверна, и это вынесено владельцу (Open Question 1).

**PAY-04.** Место проверки — первая строка подписочной ветки `create_payment`, ДО `_expire_stale_intents` (тот коммитит) и до резерва. Свой тип исключения (не подкласс `PaymentCreationError`: обработчик поймал бы его веткой «попробуйте ещё раз через минуту») и существующий код реестра `PAYMENT_DISABLED` («Оплата сейчас недоступна — обратитесь к администратору») — реестр, набор кодов страницы и три сквозных гейта остаются зелёными без правок (замер, 215 тестов). Замер на чистом `HEAD`: из десяти значений цены 8 отказов краснеют (SDK вызывается, строка создаётся), 2 контроля зеленеют.

**OPS-01.** `web` обращается к Docker из двух мест, и только: (1) `WhatsAppMessenger.bridge_url`/`MaxMessenger.bridge_url` → `ensure_*_container` в восьми конструкциях мессенджера в `app/pages/accounts.py`, **синхронно внутри цикла событий** (до ~30 с `time.sleep`-ожидания готовности); (2) `admin_restart_worker` → `run_in_threadpool(manager.start_container, …)`. Раздел «Воркеры» состояние Docker **не читает** (`ops_state` — Redis, слова `docker` в нём нет), поэтому живое состояние админка не теряет. Удаление аккаунта контейнер сегодня **не гасит** ни одним кодом `web` (вызовов `stop_container` из `app/` нет; воркер гаснет сам по `IDLE_SHUTDOWN_SEC`) — критерий 5 в этой части ничем не затронут. `docker-socket-proxy` (Tecnativa) фильтрует только по префиксу пути и методу; чтобы `containers.run` (create + start) работал, нужен `POST=1`+`CONTAINERS=1`, что даёт и создание контейнера с любыми монтированиями — OPS-01 не закрывает. Рекомендация: задачи Celery на `celery-worker-default`, очередь `default`, **тонкие** (только `start_container`, секунды), ожидание готовности — асинхронно в `web` по HTTP `/health`; мессенджеры в `web` получают `bridge_url=` явно. Правило по compose — `yaml.safe_load` с контролями (замер: ловит 9 написаний, включая наследование через якорь `x-app-base`, которое построчный разбор пропустил бы).

**Primary recommendation:** PAY-04 первым планом (маленький, 1 файл сервиса + ветка обработчика), PAY-03 вторым на тех же файлах (поток + `wait_for` + адаптер таймаута + обработка отмены), OPS-01 отдельной цепочкой: красное правило по compose → тонкие задачи и швы → перевод обработчиков `web` → снятие сокета и правка рецепта. Два вопроса владельцу: судьба «осиротевшего» платежа таймаута (Q1) и формулировка отказа админки при лежащем `celery-worker-default` (Q2, дискреция — владелец вправе не отвечать). **Закрыто 2026-11-25 (`/gsd-plan-phase 22`):** Q1 — владелец выбрал (A) «принять как есть»; Q2 и Q3 решены в пределах дискреции по рекомендации (см. §Open Questions (RESOLVED)).

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Таймаут и изоляция вызова SDK ЮKassa | API / Backend (`payment_service`) | — | вызов — внутри денежного пути сервиса; страница лишь рисует отказ |
| Проверка правдоподобия цены | API / Backend (`create_payment`) | Frontend Server (страница рисует `PAYMENT_DISABLED`) | решение «брать ли деньги» принадлежит сервису; не стартовая валидация и не вебхук |
| Исход намерения после таймаута | Database / Storage (`payments`, статус `expired`) | API / Backend | исход — состояние строки; потолок — свойство схемы (`uq_payments_open_subscription_intent`) |
| Управление контейнерами воркеров (create/start/stop/list) | Worker (Celery `celery-worker-default`, владелец сокета) | — | единственный процесс с сокетом по D-07; `web` не имеет права на это по OPS-01 |
| Запрос на подъём воркера из страницы | Frontend Server (`web`) | Worker (исполнитель задачи) | `web` ставит задачу и ждёт готовности по HTTP, Docker не трогает |
| Состояние воркеров («Воркеры» в админке) | Database / Storage (Redis: heartbeat, `wa:endpoint:*`) | Frontend Server | читается из Redis, Docker на пути отрисовки запрещён (D-07/D-11 Фазы 6) |
| Правило «в `web` нет доступа к Docker» | CI / тесты (`tests/test_infra/`) | — | свойство файла композиции, проверяется разбором YAML |
| Разовые опросы воркеров (`backfill_account_phones`) | Worker-контейнер (`exec celery-worker-default`) | — | скрипту нужен сокет (опрос и `--wake`); процесс с сокетом остаётся один |

## Standard Stack

Новых пакетов фаза не вводит. Всё нужное уже в `uv.lock`.

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `yookassa` | 3.10.0 `[VERIFIED: uv.lock:2461]` | SDK создания платежа; синхронный, на `requests` | уже в проекте; HTTP-таймаута не имеет (замер ниже) |
| `requests` / `urllib3` | 2.32.5 / 2.6.3 `[VERIFIED: uv.lock:1935-1936, 2114-2115]` | транспорт SDK; `HTTPAdapter.send(..., timeout=...)` — штатное место таймаута | рецепт «адаптер с таймаутом по умолчанию» — общепринятый способ, когда библиотека над `requests` не даёт таймаута |
| `celery` | 5.6.2 `[VERIFIED: uv.lock:411-412]` | транспорт управления контейнерами `web` → `celery-worker-default` | уже брокер/бэкенд проекта (`app/worker/celery_app.py`), `web` уже зовёт `celery.send_task` |
| `docker` (SDK) | 7.1.0 `[VERIFIED: uv.lock:784-785]` | остаётся ТОЛЬКО в менеджерах контейнеров на стороне воркера | не меняется |
| `PyYAML` | 6.0.3 `[VERIFIED: uv.lock:1863]` | разбор compose в правиле OPS-01 | уже используется тестом `tests/test_pages/test_https_asset_scheme.py:22`; в манифесте — только транзитивно (через `uvicorn[standard]`) |
| stdlib `concurrent.futures`, `asyncio`, `decimal`, `re` | 3.12 | исполнитель, таймаут, разбор цены | без зависимостей |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| собственный `ThreadPoolExecutor` | `asyncio.to_thread` (исполнитель по умолчанию) | `app/services/image_upload.py:444` уже использует исполнитель по умолчанию: подвисшие потоки ЮKassa вытесняли бы подготовку изображений. Отдельный пул изолирует отказ. |
| адаптер таймаута, вставленный в `ApiClient.get_session` | `Configuration.timeout` | `Configuration.timeout` — не HTTP-таймаут (замер/код ниже), не поможет |
| тонкие задачи Celery + ожидание в `web` | задача целиком «ensure + wait ready» с `result.get()` в `web` | вторая держит слот `--concurrency=2` до ~30 с и блокирует цикл `web`, если `get()` звать синхронно |
| Celery | `docker-socket-proxy` | прокси фильтрует по префиксу и методу, не по телу `create` — произвольные `Binds` проходят (OPS-01 не закрыт) `[CITED: github.com/Tecnativa/docker-socket-proxy]` |
| Celery | отдельная служба-посредник с узким HTTP API | закрывает OPS-01 так же, но новая служба, образ, секрет, сеть; Celery уже есть и по построению принимает только зарегистрированные задачи с целочисленными аргументами |

**Installation:** `# новых пакетов нет`

**Version verification:** версии взяты из `uv.lock` и установленного `.venv` (`yookassa-3.10.0.dist-info`, Python 3.12.13).

## Package Legitimacy Audit

Фаза не устанавливает новых внешних пакетов. Запускался `gsd_run query package-legitimacy check --ecosystem pypi pyyaml yookassa docker` на уже заблокированных зависимостях: все три вернули `SUS` по причинам `unknown-downloads` (у сида нет статистики загрузок) и `too-new` (дата последнего релиза), а не по признакам слопсквоттинга; пакеты в проекте давно и заблокированы lock-файлом. Решения не меняются, `checkpoint:human-verify` для установки не нужен, потому что установки нет.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| yookassa | PyPI | в проекте с v2.0 | — (нет данных) | git.yoomoney.ru/projects/SDK/repos/yookassa-sdk-python | SUS (seam: unknown-downloads) | Уже установлен и заблокирован; новой установки нет |
| pyyaml | PyPI | многолетний | — | pyyaml.org | SUS (seam: too-new, unknown-downloads) | Уже заблокирован (6.0.3, транзитивно); в манифест НЕ добавляется |
| docker | PyPI | в проекте | — | — | SUS (seam: unknown-downloads) | Уже установлен; остаётся только в менеджерах |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** формально три (см. выше), все предустановленные; новых установок нет, чекпоинт не нужен.

## Architecture Patterns

### System Architecture Diagram

```
PAY-03 / PAY-04  (процесс web, один uvicorn, один цикл событий)

POST /billing/subscribe
  └─ subscribe_to_plan (app/pages/billing.py)
       ├─ cookie → user ; is_same_origin ; yookassa_enabled        (как сегодня)
       └─ create_payment(price=settings.subscription_price)
            ├─ [НОВОЕ, PAY-04] цена правдоподобна? ──нет──► ImplausiblePriceError
            │        (строгий разбор → Decimal → конечна → ≥ 100.00)        │ лог subscription_price_implausible (error)
            │                                                               └─► respond(redirect=/billing, notice=PAYMENT_DISABLED)
            ├─ _expire_stale_intents (коммит)  →  _reserve_subscription_intent (коммит; индекс-потолок)
            ├─ [НОВОЕ, PAY-03] loop.run_in_executor(_YOOKASSA_EXECUTOR, YooPayment.create, body, key)
            │        └─ asyncio.wait_for(…, YOOKASSA_CALL_TIMEOUT_SECONDS=15)
            │             ├─ успех ──► reserved.yookassa_payment_id=id ; commit  (как сегодня; CR-01 не тронут)
            │             ├─ TimeoutError ──► резерв → expired ; лог payment_create_timeout (error, c ключом)
            │             │                   └► PaymentCreationTimeout(PaymentCreationError) ─► PAYMENT_FAILED
            │             ├─ CancelledError ──► резерв → expired (защищённый commit) ; re-raise      ← НОВЫЙ риск
            │             └─ Exception ──► (как сегодня) резерв → expired ; payment_create_failed ; PaymentCreationError
            └─ ответ человеку; параллельный /health отвечает сразу (поток, а не цикл, ждёт сеть)

  поток yookassa-N:  ApiClient.get_session() ─► сессия с адаптером (connect 5 с, read 10 с) ─► api.yookassa.ru
                     (поток освобождается сам: ≤ (1+max_attempts)×10 с + 10,8 с ≈ 51 с)

OPS-01  (web БЕЗ сокета; celery-worker-default — владелец сокета)

страница WA/MAX-подключения (web)                  админка «Воркеры»                     scripts/backfill (just prod-backfill-phones)
  await ensure_worker(channel, id)                  restart → send_task(...).get(timeout)    docker compose exec -T celery-worker-default …
   ├─ GET http://wa-worker-N:3000/health  (async)    └─ named refusal при TimeoutError       (там сокет и менеджеры; в `web` не исполняется)
   │    200 → bridge_url=endpoint → WhatsAppMessenger(session_id, bridge_url=endpoint)
   └─ нет ответа → celery.send_task("app.worker.tasks.start_wa_worker", [id])  ──Redis──►  celery-worker-default (сокет)
        └─ опрос /health раз в 1 с до 30 с (asyncio.sleep) ; провал → WorkerUnavailable (названный отказ)       └─ wa_container_manager.start_container(id)
```

### Recommended Project Structure
```
app/services/payment_service.py      # +ImplausiblePriceError, +PaymentCreationTimeout, плотность цены, исполнитель, таймаут, адаптер
app/pages/billing.py                 # +ветка except ImplausiblePriceError → PAYMENT_DISABLED (до PendingIntentCapError)
app/services/worker_control.py       # НОВЫЙ, без `docker`: async ensure_worker(), request_restart(); швы для тестов
app/worker/tasks.py                  # +start_wa_worker / start_max_worker (тонкие; импорт менеджера внутри функции, как сегодня)
app/pages/accounts.py                # 8 конструкций мессенджера → bridge_url=, получаемый через ensure_worker
app/pages/admin.py                   # WORKER_RESTART_MANAGERS → вызов шва worker_control (имя «container» только в admin_restart_worker)
docker-compose.prod.yml / docker-compose.yml   # сокет снят с web; (dev-файл вместе с prod — Claude's Discretion)
justfile                             # prod-backfill-phones: exec -T celery-worker-default
tests/test_infra/test_web_has_no_docker_access.py   # НОВЫЙ: правило по compose + контроли + импорт-замер
```

### Pattern 1: Вызов SDK в своём исполнителе под `wait_for`
**What:** синхронный `YooPayment.create` уходит в выделенный пул; цикл событий ждёт будущее с таймаутом.
**When to use:** единственное место `YooPayment.create` в `create_payment`.
**Example:**
```python
# Source: замер на копии A (прогнан зелёным вместе с 73 существующими тестами)
YOOKASSA_CALL_TIMEOUT_SECONDS = 15.0
_YOOKASSA_EXECUTOR = ThreadPoolExecutor(max_workers=8, thread_name_prefix="yookassa")

loop = asyncio.get_running_loop()
try:
    payment = await asyncio.wait_for(
        loop.run_in_executor(_YOOKASSA_EXECUTOR, YooPayment.create, body, idempotency_key),
        timeout=YOOKASSA_CALL_TIMEOUT_SECONDS,
    )
except asyncio.TimeoutError as timeout:   # ПЕРЕД `except Exception`: свой журнал, свой тип
    ...
```
`wait_for` по таймауту отменяет обёрнутое будущее; если задание ещё в очереди пула и не стартовало, `concurrent.futures.Future.cancel()` его снимает — запоздалого платежа от задания из очереди не возникает `[CITED: docs.python.org/3/library/concurrent.futures.html#concurrent.futures.Future.cancel]`; запущенный поток не прерывается, его освобождает таймаут HTTP.

### Pattern 2: Таймаут по умолчанию на уровне адаптера `requests`
**What:** `HTTPAdapter.send` с подстановкой `timeout`, когда вызывающий его не задал; ставится один раз поверх `ApiClient.get_session`.
**Example:**
```python
# Source: замер на локальном TLS-сервере, который принимает и молчит (копия тестового стенда, scratchpad/probe)
class _TimeoutAdapter(HTTPAdapter):
    def send(self, request, **kwargs):
        if kwargs.get("timeout") is None:
            kwargs["timeout"] = YOOKASSA_HTTP_TIMEOUT          # (5, 10): connect, read
        return super().send(request, **kwargs)
# обёртка ApiClient.get_session: взять `retries` у штатного адаптера, смонтировать свой на "https://"
```

### Pattern 3: Тонкая задача Celery + ожидание готовности в `web`
**What:** `web` ставит задачу `start_*_worker(account_id)` (только `start_container`, секунды) и опрашивает `GET {endpoint}/health` через `httpx.AsyncClient` с `asyncio.sleep(1)`; цикл событий не блокируется; лежащий `celery-worker-default` даёт названный отказ по таймауту, а не повисший запрос.
**Когда нет:** результат нужен синхронно (кнопка «Перезапустить» в админке) — там `send_task(...).get(timeout=N)` внутри `run_in_threadpool`; `TimeoutError` Celery → названный отказ.

### Pattern 4: Правило по compose через разбор YAML
См. §Q-K и «Code Examples».

### Anti-Patterns to Avoid
- **Универсальная задача «запусти контейнер с такими параметрами»** (имя образа, монтирования, команда — аргументами). Сужение по построению — главное свойство транспорта: задача принимает только `account_id: int` (и канал по имени задачи), образ/сеть/тома — константы менеджера.
- **`asyncio.to_thread` для SDK** — общий пул (см. Alternatives).
- **Ветвление по типу исключения SDK/`requests` для распознавания таймаута.** Замер: любая сетевая ошибка из SDK приходит как `AttributeError: 'NoneType' object has no attribute 'status_code'` (`ApiClient.request` ловит `Exception` и зовёт `__handle_error(e.response)` с `None`). Таймаут различает только свой `asyncio.TimeoutError`.
- **Подкласс `PaymentCreationError` для неправдоподобной цены** — обработчик поймал бы его веткой «попробуйте ещё раз через минуту».
- **Проверка цены в вебхуке или при старте** — запрещены (D-29; 05-28/05-34).
- **Построчный разбор compose для правила OPS-01** — не видит наследования через `x-app-base` (замер ниже).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| HTTP-таймаут SDK | форк/копия `yookassa.client` | адаптер `requests.adapters.HTTPAdapter` поверх `get_session` | SDK обновляется; копия расходится молча |
| Ограничение времени ожидания | свои таймеры/`threading.Timer` | `asyncio.wait_for` | штатная отмена и вес |
| Разбор compose | регулярки по тексту | `yaml.safe_load` (разворачивает `<<: *anchor`) | замер: якорь `x-app-base` — реальный обход |
| Фильтр Docker API | собственный прокси по пути | `docker-socket-proxy` не годится; Celery с узкими задачами | фильтр по пути не видит тело `create` |
| Идентификатор попытки платежа для идемпотентности | своя схема | `uuid4` как сегодня (рекомендация ЮKassa V4 UUID) `[CITED: yookassa.ru/developers/using-api/basics]` | менять не нужно |

**Key insight:** в этой фазе нет ни одного места, где нужен новый примитив; нужны три существующих (поток, `wait_for`, Celery), поставленные в правильный порядок, и два машинных правила, которые не дадут вернуть прежнее молча.

## Runtime State Inventory

Фаза не переименование и не миграция: раздел опущен. Единственное состояние рантайма, о котором стоит сказать явно: **Redis-ключи `wa:endpoint:{id}` / `max:endpoint:{id}`** — их регистрирует сам воркер при старте (`wa_worker/index.js:962-965`: `await redis.set(ENDPOINT_KEY, endpoint)`), поэтому `web` может читать их без Docker; ключи не меняются.

## Findings

### PAY-03

**Q-A. Как собран HTTP-клиент SDK; можно ли задать таймаут.** `[VERIFIED: .venv/lib/python3.12/site-packages/yookassa/client.py]` `execute` вызывает
`raw_response = session.request(method, self.endpoint + path, params=query_params, headers=request_headers, json=body, verify=self.configuration.verify)` — аргумента `timeout` нет. Сессия: `retries = Retry(total=self.max_attempts, backoff_factor=self.timeout / 1000, allowed_methods=['POST'], status_forcelist=[202])`, смонтирована на `'https://'`. `[VERIFIED: configuration.py]` `timeout = 1800` с докстрингом «Время через которое будут осуществляться повторные запросы», `max_attempts = 3`. То есть «timeout» — шаг ожидания между повторами (1,8 с), а HTTP-таймаута у `requests` нет вовсе (по умолчанию бесконечный).
`[VERIFIED: замер]` локальный TLS-сервер, который принимает соединение, читает запрос и молчит: неизменённый SDK — `timeout 20 python cli.py unpatched` → код выхода 124 (убит на 20 с, исключения нет); с адаптером `(3, 4)` — `patched EXC AttributeError 26.9 'NoneType' object has no attribute 'status_code'`. 26,9 с = 4 попытки × 4 с + шаги ожидания 0 + 3,6 + 7,2 с. Верхняя граница жизни потока: `(1 + max_attempts) × read_timeout + 10,8 с`; при `read = 10` ≈ 51 с.

**Q-B. Что оставляет `wait_for(to_thread)`.** Поток продолжает работу до исключения HTTP. Выбор, прошедший замер: выделенный `ThreadPoolExecutor(max_workers=8)`, `wait_for` 15 с (CONTEXT ориентир; серверное окно ЮKassa — 30 с: «Если ЮKassa не может вернуть точный ответ за 30 секунд, она вернёт HTTP 500» `[CITED: yookassa.ru/developers/using-api/basics]`, 15 с укладываются внутрь), адаптер `connect 5 с / read 10 с`, `max_attempts` не менять (повтор безопасен: тот же `Idempotence-Key` в заголовке уходит со всеми попытками). Менять `max_attempts` на 1 — дискреция: жизнь потока сократится до ≈24 с, ценой потери повторов 202/сетевых; рекомендации менять нет. Очередь пула: восемь зависших потоков → девятый вызов ждёт в очереди и по `wait_for` отменяется (из очереди снимается), человек получает отказ по таймауту.

**Q-C. Ключ идемпотентности, потолок, вебхук (D-04).**
- Ключ: `[VERIFIED: app/services/payment_service.py:688]` `idempotency_key = str(uuid.uuid4())` — новый на каждый вызов `create_payment`; он нигде не сохраняется (в `payments` колонки под него нет). Ключ работает ТОЛЬКО внутри одного вызова (SDK шлёт тот же заголовок на внутренних повторах).
- Поведение ЮKassa: ключ действует 24 часа; тот же ключ + те же данные — «ответ на исходный запрос», платёж не создаётся дважды; другой ключ — «новая операция» `[CITED: yookassa.ru/developers/using-api/basics]`. HTTP 500 «не говорит об успешности или неуспешности»; результат выясняют повтором с тем же ключом либо GET `[CITED: yookassa.ru/developers/using-api/response-handling/http-codes]`. Что будет при том же ключе и ДРУГОМ теле — страница не говорит (`[ASSUMED]`, не нужно, т. к. тело не меняется).
- Следствие для таймаута: повторная попытка человека (новый `create_payment` → новый `uuid4`) создаёт второй независимый платёж; первый («осиротевший») остаётся у ЮKassa `pending`. Оплатить его некому: `confirmation_url` приходит только в ответе, которого мы не получили.
- Вебхук: `[VERIFIED: payment_service.py:78]` `TERMINAL_STATUSES = frozenset({STATUS_SUCCEEDED, STATUS_CANCELED})` — `expired` (`[VERIFIED: payment_service.py:50]` `STATUS_EXPIRED = "expired"`) терминальным не является, `_claim_payment` берёт `Payment.status.not_in(TERMINAL_STATUSES)`, поэтому строка `expired` ВЫИГРЫВАЕТ заявку; закреплено `tests/test_services/test_payment_intent_cap.py::test_a_claim_is_won_on_an_expired_intent` (ждёт `processed is True` и `granted == 1`). **Но** выборка вебхука — `[VERIFIED: payment_service.py:905-913]` `.where(Payment.yookassa_payment_id == yookassa_id)`, ненайденная строка → `logger.warning("webhook_payment_not_found", yookassa_id=yookassa_id)` и `return False`. У резерва, погашенного таймаутом, `yookassa_payment_id is None` (закреплено для отказа SDK `test_a_failed_subscription_payment_leaves_its_reserve_expired`: «идентификатор платежа пуст»). Вывод: `expired`-строка с id зачисляется; `expired`-строка таймаута без id — нет, и это не потеря денег, пока `confirmation_url` не дошёл до человека. Автор модели писал то же в `app/models/payment.py:77-82` («удалённый платёж без локальной строки НЕТ [восстановим]»).
- Потолок: `[VERIFIED: app/models/payment.py:52-57]` индекс `uq_payments_open_subscription_intent` с предикатом `kind = 'subscription' AND status = 'pending'` (и для sqlite, и для postgresql). `expired` под предикат не попадает → после таймаута следующая попытка не заперта; закреплено `test_a_reserve_killed_by_the_sdk_does_not_block_the_next_attempt` (на сегодня зелёный, не RED) `[VERIFIED: tests/test_services/test_payment_intent_cap.py:665-685]`.
- **ВОПРОС ВЛАДЕЛЬЦУ №1** (§Open Questions): D-04 велел остановиться, если «запоздалое `succeeded` зачисляется» подтвердить не удастся. Для случая таймаута не подтверждается; практический риск отсутствует, но владелец должен принять это явно. **RESOLVED 2026-11-25: владелец принял вариант (A)** — см. §Open Questions (RESOLVED).

**Q-D. Отмена задачи — новый риск, которого сегодня нет.** Сегодня вызов SDK синхронный: отменить задачу посреди него нельзя. С `await` в этом окне `CancelledError` (отключение клиента, остановка сервера) пролетает мимо `except Exception` (это `BaseException`), и резерв остаётся `pending`. `[VERIFIED: замер]` сервисный тест на копии A: `create_payment` в задаче, `task.cancel()` на 0,3 с при блокирующем SDK → `CANCEL-RESULT [('pending', None)]` — человек заперт потолком на 24 ч (до уборки). Нужна ветка `except asyncio.CancelledError`: погасить резерв (`reserved.status = STATUS_EXPIRED`; `await asyncio.shield(db.commit())`) и поднять заново. Достижимость через настоящего клиента (Starlette `BaseHTTPMiddleware` в `app/middleware.py:5,13` и отмена обработчика при обрыве) — `[ASSUMED]`; тест сервисного уровня доказывает свойство без этого допущения.

**Q-E. Тест D-06: красный ли он на сегодняшнем коде.** `[VERIFIED: замер]` копия A с СУЩЕСТВУЮЩИМ кодом: `authed_client` + ASGI-транспорт в одном цикле, фейковый SDK `time.sleep(1.5)`, параллельный `/health` через `asyncio.sleep(0.2)`. Ловушка замера: если время `/health` снимать ПОСЛЕ `sleep(0.2)`, тест зелёный вакуумом — пробуждение самой корутины ждёт, пока цикл освободится. Правильно: отсчёт от общего `t0` до прихода ответа, вычесть 0,2 с. Результат до правки: `health: 1.33 с` → красный (порог 0,5 с). После правки: `health: 0.006 с`, `pay: 0.63 с → 302 /billing?notice=payment_failed`, строка `('expired', None)`. Зависающий фейк — через `threading.Event.wait(5)` с `release.set()` в `finally`, иначе потоки доживают до конца теста.
«Страница другого пользователя» в D-06 в этой конфигурации не годится (общая сессия БД на все запросы теста, см. Project Constraints): достаточно `/health` плюс второй вызов без БД. `[ASSUMED]`: если нужен именно второй пользователь, понадобится фикстура с отдельной сессией на запрос — это отдельная работа, критерий 1 роадмапа называет `/health` первым.

**Что из существующих тестов затрагивает правка PAY-03 (замер на копии A):** `tests/test_services/test_payment_service.py`, `tests/test_services/test_payment_intent_cap.py`, `tests/test_pages/test_billing_payment_errors.py` — **73 passed**. Подмены `patch("app.services.payment_service.YooPayment.create", …)` работают из потока (патч атрибута класса глобален); `call_args` позиционные `(body, key)` совпадают.

**Q-N. Смежные находки, оговорённые в заметке 7 (граница, а не расширение).**
- `STATE.md:660` (Phase 08 CR-01: дозапись `yookassa_payment_id` и `commit` после успешного `create` вне `try/except`; UAT 08, пункт 8) и `:690`/`:714` (WR-04 р.6 / WR-03 р.7) — **НЕ меняются предложенной механикой**. Таймаут срабатывает ДО дозаписи; в ветке таймаута после вызова нет ни одной записи в БД, кроме погашения резерва. Новый тип отказа не добавляет окна, в котором «платёж у ЮKassa создан, а записи у нас нет, и человек его оплатит»: человек оплачивает только платёж, чей `confirmation_url` получил, а после таймаута он его не получает.
- Одна оговорка границы: если вызов завершился УСПЕШНО в тот же момент, когда сработал `wait_for`, в Python 3.12 `asyncio.timeout` возвращает результат (внутреннее будущее завершено до доставки отмены), и дальше идёт прежняя дозапись — то есть CR-01 остаётся ровно тем, чем был.
- Если закрытие PAY-03 ПОТРЕБОВАЛО бы тронуть CR-01 — вопрос вынесен бы владельцу; не потребовалось.

### PAY-04

**Q-F. Место проверки.** `[VERIFIED: payment_service.py:633-642]` подписочная ветка:
```
reserved: Payment | None = None
if kind == KIND_SUBSCRIPTION:
    await _expire_stale_intents(db, user_id, datetime.now(timezone.utc))
    reserved = await _reserve_subscription_intent(
```
`_expire_stale_intents` коммитит (`await db.commit()` в строке 319), поэтому проверка стоит ПЕРЕД ней — отказ не должен ни гасить чужие просроченные намерения, ни занимать резерв. Цену читает обработчик `[VERIFIED: app/pages/billing.py:345]` `price=settings.subscription_price` — строка из `[VERIFIED: app/config.py:117]` `subscription_price: str = "3000.00"`; арифметики нет. Проверка — в сервисе (а не в обработчике): любой будущий вызывающий получает её сам, а правило «SDK не вызван, резерва нет» тестируется на сервисе и на странице.

**Q-G. Разбор строки.** `[VERIFIED: замер]` `Decimal` принимает ` 100 ` (пробелы), `１００` (полноширинные цифры), `١٠٠` (арабо-индийские), `100_0`, `1e3`, `+100`, `Infinity`, `-0`. Строка уходит в `amount.value` ЮKassa как есть, поэтому голый `Decimal(...) >= 100` пропустил бы значения, которые API отвергает или читает иначе. Рекомендация: сначала строгий ASCII-формат `re.fullmatch(r"[0-9]+(\.[0-9]{1,2})?", price)` (иначе — «нечитаемая» → отказ), затем `Decimal`, затем `is_finite()` и сравнение с порогом. Принимаемые ЮKassa форматы суммы — `[ASSUMED]` (в документации не проверялись); регулярка выбрана по формату `"3000.00"` из `app/config.py:117` и допускает короткие `"100"`/`"100.5"`, поэтому отказа по формату у здоровых значений нет. Порог: `MIN_PLAUSIBLE_PRICE = Decimal("100.00")` (D-02), строгое «ниже порога» отказывает: `"99.99"` — отказ, `"100.00"` — проходит (замер).

**Q-H. Отказ, журнал, тесты границ.** `[VERIFIED: замер]` на копии A (`ImplausiblePriceError` не подкласс `PaymentCreationError`; ветка `except ImplausiblePriceError → respond(request, redirect="/billing", notice=notices.PAYMENT_DISABLED)` ПЕРЕД `except PendingIntentCapError`): значения `0.05, 1.00, 30.00, -5, NaN, abc, 0, 99.99` → `302 /billing?notice=payment_disabled`, `sdk_calls 0`, `rows 0`; `100.00` и `3000.00` → `302 https://yookassa.ru/x`, `sdk_calls 1`, `rows 1`. На чистом `HEAD` (копия B): 8 из 10 красные (`sdk_calls 1 rows 1` у каждого), 2 контроля зелёные.
Код реестра: `[VERIFIED: app/pages/notices.py:98-100]` `PAYMENT_FAILED = "payment_failed"`, `PAYMENT_DISABLED = "payment_disabled"`, `PAYMENT_PENDING = "payment_pending"`; текст `PAYMENT_DISABLED` — «Оплата сейчас недоступна — обратитесь к администратору» (`notices.py:206-208`): верное действие для опечатки в `.env` — позвать администратора, а «попробуйте ещё раз через минуту» (`PAYMENT_FAILED`) было бы советом повторить то, что отказ вызвало. Повторное использование существующего кода НЕ трогает реестр: `tests/test_pages/test_billing_payment_errors.py::test_the_reason_codes_of_the_handlers_are_exactly_the_known_set` ждёт именно множество `{"PAYMENT_FAILED", "PAYMENT_DISABLED", "PAYMENT_PENDING"}` (строки 502-516) — оно не меняется. Новый код реестра нужен только если владельцу нужен отдельный текст; тогда правка идёт в реестр, в это множество и в `tests/test_pages/test_notices_surface.py` (решает планировщик; рекомендация — не заводить).
События журнала (соглашение — `logger.error("payment_create_failed", …)`, `payment_service.py:756-766`, `error`, без `warning`): `subscription_price_implausible` (`user_id`, `price`, `floor`), `payment_create_timeout` (`user_id`, `kind`, `amount`, `timeout_seconds`, `idempotency_key`). Сегодня границы цены на пути создания платежа не закрепляет НИ ОДИН тест `[VERIFIED: grep tests/ по subscription_price и "0.05"/"1.00"]`: `test_billing_section.py:823` проверяет только, что страница раздела переживает цену `"NaN"`; `test_billing_subscription.py:156` шлёт `"price": "1.00"` как подделанное поле формы (форма поля не читает). Значит и правила-закрепления, на которое ссылается todo, нет (подтверждает CONTEXT).

### OPS-01

**Q-I. Опись обращений `web` к Docker.** `[VERIFIED: grep по app/, scripts/]` `import docker` — только в `app/services/wa_container_manager.py:5` и `max_container_manager.py:5`; в `web` они ввозятся целиком (`app/pages/admin.py:121`) и через ленивые импорты мессенджеров. Замер: `from app.main import create_app` в изолированном интерпретаторе даёт `'docker' in sys.modules → True`, оба менеджера уже загружены.

| # | Место (`web`) | Вызов | Синхронность | Нужно ли значение | Задержка |
|---|---------------|-------|--------------|-------------------|----------|
| 1 | `app/messengers/whatsapp.py:25-42` `ensure_wa_container`, вызывается свойством `bridge_url` (`:78`), любым `_url()` и `destroy_session` | `get_container_endpoint` → `wait_for_container_ready` (httpx `GET /health` + `time.sleep(1)`, до 30 с) → `start_container` | **внутри цикла событий** (свойство синхронное) | да: URL воркера | до ~30 с на подъёме |
| 2 | `app/messengers/max.py:25-34` `ensure_max_container` | Redis `max:endpoint:{id}`, иначе `start_container` + `wait_for_container_ready` | то же | да | то же |
| 3 | `app/pages/admin.py:961` `await run_in_threadpool(manager.start_container, account.id)` | `start_container` | в пуле потоков | достаточно «получилось/нет» (исключение → `WORKER_RESTART_FAILED`) | секунды |

Достижимость пунктов 1–2 из страниц: `[VERIFIED: grep]` конструкции `WhatsAppMessenger(session_id=…)` / `MaxMessenger(session_id=…)` в `app/pages/accounts.py` строки 708, 762, 981, 1028, 1156/1158, 1348, 1353 (восемь) — подключение WA/MAX (`start_session`, `get_qr`), опрос статуса подключения (`check_connection`, `get_own_phone`), повторная синхронизация (`retry_sync`), синхронизация групп (`get_groups`). Те же классы использует Celery (`app/services/messenger_factory.py:18,20`, `app/worker/tasks.py:507,514`) — на стороне воркера ленивое `ensure_*` с прямым Docker остаётся законным. Конструктор уже принимает `bridge_url` (`_bridge_url`), и свойство возвращает его без обращения к Docker — готовый шов: `web` передаёт `bridge_url=` явно.
Чего `web` с Docker НЕ делает: `app/services/ops_state.py` не содержит слова `docker` и читает Redis (`[VERIFIED: grep -i docker app/services/ops_state.py]` — пусто); «Воркеры» в админке показывают состояние из Redis, живое состояние админка не теряет — теряет разве что мгновенность кнопки «Перезапустить» (лишний прыжок через Redis/Celery, секунды) и получает новый режим отказа (см. Q2). `stop_container` из `app/` не вызывается нигде, кроме `max_container_manager.py:184` (замена умершего воркера, на стороне воркера) и `scripts/backfill_account_phones.py:316` `[VERIFIED: grep]`: **удаление аккаунта контейнер не гасит ни одним кодом `web`** (`app/application/accounts/use_cases.py:93` `delete_account` не трогает контейнеры; воркер гаснет сам по `IDLE_SHUTDOWN_SEC = parseInt(process.env.IDLE_SHUTDOWN_SEC || '300', 10)` — `wa_worker/index.js:29`). Строка критерия 5 «удаление аккаунта гасит его» описывает поведение воркера, а не `web`; перенос Docker из `web` его не меняет. `destroy_session` не имеет вызывающих в `app/` `[VERIFIED: grep]`.

**Q-J. Сравнение транспортов.**
- **Celery-задача на `celery-worker-default`** (D-07). Сокет там уже есть (`docker-compose.prod.yml:137`), очередь `default` = `task_default_queue` (`celery_app.py`), брокер и бэкенд — Redis, `web` уже ставит задачи (`celery.send_task("app.worker.tasks.sync_wa_groups", args=[account_id])` в `accounts.py`). Узкая по построению: json-сериализатор (`accept_content=["json"]`), задачи — по зарегистрированному имени, аргумент `account_id: int`; образ, сеть, тома, лимиты — константы менеджера, а не аргументы. Скомпрометированный `web` не получает «создай контейнер с монтированием `/`»: такой задачи нет (и её нельзя добавлять — Anti-Pattern). Цена: у `celery-worker-default` `--concurrency=2` (`docker-compose.prod.yml:135`), на нём же `check_schedules`, `process_*_results` (5 с), `manage_*_containers` (15 с) и долгие `sync_*_groups` — длинные задачи съедают слоты; поэтому задача ОБЯЗАНА быть тонкой (только `start_container`), а ожидание готовности — на стороне `web` асинхронно. Дубли: опрос статуса подключения идёт каждые секунды — `start_container` идемпотентен (`get` → `running` → возврат), но постановку лучше дедуплицировать `SET NX EX` в Redis (дискреция исполнителя).
- **`docker-socket-proxy`** — не закрывает OPS-01: README фильтрует «по префиксу URL» (`CONTAINERS`, `POST`…) и «не описывает проверку тела запроса»; `POST=0` оставляет только чтение, а подъём воркера — это `containers.run` = `POST /containers/create` + `POST …/start`, поэтому нужен `POST=1`+`CONTAINERS=1`, что открывает создание с любыми `HostConfig.Binds` `[CITED: github.com/Tecnativa/docker-socket-proxy]`. Ограничить параметры `create` прокси не умеет (`[CITED]`: «README does not address … bind mounts»). Отвергнуто.
- **Отдельная служба-посредник (HTTP с секретом).** Закрывает OPS-01 при узком API, но это новая служба, образ, секрет и сетевая граница; Celery даёт то же сужение без новой инфраструктуры. Не рекомендуется; остаётся запасным вариантом, если владелец не хочет зависимости `web` от занятых слотов `celery-worker-default`.
- **Рекомендация: Celery, очередь `default`, тонкие задачи, `bridge_url=` в `web`.** Отдельную очередь `containers` заводить не нужно: она потребовала бы править `--queues=` у воркера (`docker-compose.prod.yml:135`), а забытая правка = задачи никто не берёт (тот же названный отказ по таймауту, но без причины). Возможно как дискреция при росте нагрузки.

**Q-K. Машинное правило по compose.** `[VERIFIED: замер]` `yaml.safe_load` на текущих файлах: у `web` и `celery-worker-default` в `docker-compose.prod.yml` и `docker-compose.yml` одинаково `volumes=['/var/run/docker.sock:/var/run/docker.sock']`; остальные сервисы томов с сокетом не имеют. PyYAML доступен (6.0.3) и УЖЕ используется тестом `tests/test_pages/test_https_asset_scheme.py:22,47` (`yaml.safe_load(PROD_COMPOSE.read_text(encoding="utf-8"))`), хотя `tests/test_infra/test_web_service_is_single_process.py` парсит текстом с оговоркой «такая библиотека сегодня доступна лишь транзитивно». Здесь выбран разбор YAML: построчный разбор блока `web` НЕ видит наследования от `x-app-base` — замер ниже показал, что сокет, положенный в якорь, достаётся `web` (и всем сервисам) и ловится только разбором со слиянием. Допущение: транзитивная доступность PyYAML сохранится; падение на импорте будет красным по существу так же, как в соседнем тесте (то же, что у прецедента); манифест не меняется. Что считает правило root-эквивалентным для `web` (список — замер ниже на прототипе, 9 красных написаний + зелёные контроли):
1. том (короткая строка `src:dst[:mode]` ИЛИ длинная форма `{type: bind, source: …}`), чей источник — любой путь, оканчивающийся на `docker.sock`/`containerd.sock`/`podman.sock`/`crio.sock`/`cri-dockerd.sock`, либо каталог, содержащий такой сокет (`/`, `/var`, `/var/run`, `/run`, `/var/lib`, `/var/lib/docker`, `/var/lib/containerd`); режим `:ro` НЕ спасает (Docker API через `ro`-сокет остаётся полным);
2. переменная окружения `DOCKER_HOST` (любое значение — в том числе указывающее на прокси);
3. `privileged: true`, `pid: host`, `network_mode: host`, `userns_mode: host`;
4. `cap_add` с `ALL`, `SYS_ADMIN`, `SYS_PTRACE`, `SYS_MODULE`, `DAC_READ_SEARCH` (в том числе с префиксом `CAP_`);
5. `devices` (любой проброс устройства — дискреция: см. ниже);
6. `volumes_from` другого сервиса — рекурсивно (`volumes_from: [celery-worker-default]` приносит сокет без единой строки в `web`).
Границы правила (выписать в докстринге): `env_file: .env` читает файл вне репозитория — `DOCKER_HOST` оттуда правило не видит (`[ASSUMED]`: в проде такого значения нет, проверить на стенде `docker inspect web-broadcaster --format '{{json .Config.Env}}'` — шаг владельца); именованные тома с `driver_opts` на хост-пути правилом не разбираются; правило судит ТОЛЬКО `web`: сокет `celery-worker-default` остаётся и является ЗЕЛЁНЫМ контролем. Покрывать ли тем же правилом `docker-compose.yml` (dev) — дискреция: рекомендуется ДА, как параметризацию по двум файлам, а сокет с `web` в dev-файле (`docker-compose.yml:30`) снять той же правкой; иначе разработческая композиция разойдётся с боевой и первым же прогоном подключения WA/MAX в dev «работало бы», пока `web` держит сокет. Файл `docker-compose.dev.yml` сервис `web` объявляет без томов (`[VERIFIED: grep]` в нём нет `docker.sock`) — правило ему не мешает.

**Q-L. Подменяемость в тестах.** Тесты подменяют функции менеджеров по месту в их модуле: `patch("app.services.wa_container_manager.start_container", return_value="http://x")` — `tests/test_pages/test_admin_panel.py:720-722, 741-743, 762-763, 787, 808, 824, 851, 897` и `tests/test_pages/test_confirm_delete_transport.py:510`. Мессенджеры подменяют `patch("app.messengers.whatsapp.ensure_wa_container", …)` (`tests/test_whatsapp_routing.py:87-101`, `tests/test_routes/test_sync_groups.py:682`, `tests/test_scripts/test_backfill_account_phones.py:820-821`). После переезда: (а) сторона воркера не меняется — задачи импортируют менеджер внутри функции (как `manage_wa_containers`, `app/worker/tasks.py:657-660`), подмена в модуле менеджера работает как прежде; `ensure_wa_container`/`ensure_max_container` остаются на месте для воркеров и скриптов; (б) сторона `web` получает ОДИН модуль-шов `app/services/worker_control.py` без `docker`, который `web` импортирует ЦЕЛИКОМ (правило проекта «модули целиком», `admin.py:271-278`), тесты подменяют функции в нём. Тесты `test_admin_panel.py` на `admin_restart_worker` придётся переписать на новый шов (расширять, не ослаблять; обязательные контроли «чужой источник и неизвестный аккаунт не доходят до шва» сохраняются).
⚠️ Гейт `tests/test_pages/test_admin_panel.py::test_the_container_api_lives_only_in_the_restart_handler` (`:970-1011`): собирает имена вызовов и атрибутов с подстрокой `container` внутри каждой функции `app/pages/admin.py` и требует, чтобы такая функция была ровно `admin_restart_worker`, и чтобы `stop_container` не встречался. Новые имена шва НЕ должны содержать `container` (иначе красно по ложной причине) либо вызываться только из `admin_restart_worker`; сам тест не ослаблять.

**Q-M. `just prod-backfill-phones`.** `[VERIFIED: justfile]` рецепт: `docker compose -f docker-compose.prod.yml exec -T web uv run python scripts/backfill_account_phones.py --telegram-from-container {{ args }}`. Скрипту нужны: БД, Redis (`WorkerStatusSource` читает `llen` очереди и `/status` воркера), менеджеры контейнеров (`list_worker_containers`, `start_container`, `stop_container`, `wait_for_container_ready`, `get_container_endpoint` — `scripts/backfill_account_phones.py:313-318`) и Celery `inspect` для занятости Telegram. Все они доступны в `celery-worker-default` (тот же образ `broadcaster-app`, тот же `app-base`, сокет). Рецепт: `exec -T celery-worker-default …`. Пин: `tests/test_scripts/test_backfill_account_phones.py::test_recipes_prod_uses_exec_t_web_and_local_has_no_docker` (`:2159-2171`) утверждает дословно `exec -T web uv run python scripts/backfill_account_phones.py --telegram-from-container --account-id 7` — тест надо ПЕРЕПИСАТЬ вместе с рецептом (CONTEXT D-08 разрешает правку; тест закреплял прежний дефект, как в памяти владельца «Тесты фазы закрепляют старые дефекты»). Текст «только из боевого контейнера `web`» остаётся в трёх местах скрипта (докстринг ~31, ~765, справка флага): правится словами «из боевого контейнера» — `test_script_help_runs_and_says_it_writes` проверяет только фрагменты `ПИШЕТ`, `--dry-run`, `--wake`, `401/403/405`, `--type`, `--account-id`, `--limit`, `--telegram-from-container`. Флаг `--telegram-from-container` и его смысл (защита от локального `.env` с боевой базой) не меняются.

## Common Pitfalls

### Pitfall 1: Тест «здоровья» зеленеет вакуумом
**What goes wrong:** `/health` измеряется от момента ПОСЛЕ `sleep` — а пробуждение корутины само ждёт освобождения цикла.
**Why it happens:** блокирующий вызов в цикле останавливает и таймеры.
**How to avoid:** отсчёт от общего `t0`; порог 0,5 с при блокировке 1,5 с; красный на `HEAD` доказывать замером (1,33 с). Фейк-SDK блокирует `threading.Event.wait`, освобождается в `finally`.
**Warning signs:** тест зелёный на неизменённом `payment_service.py`.

### Pitfall 2: Отмена задачи оставляет резерв `pending`
См. Q-D. Тест: `create_payment` в `asyncio.create_task`, `cancel()` посреди вызова, ожидание `expired`; красный на варианте без ветки отмены (замер: `('pending', None)`).

### Pitfall 3: `Configuration.timeout` принят за HTTP-таймаут
Его выставление (`Configuration.configure(..., timeout=15)`) только меняет шаг ожидания между повторами и НЕ ограничивает ни соединение, ни чтение. Замер (Q-A).

### Pitfall 4: Распознавание таймаута по исключению SDK
Все сетевые отказы SDK приходят как `AttributeError`; различать можно только по своему `asyncio.TimeoutError` и по ветке кода. В журнале `payment_create_failed` у сетевого отказа `error_type=AttributeError` — не баг приложения.

### Pitfall 5: `PaymentCreationTimeout` не должен менять тип отказа для страницы
Он — подкласс `PaymentCreationError`, поэтому обработчик `billing.py` его ловит прежней веткой и показывает `PAYMENT_FAILED` (D-05); ветка `ImplausiblePriceError` стоит ПЕРЕД `PaymentCreationError` и независима от него.

### Pitfall 6: Проверка цены после уборки или резерва
`_expire_stale_intents` коммитит, `_reserve_subscription_intent` занимает потолок. Проверка перед ними (замер: `rows 0`). Тест обязан проверять «SDK не вызван ни разу» (`test_the_refusal_never_reaches_yookassa` — образец) и «строки нет».

### Pitfall 7: Бare `Decimal` принимает «странные» числа
См. Q-G; контроли: `" 100 "`, `"１００"`, `"1e3"`, `"100_0"`, `"+100"`.

### Pitfall 8: Перенос Docker в Celery «одним `result.get()` в `web`»
Блокирует цикл и держит слот `--concurrency=2` до ~30 с. Рекомендованная форма: тонкая задача и асинхронное ожидание `/health`; для кнопки админки — `get(timeout=…)` только в `run_in_threadpool`.

### Pitfall 9: Порядок выката
Новый `web` (без сокета) ставит задачи `start_*_worker`, которых нет в старом образе `celery-worker-default`: до перезапуска воркера задачи не разбираются, и подключение WA/MAX получает названный отказ по таймауту. `just prod-deploy` собирает и перезапускает всё сразу; окно — секунды. Это шаг владельца; исполнитель на бою не раскатывает.

### Pitfall 10: Правило по compose проверяет не то место
Построчный разбор блока `web` пропустит наследование и `volumes_from`; правило без зелёного контроля `celery-worker-default` либо краснело бы на сервисе, которому сокет по D-07 положен, либо вакуумно зеленело бы при потерянном блоке `web` (пустой список областей — отдельное утверждение, как в `_service_block`).

### Pitfall 11: Сквозные гейты читают чужие файлы
Правки `billing.py`, `admin.py`, `accounts.py`, `justfile`, compose краснят гейты в файлах, которые исполнитель не открывал; полный список и команды — в разделе «Сквозные гейты».

## Code Examples

### Правило OPS-01 по compose (прототип, замеренный)
```python
# Source: scratchpad/rule/rule.py — прогнан на docker-compose.prod.yml и девяти изменённых копиях
SOCKET_NAMES = ("docker.sock", "containerd.sock", "podman.sock", "crio.sock", "cri-dockerd.sock")
HOST_DIRS_CONTAINING_SOCKET = {"/", "/var", "/var/run", "/run", "/var/lib", "/var/lib/docker", "/var/lib/containerd"}
DANGEROUS_CAPS = {"ALL", "SYS_ADMIN", "SYS_PTRACE", "SYS_MODULE", "DAC_READ_SEARCH"}

def offences(compose: dict, service: str = "web", _seen: set | None = None) -> list[str]:
    svc = compose["services"][service]          # yaml.safe_load раскрывает `<<: *app-base`
    ...                                          # тома (строка и dict), DOCKER_HOST, privileged, pid/network_mode/userns_mode: host,
    ...                                          # cap_add, devices, volumes_from (рекурсивно)
```
Замер (результат прототипа): на `docker-compose.prod.yml` — `web: ["volume '/var/run/docker.sock:/var/run/docker.sock'"]` (КРАСНО), `celery-worker-default: [... той же строкой]`; с удалённым `web.volumes` — `[]` (ЗЕЛЕНО); красные контроли: длинная форма тома, `/run/docker.sock:…:ro`, `/var/run:/var/run`, `/:/host`, `DOCKER_HOST=tcp://proxy:2375`, `privileged`, `pid: host`, `cap_add: [SYS_ADMIN]`, `volumes_from: [celery-worker-default]`, сокет в якоре `x-app-base` при `web` без собственных `volumes`. Контроль «остальные сервисы» — `celery-worker-default` остаётся с сокетом и правилом не судится.

### Замер субпроцессом: `docker` не ввозится приложением
```python
# Source: замер — `python -I -c "from app.main import create_app; import sys; print('docker' in sys.modules)"` → True на HEAD
# Правило: после правки — False; красно сегодня (admin.py ввозит менеджеры целиком).
```

### Сервисный тест отмены
```python
# Source: замер на копии A (scratchpad/copyA/tests/test_services/test_probe_cancel.py)
task = asyncio.create_task(create_payment(db_session, user.id, "3000.00",
                                          kind=KIND_SUBSCRIPTION, switch_authorized=None))
await asyncio.sleep(0.3); task.cancel()
...                                           # ожидание: единственная строка ('expired', None)
```

## Сквозные гейты и записи (заметки оркестратора 6 и 8)

**Гейты, которые правки фазы трогают, и команды** (все запускать до и после; исполнители обязаны называть их в каждом диспатче):

| Гейт | Чем задет | Команда | Замер |
|------|-----------|---------|-------|
| `tests/test_pages/test_htmx_post_pairs.py` | ветка `ImplausiblePriceError` — новый `respond()`-выход `/billing/subscribe`; объявлено `POST_PAIR_CASES_DECLARED = 81`, `PAIRED_302_ASSERTIONS_DECLARED = 193` (`:2563`, `:3577`) | `uv run pytest tests/test_pages/test_htmx_post_pairs.py -q` | на копии A с обеими правками (PAY-03 + PAY-04, без новых пар) — **зелёный**; число поднимать только если план добавляет `_PairCase` (число ставится прогоном, не руками) |
| `tests/test_pages/test_htmx_gates.py` (`OWN_RESPONSE_EXITS`) | новых голых `Response(...)` фаза не добавляет; `respond()` не считается | `uv run pytest tests/test_pages/test_htmx_gates.py -q` | зелёный на копии A |
| `tests/test_pages/test_billing_payment_errors.py` | множество кодов причин (строки 502-516), `test_the_failure_is_recorded_in_the_journal_by_its_own_key` (читает исходник на `payment_create_failed`, `PaymentCreationError`) | `uv run pytest tests/test_pages/test_billing_payment_errors.py -q` | зелёный; не менять множество, если код `PAYMENT_DISABLED` переиспользуется |
| `tests/test_pages/test_notices_surface.py`, `tests/test_templates/` | только если планировщик заведёт новый код реестра/текст | `uv run pytest tests/test_templates tests/test_pages/test_notices_surface.py -q` | не затрагиваются при рекомендованном решении |
| `tests/test_pages/test_admin_panel.py` | `admin_restart_worker` переезжает на шов; AST-гейт `test_the_container_api_lives_only_in_the_restart_handler` | `uv run pytest tests/test_pages/test_admin_panel.py -q` | красный на переезде ОЖИДАЕМО — переписать, не ослаблять |
| `tests/test_pages/test_confirm_delete_transport.py` | подмена `app.services.wa_container_manager.start_container` (`:510`) | `uv run pytest tests/test_pages/test_confirm_delete_transport.py -q` | то же |
| `tests/test_pages/test_connect_phone_capture.py`, `tests/test_routes/test_sync_groups.py`, `tests/test_routes/test_wa_sync_status.py`, `tests/test_whatsapp_routing.py`, `tests/test_messengers/test_whatsapp.py`, `test_max.py` | страницы `accounts.py` меняют способ получения `bridge_url`; подмены `ensure_*` | `uv run pytest tests/test_pages/test_connect_phone_capture.py tests/test_routes/test_sync_groups.py tests/test_routes/test_wa_sync_status.py tests/test_whatsapp_routing.py tests/test_messengers -q` | см. Q-L |
| `tests/test_scripts/test_backfill_account_phones.py` | рецепт `prod-backfill-phones` | `uv run pytest tests/test_scripts/test_backfill_account_phones.py -q` | `test_recipes_prod_uses_exec_t_web_and_local_has_no_docker` переписывается |
| `tests/test_infra/test_web_service_is_single_process.py`, `tests/test_routes/test_billing_webhook_proxy_headers.py`, `tests/test_pages/test_https_asset_scheme.py`, `tests/test_migrations/test_deploy_applies_migrations_before_serving.py` | читают `docker-compose.prod.yml` (текстом/YAML) | `uv run pytest tests/test_infra tests/test_routes/test_billing_webhook_proxy_headers.py tests/test_pages/test_https_asset_scheme.py tests/test_migrations/test_deploy_applies_migrations_before_serving.py -q` | правка снимает строки `volumes` у `web`; блок `web` и `--forwarded-allow-ips` не трогать |
| `tests/test_phone_privacy_gate.py`, `tests/test_phone_gates_parity.py` | сканируют исходники `app/` (в т. ч. новые модули) | `uv run pytest tests/test_phone_privacy_gate.py tests/test_phone_gates_parity.py -q` | прогнать после появления `worker_control.py` и правок `accounts.py` |
| `tests/test_pages/test_schedule_invariants.py::test_no_seed_lifts_check_constraints_without_rolling_back_first` (10-55#9) | НЕ затрагивается (фаза не пишет `PRAGMA ignore_check_constraints`); если новый тест с этим PRAGMA появится — `try/finally` с `await session.rollback()` первой строкой `finally` | `uv run pytest tests/test_pages/test_schedule_invariants.py -q` | — |
| `tests/test_planning/` (записи) | перепись запретов краснеет на каждом НОВОМ плане с `must_haves.prohibitions` (а у этой фазы они будут: запрет стартовой валидации, запрет проверки цены в вебхуке), до пересева | `uv run python scripts/prohibitions_census.py --seed-registry`, затем `uv run pytest tests/test_planning -q` | шапку реестра правит скрипт, руками её не писать; уникальность `T-NN` между планами фазы |

**Записи, называющие долги фазы вне CONTEXT.md.** Замер по дереву; чтение гейтов — `grep` по `tests/test_planning/*.py` на `AR-05-02`, `05-SECURITY`, `docker.sock`, `accepted risk` вернул пусто `[VERIFIED: grep]`; ни один гейт `tests/test_planning/` не читает таблицу принятых рисков `05-SECURITY.md`, строки STATE.md:666-667/695/721 и PROJECT.md:167/438. Гейты, читающие STATE/PROJECT/REQUIREMENTS, — `test_state_progress_matches_roadmap` (счётчики прогресса, ROADMAP-отметки планов) и `test_requirement_completion_follows_verification` (флажки требований только после вердикта `passed`). Значит планы записей не трогают; всё ниже — закрытие фазы (по образцу коммита `9dfdc48f` Фазы 21):
- `STATE.md:666` (CR-02 р.2) — ссылки устарели: вызов теперь `payment_service.py:722`, компоуз-команда `docker-compose.prod.yml:103` (в записи: `:128-141`, `:87`). Обоснование отсрочки «таймаута SDK всё равно не предоставляет» этой разведкой ПОДТВЕРЖДЕНО (Q-A) и именно поэтому решение трёхслойное. Закрыть по факту.
- `STATE.md:667` (WR-07 р.3), `:695` (назначение владельца `AR-05-02`), `:721` (IN-06 р.7) — монтирование теперь `docker-compose.prod.yml:108` (в записи `:91-92`); закрыть по факту; `05-SECURITY.md:115-121` (`AR-05-02`) — приписать закрытие в Фазе 22 (риск при этом был принят владельцем `chubav`; снятие — по его слову, не планом).
- `PROJECT.md:167`, `:438` — строки «Надёжность оплаты и сервера» → закрыты.
- todo `.planning/todos/pending/plan-price-credibility-bound.md` → `completed/` после исполнения.
- `REQUIREMENTS.md` PAY-03/PAY-04/OPS-01 — флажки/клетки только после вердикта `passed`.
Ловушки закрытия из памяти владельца: `phase.complete` пишет шире имени (Current Position, +N к скорости); отметка плана в ROADMAP расходится с `progress.completed_plans` — править рукой.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| синхронный `YooPayment.create` в `async def` без таймаута (STATE.md:666) | поток + `wait_for` + таймаут HTTP-адаптера | эта фаза | `/health` не блокируется; отказ человеку вовремя |
| `docker.sock` в `web` и `celery-worker-default` | сокет только в `celery-worker-default` | эта фаза | компрометация `web` не даёт управление демоном |
| `bridge_url` вызывает Docker синхронно внутри цикла `web` | `web` получает `bridge_url` явно и ждёт готовности асинхронно | эта фаза | побочный выигрыш: подключение WA/MAX больше не блокирует цикл `web` до ~30 с |

**Deprecated/outdated:**
- Описание todo `plan-price-credibility-bound` (46 190 / 923 800 дней, `PLAN_LIMITS`) — снятая модель (05.1-07); цена на полный месяц, но порог остаётся (D-01/D-02).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Срок жизни неоплаченного платежа ЮKassa (redirect) в документации не назван; «осиротевший» платёж рано или поздно отменяется как `expired_on_confirmation` | Q-C | если не отменяется — висит у ЮKassa неограниченно; на нашей стороне ничего не меняется |
| A2 | Какие форматы суммы принимает `amount.value` ЮKassa (кроме `"3000.00"`), не проверялось | Q-G | строгая регулярка могла бы отказать допустимому, но здоровому значению; значение по умолчанию подходит |
| A3 | Отмена обработчика при обрыве клиента достижима через Starlette 0.52 `BaseHTTPMiddleware` | Q-D | риск `pending` без ветки отмены меньше; ветка и тест сервисного уровня остаются полезными |
| A4 | `env_file: .env` боевого стенда не задаёт `DOCKER_HOST` для `web` | Q-K | правило не видит этот путь; проверка — на стенде, шаг владельца |
| A5 | Замена `ApiClient.get_session` переживёт обновление `yookassa` (версия закреплена 3.10.0) | Pattern 2 | при смене внутренностей SDK таймаут HTTP молча пропадёт; закреплено тестом на адаптер сессии |
| A6 | `AsyncResult.get(timeout=…)` из потока `web` с Redis-бэкендом не ограничен `disable_sync_subtasks` (оно запрещает вызов ВНУТРИ задачи) | Pattern 3 | если ограничено — для кнопки админки нужен опрос состояния; проверить тестом на настоящем Celery-приложении с `task_always_eager`/`ping` |
| A7 | Тот же ключ идемпотентности с ДРУГИМ телом запроса ЮKassa обрабатывает без ошибки/с ошибкой — страница не говорит | Q-C | не влияет: тело повтора не меняется |
| A8 | Значения 15 с / (5, 10) с выбраны по окну ЮKassa 30 с и ориентиру CONTEXT, а не по измерению задержек боя | Q-B | при реально медленных ответах ЮKassa человек чаще видит отказ; значения — константы, меняются без миграции |
| A9 | `just` и `docker` на машине исполнителя установлены и тесты на них не опираются (`just --dry-run` нужен существующим тестам рецептов) | Environment | тесты рецептов красные по недоступности `just` |

## Open Questions (RESOLVED)

1. **Судьба «осиротевшего» платежа таймаута (D-04 велел остановиться и вынести, если факт не подтвердится).**
   - What we know: `expired`-строка С `yookassa_payment_id` вебхук зачисляет (подтверждено тестом). Резерв таймаута — БЕЗ id (мы ответа не получили), вебхук его не найдёт (`webhook_payment_not_found`, `False`). Ключ идемпотентности — новый `uuid4` на каждый вызов и нигде не хранится: повтор человека создаёт второй платёж, прежний не возвращается. Оплатить платёж таймаута некому (ссылка в потерянном ответе), поэтому денег без доступа не возникает.
   - What's unclear: нужен ли владельцу механизм подбора такого платежа (деньги это не двигает, но у ЮKassa остаётся «висящий» платёж до его отмены).
   - Options: **(A)** принять: резерв `expired` без id, отказ человеку, запись журнала `payment_create_timeout` с `idempotency_key`, `user_id`, `amount`; осиротевший платёж отменяет ЮKassa сама. Последствия: ничего нового в БД; сверка вручную по ключу из журнала. **(B)** детерминированный ключ из `id` резерва (`f"…{reserved.id}"`) и повтор запроса с тем же ключом при следующей попытке человека — вернёт тот же платёж (24 ч). Последствия: нужен способ найти «последний таймаутный» резерв и протащить ключ в новую попытку (или колонка + миграция), потолок и порядок «резерв → сеть» усложняются; в D-04 Фазы 8 вторая сетевая операция на денежном пути отвергнута. **(C)** после таймаута GET/отмена платежа у ЮKassa — второй сетевой вызов на денежном пути, прямо отвергнут Фазой 8 (D-02).
   - Recommendation: **(A)**. Формулировку D-04 «запоздалое `succeeded` зачисляется» уточнить: для случая таймаута это не происходит и не может привести к потере денег, пока `confirmation_url` не доставлен.
   - **RESOLVED — (A), решение владельца 2026-11-25, прогон `/gsd-plan-phase 22`** (AskUserQuestion, выбран вариант «Принять как есть (Рекомендуется)»). Резерв таймаута гасится в `expired` без `yookassa_payment_id`; человек видит понятный отказ; журнал пишет собственное событие `payment_create_timeout` с `idempotency_key`, `user_id`, `amount`. Уточнение D-04 принято: для таймаута запоздалое `payment.succeeded` НЕ зачисляется (`webhook_payment_not_found`), и это не потеря денег, пока `confirmation_url` не доставлен человеку. Вариант **(B)** (детерминированный ключ и повтор с тем же ключом) — ОТВЕРГНУТО ВЛАДЕЛЬЦЕМ 2026-11-25. Вариант **(C)** (GET/отмена у ЮKassa после таймаута) — ОТВЕРГНУТО ВЛАДЕЛЬЦЕМ 2026-11-25 (вдобавок противоречит D-02 Фазы 8).
2. **Название отказа админки при лежащем `celery-worker-default` (D-08).** Словарь реестра закрытый; `WORKER_RESTART_FAILED` говорит «демон контейнеров не отвечает» (`notices.py`). Это в Claude's Discretion («точный текст отказов»): рекомендация — переиспользовать `WORKER_RESTART_FAILED` для обоих отказов (демон/исполнитель) с лог-событием, различающим причину, чтобы не трогать реестр и гейты; владельцу вопрос НЕ нужен, если его устраивает текст. Если владелец хочет отдельную фразу («служба управления воркерами не отвечает») — это новый код реестра: `notices.py`, множество кодов страницы, `test_notices_surface.py`.
   - **RESOLVED — в пределах Claude's Discretion (CONTEXT: «точный текст отказов»), оркестратор `/gsd-plan-phase 22`, 2026-11-25:** переиспользовать `WORKER_RESTART_FAILED` для обоих отказов (демон / исполнитель Celery) с лог-событием, различающим причину; реестр уведомлений и гейты не трогаются. Владельцу вопрос не задавался (дискреция); отдельная фраза — новый код реестра — не вводится.
3. **Снимать ли сокет с `web` и в dev-композиции (`docker-compose.yml:30`).** Критерий роадмапа — только боевая конфигурация. Рекомендация (дискреция): да, той же правкой, правило параметризовано двумя файлами; цена — разработчику, поднимающему подключение WA/MAX локально, нужен запущенный `celery-worker-default` (в `docker-compose.yml` он уже есть).
   - **RESOLVED — в пределах Claude's Discretion (транспорт D-07), оркестратор `/gsd-plan-phase 22`, 2026-11-25:** да — сокет снимается с `web` и в `docker-compose.yml` той же правкой, машинное правило параметризовано двумя файлами (боевой — критерий 4 роадмапа, dev — та же гарантия).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python (`.venv`) | все тесты | ✓ | 3.12.13 | — |
| `uv` / `pytest` | запуск тестов | ✓ (через `.venv`; интерпретатор использован напрямую) | pytest из `uv.lock` | — |
| `just` | тесты рецептов (`just --dry-run`) | ✓ | 1.45.0 | — |
| `docker` CLI | не нужен тестам; нужен владельцу на выкате | ✓ | — | — |
| `node` | `gsd-tools` | ✓ | — | — |
| Docker-демон на боевом стенде | выкат и проверка `docker inspect` | вне репозитория | — | шаг владельца |
| PyYAML | правило по compose | ✓ | 6.0.3 (транзитивно) | — (падение на импорте = красный, как у `test_https_asset_scheme.py`) |

**Missing dependencies with no fallback:** none для исполнителя.
**Missing dependencies with fallback:** none.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9 + pytest-asyncio (`asyncio_mode` по `pyproject.toml`), `httpx.AsyncClient` + `ASGITransport` |
| Config file | `pyproject.toml` (маркер `planning` для `tests/test_planning/`) |
| Quick run command | `uv run pytest <файл>::<тест> -q` (точечно; в боевом `.venv` — `.venv/bin/python -m pytest …`) |
| Full suite command | `just test` (~46 мин; НЕ гонять в плане, таймаут 5400 с, делает оркестратор) |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? / RED today |
|--------|----------|-----------|-------------------|--------------------------|
| PAY-03 / крит. 1 | пока вызов SDK висит, `/health` отвечает вовремя; отказ по таймауту — `302 /billing?notice=payment_failed` | интеграционный (ASGI, один цикл) | `uv run pytest tests/test_pages/test_billing_pay_timeout.py::test_health_answers_while_the_sdk_call_hangs -q` | ❌ Wave 0 — **RED на HEAD**: `health 1.33 с > 0,5` (замер) |
| PAY-03 / крит. 2 | после таймаута резерв `expired`, `yookassa_payment_id IS NULL`, повторная попытка проходит (`[expired, pending]`) | интеграционный | `uv run pytest tests/test_pages/test_billing_pay_timeout.py::test_a_timeout_leaves_an_expired_reserve_and_the_next_attempt_is_free -q` | ❌ Wave 0 — RED (константы таймаута нет; поведение «ждёт вечно») |
| PAY-03 | таймаут пишет `payment_create_timeout` (не `payment_create_failed`), с `idempotency_key` | сервисный (захват логов structlog) | `uv run pytest tests/test_services/test_payment_create_timeout.py::test_the_timeout_has_its_own_journal_event -q` | ❌ Wave 0 — RED |
| PAY-03 | отмена `create_payment` посреди вызова гасит резерв (не оставляет `pending`) | сервисный | `uv run pytest tests/test_services/test_payment_create_timeout.py::test_a_cancelled_call_does_not_leave_a_pending_reserve -q` | ❌ Wave 0 — **RED без ветки отмены** (замер: `('pending', None)`) |
| PAY-03 | вызов идёт в выделенном пуле (`yookassa-*`), не в `MainThread`/исполнителе по умолчанию | сервисный (фейк пишет `threading.current_thread().name`) | `uv run pytest tests/test_services/test_payment_create_timeout.py::test_the_sdk_call_runs_in_the_dedicated_pool -q` | ❌ Wave 0 — RED (`MainThread`) |
| PAY-03 | сессия SDK несёт таймаут по умолчанию (адаптер подставляет `timeout`, если не задан) | юнит (`ApiClient().get_session()` + подмена `HTTPAdapter.send` базового класса) | `uv run pytest tests/test_services/test_yookassa_http_timeout.py -q` | ❌ Wave 0 — RED (`timeout is None`); при обновлении SDK краснеет как сторож (A5) |
| PAY-03 | запоздалый успех потока ничего не пишет; вебхук на id, которого у нас нет → `False`, доступ не выдан | сервисный | `uv run pytest tests/test_services/test_payment_create_timeout.py::test_a_late_success_writes_nothing_and_an_unknown_webhook_credits_nothing -q` | ❌ Wave 0 — характеризационный (зелёный; закрепляет границу CR-01 и ответ владельца по Q1) |
| PAY-03 (факт D-04 а) | вебхук зачисляет `expired`-строку с id | сервисный | `uv run pytest tests/test_services/test_payment_intent_cap.py::test_a_claim_is_won_on_an_expired_intent -q` | ✅ существует, зелёный |
| PAY-04 / крит. 3 | цены `0.05, 1.00, 30.00, 99.99, 0, -5, NaN, abc, " 100 ", "１００", "1e3"` — отказ `PAYMENT_DISABLED`, SDK не вызван, строк `payments` нет, в журнале `subscription_price_implausible` с ценой и порогом | интеграционный параметризованный | `uv run pytest tests/test_pages/test_billing_price_floor.py -q` | ❌ Wave 0 — **RED на HEAD**: 8 из 10 базовых значений (замер: `sdk_calls 1 rows 1`) |
| PAY-04 | контроли `100.00`, `3000.00` проходят (SDK вызван один раз, одна строка) | то же | то же | ❌ Wave 0 — зелёные контроли |
| PAY-04 / D-29 | вебхук по платежу с суммой `"0.05"` всё равно даёт месяц (проверка цены в вебхук НЕ добавлена) | сервисный | `uv run pytest tests/test_services/test_payment_service.py -k webhook -q` + новый `test_a_webhook_for_an_implausible_amount_still_credits_the_month` | ❌ Wave 0 — характеризационный (зелёный) |
| PAY-04 | порог — константа кода, не настройка (`MIN_PLAUSIBLE_PRICE` не в `Settings`); ссылка на D-02 в докстринге | юнит | `uv run pytest tests/test_services/test_price_floor_is_code_constant.py -q` | ❌ Wave 0 |
| PAY-04 | `Settings.subscription_price` остаётся единственным числом цены; старт приложения с ценой `"0.05"` не падает (запрет стартовой валидации) | юнит | `uv run pytest tests/test_config.py -q` + новый `test_the_app_starts_with_an_implausible_price` | ❌ Wave 0 |
| OPS-01 / крит. 4 | в `web` (prod и dev compose) нет root-эквивалентного Docker-доступа; контроли — девять красных написаний, зелёные: `celery-worker-default` с сокетом | инфраструктурный (YAML) | `uv run pytest tests/test_infra/test_web_has_no_docker_access.py -q` | ❌ Wave 0 — **RED на HEAD**: `web: ["volume '/var/run/docker.sock:…'"]` (замер) |
| OPS-01 | приложение (`create_app`) не ввозит `docker` и менеджеры контейнеров | субпроцесс (`python -I -c …`) | `uv run pytest tests/test_infra/test_web_has_no_docker_access.py::test_the_web_app_does_not_import_the_docker_sdk -q` | ❌ Wave 0 — **RED на HEAD**: `'docker' in sys.modules → True` (замер) |
| OPS-01 / крит. 5 | подключение WA/MAX из страницы не обращается к Docker (`ensure_*` не вызван; мессенджер получает `bridge_url=`), задача ставится при мёртвом воркере | интеграционный | `uv run pytest tests/test_pages/test_connect_workers_via_celery.py -q` | ❌ Wave 0 — RED (`ensure_wa_container` вызван) |
| OPS-01 / крит. 5 | подъём воркера не блокирует цикл (`/health` отвечает, пока ожидается готовность) | интеграционный | то же | ❌ Wave 0 — RED (до ~30 с блокировки) |
| OPS-01 / D-08 | лежащий `celery-worker-default` (задача не разбирается) → названный отказ по таймауту, не повисший запрос | интеграционный | то же | ❌ Wave 0 |
| OPS-01 / крит. 5 | рестарт воркера из админки идёт через шов; неизвестный аккаунт/чужой источник до шва не доходят; отказ — слова + запись журнала | интеграционный | `uv run pytest tests/test_pages/test_admin_panel.py -k restart -q` | ✅ файл есть — тесты переписать (красные на переезде) |
| OPS-01 | тонкие задачи `start_wa_worker`/`start_max_worker` вызывают `start_container` своего менеджера и ничего больше; принимают только `account_id: int` | юнит | `uv run pytest tests/test_worker_tasks.py -k start_ -q` | ❌ Wave 0 |
| OPS-01 / крит. 5 | `just prod-backfill-phones` исполняется в `celery-worker-default` | юнит (`just --dry-run`) | `uv run pytest tests/test_scripts/test_backfill_account_phones.py::test_recipes_prod_uses_exec_t_celery_worker_default -q` | переписать существующий `…exec_t_web…` — RED до правки рецепта |
| OPS-01 | `just prod-backfill-phones` по-прежнему опрашивает работающие и будит остановленные по `--wake` | юнит (существующие 4 теста источника/пробуждения) | `uv run pytest tests/test_scripts/test_backfill_account_phones.py -q` | ✅ зелёные (скрипт не меняется кроме текста) |

### Sampling Rate
- **Per task commit:** точечный тест задачи + `uv run pytest tests/test_pages/test_htmx_gates.py -q`.
- **Per wave merge:** модули из таблицы «Сквозные гейты» (минуты, а не 46 мин).
- **Phase gate:** полная суита `just test` с таймаутом 5400 с (оркестратор) + `tests/test_planning`.

### Wave 0 Gaps
- [ ] `tests/test_pages/test_billing_pay_timeout.py`, `tests/test_services/test_payment_create_timeout.py`, `tests/test_services/test_yookassa_http_timeout.py` — PAY-03
- [ ] `tests/test_pages/test_billing_price_floor.py`, `tests/test_services/test_price_floor_is_code_constant.py` — PAY-04
- [ ] `tests/test_infra/test_web_has_no_docker_access.py`, `tests/test_pages/test_connect_workers_via_celery.py`, правки `tests/test_worker_tasks.py` — OPS-01
- [ ] Прототипы зависающего SDK, `threading.Event`, захвата структурных логов — общий помощник в `tests/` (замер: `threading.Event.wait(5)` с `release.set()` в `finally`)
- [ ] Framework install: не нужен

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | косвенно (аутентификация вебхука — заголовок прокси, отключаемый `YOOKASSA_WEBHOOK_VERIFY_IP`; не меняется) | существующий гард, не трогать |
| V3 Session Management | нет | — |
| V4 Access Control | да — минимизация привилегий процесса `web` (нет доступа к демону), админка: `require_admin` + `is_same_origin` перед шагом перезапуска сохраняются | `require_admin`, сверка источника, права контейнера |
| V5 Input Validation | да — цена `subscription_price` (строгий ASCII-формат, `Decimal`, `is_finite`); `account_id` задачи — `int`, канал — константа имени задачи | регулярка + `Decimal`, `id_in_column`, типизированные аргументы задач |
| V6 Cryptography | нет | — |
| V7 Error Handling and Logging | да — свои события `subscription_price_implausible`, `payment_create_timeout`; текст чужого исключения на экран не выходит (T-05-47) | structlog, закрытый реестр уведомлений |
| V10/V14 Configuration | да — правило по compose фиксирует конфигурацию боя | `yaml.safe_load`-гейт |

### Known Threat Patterns for этого стека

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| RCE/SSRF на пути `POST /api/billing/webhook` в `web` с `docker.sock` ⇒ полный контроль над демоном хоста (OPS-01, AR-05-02) | Elevation of Privilege | сокет снят с `web`; управление контейнерами — только в `celery-worker-default`; правило по compose краснеет на возврате; транспорт — узкие задачи без параметров образа/монтирований |
| Скомпрометированный `web` ставит произвольную Celery-задачу | Elevation of Privilege / Tampering | json-сериализатор, зарегистрированные имена, аргумент только `int`; НЕ заводить универсальную «запусти контейнер»-задачу |
| Подвисшая ЮKassa останавливает приём запросов (одно-процессный uvicorn) | Denial of Service | поток + `wait_for` + таймаут HTTP; выделенный пул 8 потоков изолирует отказ от прочих `to_thread` |
| Исчерпание пула зависшими потоками | Denial of Service | верхняя граница жизни потока ≈51 с (замер формулы); очередь пула снимается `wait_for` |
| Неправдоподобная цена в `.env` раздаёт месяц за копейки | Tampering/Repudiation | отказ до резерва и SDK, `error`-запись с ценой и порогом; вебхук не судит (D-29) |
| Подмена суммы через форму | Tampering | цену читает только сервер (T-05.1-06); форма без полей — не меняется |
| Подделка межсайтового запроса на кнопку «Перезапустить воркер» | Spoofing/Tampering | `is_same_origin` первой строкой обработчика (T-06-RST2) — сохраняется |
| Резерв `pending` после отмены запроса запирает человека | Denial of Service | ветка `CancelledError` гасит резерв |
| Раскрытие текста исключения SDK человеку | Information Disclosure | отказ — код реестра; текст — только в журнал (T-05-47) |

Поверхность, которую правило НЕ закрывает (назвать в отчёте об угрозах): `DOCKER_HOST` через `.env`, ручной запуск контейнера вне файла, второй файл композиции (то же ограничение записано в `test_web_service_is_single_process.py`).

## Sources

### Primary (HIGH confidence)
- Код и тесты проекта (все пути выше) — прочитаны в этой сессии, значения процитированы дословно рядом с утверждениями.
- `.venv/lib/python3.12/site-packages/yookassa/client.py`, `configuration.py`, `payment.py` (3.10.0) — HTTP-клиент SDK, отсутствие таймаута.
- Замеры на копиях дерева в каталоге-черновике сессии: тест D-06 (RED→GREEN), 73 существующих теста платежа, 215 тестов сквозных гейтов, параметризованный замер цены, замер отмены, TLS-стенд без ответа (SDK с адаптером и без), прототип правила по compose с 10 контролями.

### Secondary (MEDIUM confidence)
- yookassa.ru/developers/using-api/basics `[CITED]` — ключ идемпотентности 24 ч, формат ≤64 символа (рекомендован V4 UUID), 500 после 30 с.
- yookassa.ru/developers/using-api/response-handling/http-codes `[CITED]` — HTTP 500 «не говорит об успешности»; повтор тем же ключом или GET.
- yookassa.ru/developers/payment-acceptance/getting-started/payment-process `[CITED]` — отмена неподтверждённого платежа как `expired_on_confirmation`; срок зависит от способа оплаты.
- github.com/Tecnativa/docker-socket-proxy `[CITED]` — фильтрация по секциям API и методу; `POST` по умолчанию выключен; про параметры `create` ничего не сказано.
- docs.python.org `concurrent.futures.Future.cancel` `[CITED]` — отмена снимает задание из очереди, но не запущенное.

### Tertiary (LOW confidence)
- Достижимость отмены обработчика через `BaseHTTPMiddleware` (A3); поведение `AsyncResult.get` из потока `web` (A6) — не проверялось на настоящем Celery.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — новых пакетов нет, версии из `uv.lock`; поведение SDK измерено.
- Architecture: HIGH для PAY-03/PAY-04 (замерено на копиях); MEDIUM для OPS-01 — схема тонких задач и `bridge_url=` обоснована кодом и дерево-замерами, но сквозного прогона с настоящим Celery и Docker не было (шаг владельца при выкате).
- Pitfalls: HIGH — три из пяти ловушек измерены (вакуумный тест, отмена, `Decimal`), остальные следуют из прочитанного кода.

**Research date:** 2026-11-25
**Valid until:** 2026-12-25 (код проекта меняется быстро; SDK закреплён 3.10.0)
