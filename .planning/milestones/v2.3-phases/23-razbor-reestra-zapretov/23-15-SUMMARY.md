---
phase: 23-razbor-reestra-zapretov
plan: 15
subsystem: planning
tags: [prohibitions-census, yaml, scope-digest, registry-preview]
requires:
  - phase: 23-12
    provides: Карточки партий, валидация доказательств, групп и предложений
  - phase: 23-14
    provides: Снимок 23-14-v1 и дословный ответ владельца
provides:
  - Сверка точной разности со снимком и отдельной подборки новых споров
  - Проверка областей решений по фазам, классам, счётчикам и отпечатку состава
  - Воспроизводимый кандидат реестра для 23-16
affects: [23-16, 23-17]
actuals:
  tokens: 14107
  tasks: 3
  commits: 6
  plan_head_before: 1e1bc19f8da10c94a7560639dcca0e87e2807eee
  plan_head_after: 8c3bd6b297d00c193aacbcfc76bfb6b33a775859
tech-stack:
  added: []
  patterns: [Сверка неизменного снимка, Канонический SHA-256 области, Расчёт реестра на глубокой копии]
key-files:
  created:
    - .planning/phases/23-razbor-reestra-zapretov/23-ADDITIONS.yaml
    - .planning/phases/23-razbor-reestra-zapretov/23-15-SUMMARY.md
  modified:
    - scripts/prohibitions_census.py
    - tests/test_planning/test_plan_prohibitions_census.py
key-decisions:
  - По ответу 23-14-v1 в кандидат перенесены десять разрешений классов и require-enforcement для product-invariant.
  - Живая выборка вне Фазы 10 совпала со снимком из 756 тождеств. Подборка дополнений пуста.
patterns-established:
  - Исходные режимы разбора сверяют партии по снимку. Режим additions сверяет оставшиеся тождества и их ответы отдельно.
  - Решение класса ищется по паре области и класса. Формат записей Фазы 10 сохраняется.
requirements-completed: [CENS-01, CENS-02, CENS-03, CENS-04]
coverage:
  - id: D1
    description: Точная сверка дополнений к исходному ответу и обязательных решений по новым спорам.
    requirement: CENS-01
    verification:
      - kind: integration
        ref: "uv run python scripts/prohibitions_census.py --review additions"
        status: pass
      - kind: unit
        ref: "tests/test_planning/test_plan_prohibitions_census.py#test_cens_additions"
        status: pass
    human_judgment: false
  - id: D2
    description: Изоляция разрешений классов по областям и точному составу каждой области.
    requirement: CENS-02
    verification:
      - kind: unit
        ref: "tests/test_planning/test_plan_prohibitions_census.py#test_cens_scopes"
        status: pass
      - kind: integration
        ref: "uv run python scripts/prohibitions_census.py --review approved"
        status: pass
    human_judgment: false
  - id: D3
    description: Кандидат со всеми диспозициями, действующими ссылками на правила и историческими записями Фазы 10.
    requirement: CENS-03
    verification:
      - kind: unit
        ref: "tests/test_planning/test_plan_prohibitions_census.py#test_cens_preview"
        status: pass
      - kind: integration
        ref: "uv run python scripts/prohibitions_census.py --review preview"
        status: pass
      - kind: manual_procedural
        ref: "Выборочная сверка утверждений тестов и отрицательного поиска по 21-03#1, 21-01#0 и 22-02#0"
        status: pass
    human_judgment: false
  - id: D4
    description: Подготовка полного кандидата при рабочем историческом гейте биекции засеянного реестра.
    requirement: CENS-04
    verification:
      - kind: integration
        ref: "uv run python scripts/prohibitions_census.py --check"
        status: pass
      - kind: integration
        ref: "uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q"
        status: pass
    human_judgment: false
duration: 12min
completed: 2026-12-13
status: complete
---

# Phase 23 Plan 15 — Кандидат реестра запретов

**Рассчитан воспроизводимый кандидат на 1 077 строк. За пределами Фазы 10 применены 520 разрешений, для 236 инвариантов перенесены результаты поиска действующих правил.**

## Performance

- Выполнение с `2026-12-13T20:54:06Z` по `2026-12-13T21:06:46Z`, 12 минут.
- Завершены три задачи. Три файла входят в коммиты задач, сводка зафиксирована отдельно.

## Accomplishments

- В [23-ADDITIONS.yaml](23-ADDITIONS.yaml) зарегистрирована пустая разность. Снимок `23-14-v1` и текущая перепись содержат по 756 строк вне Фазы 10. Исходные режимы повторно сверили 11 партий, 72 спорные группы и 11 решений владельца.
- Область `23` охватывает фазы `07, 08, 09, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23`. Счётчики каждой ветви проверяются по её классу внутри области. SHA-256 канонического состава области — `efab711e0d662e8e9094eb6eaa351ecd0b420910fa89d06bc0e961d81770152d`.
- Два расчёта дали одинаковый `dump_registry`, SHA-256 — `ce26022e6f876d7c7cdac749d8506ed7d1ba6f6f2f2417490543dd2d0d7a80f8`. На диске остался исходный засеянный реестр с SHA-256 `b4f06364df98e29cce393cd668db26c1d5324d3d773abca740627830f1532988`. В кандидате равны исходным все 321 строки Фазы 10, 11 исторических решений по классам и 2 решения по строкам.
- Сверены исходные байты предложения с `proposal_sha256` и вариант `confirm` с дословным ответом. Подтверждены все 11 ветвей и адресат работы по `product-invariant`. В ответе пустой список исключений. Содержимое исходных [решений по классам](23-OWNER.yaml) и [спорных групп](23-DISPUTES.yaml) совпадает с базовым коммитом.

### Распределение области 23

| Класс | Строк | Диспозиции |
| --- | ---: | --- |
| gate-integrity | 256 | 256 permitted |
| live-environment-safety | 10 | 10 permitted |
| owner-decision-reserved | 38 | 38 permitted |
| plan-file-scope | 52 | 52 permitted |
| product-invariant | 236 | 66 enforced, 164 partially-enforced, 6 unresolved |
| record-immutability | 39 | 39 permitted |
| requirement-flag | 18 | 18 permitted |
| self-certification | 30 | 30 permitted |
| superseded-text-kept | 18 | 18 permitted |
| vendored-runtime-and-dependencies | 19 | 19 permitted |
| work-owned-elsewhere | 40 | 40 permitted |

Для шести `unresolved` записана причина «правила нет». Отрицательный поиск хранится в карточках `09-02#0`, `09-05#1`, `18-01#2`, `20-03#3`, `22-02#0` и `22-02#1`. Для остальных инвариантов сверены 490 уникальных ссылок на правила и их координаты. Каждая частичная запись содержит остаток.

### Ручная сверка доказательств

- `21-03#1` — проверка незанятого и занятого адресов прямо сравнивает пустые ответы 403. Правило размещения гарда проверяет порядок отказа в обработчиках. [Проверка ответа](../../../tests/test_pages/test_origin_guard_auth_behaviour.py#L314), [правило размещения](../../../tests/test_pages/test_origin_guard_on_form_routes.py#L305).
- `21-01#0` — проверка читает claims и перебирает восьмисимвольные отрезки хеша. Соседняя проверка меняет соль и секрет. Меньшие отрезки и точная формула HMAC остаются за границей покрытия. [Проверки отпечатка](../../../tests/test_services/test_auth_service.py#L107).
- `22-02#0` — журнальный тест сравнивает ключ одной попытки с аргументом SDK. Тест повтора сверяет состояния и идентификаторы платежей. В этих утверждениях отсутствует проверка свежести и несохранения ключа. [Журнал таймаута](../../../tests/test_services/test_payment_create_timeout.py#L207), [повтор попытки](../../../tests/test_pages/test_billing_pay_timeout.py#L157).

Новых тождеств, требующих повторного смыслового разбора, не появилось. Покрытие остальных строк взято из ранее проверенных карточек и решений спорных групп.

## Task Commits

| Задача | RED | GREEN |
| --- | --- | --- |
| 1. Сверить дополнения | `79b043fd10534b31e91e89a13ab04a8b7a289c8e` | `7cb5f1eadc3fd79160a601e842c7b914617307bf` |
| 2. Разделить области решений | `f3d8c00af4ecda96074bcc94c45025e17960c832` | `33746c847af99bdd06c82b5f8b1a019fe76982a9` |
| 3. Рассчитать полный кандидат | `d00d56b6da71cce69395fc4c656836c9c6c1cdf8` | `8c3bd6b297d00c193aacbcfc76bfb6b33a775859` |

### RED

Каждый целевой тест завершился на утверждении с кодом 1 до своего GREEN. GSD подтвердил три отчёта JUnit вердиктом `RED_EVIDENCE_OK`.

| Команда | Причина |
| --- | --- |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_additions --junitxml=.gsd/tdd-evidence/23-15/additions.xml` | Корректная пустая разность получила отказ о неизвестном режиме `additions`. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_scopes --junitxml=.gsd/tdd-evidence/23-15/scopes.xml` | Перестановка тех же решений переключила `gate-integrity` между `permit-class` и `require-enforcement`. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_preview --junitxml=.gsd/tdd-evidence/23-15/preview.xml` | Полный временный набор получил отказ о неизвестном режиме `preview`. |

### Проверки приёмки

| Команда | Результат |
| --- | --- |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_additions` | 1 passed. Проверены пустая разность, повторный засев, спорный ключ без ответа, подмена отпечатка, дубль и исчезновение или изменение ключа. |
| `uv run python scripts/prohibitions_census.py --review additions` | Код 0 и «СВЕРЕНО --review additions». Снимок 756, текущий набор 756, дополнений 0. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_scopes` | 1 passed. Смысл ветвей и вывод разбивки одинаковы при перестановке блоков, все порчи областей отклонены. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_preview` | 1 passed. Копии воспроизводимы, допустимое исключение принято, смешанные поля, чужое правило, неполное дополнение и подмена ответа или предложения отклонены. |
| `uv run python scripts/prohibitions_census.py --review preview` | Код 0 и «СВЕРЕНО --review preview». Сравнены две сериализации, напечатано распределение по двум областям. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q` | 121 passed, одно предупреждение Passlib об устаревании `crypt`. |
| `uv run python scripts/prohibitions_census.py --review all` и `--review approved` | СВЕРЕНО. 756 карточек, 72 спора и 11 классов. |
| `uv run python scripts/prohibitions_census.py --check` | Код 0. Исторический гейт сверил 1 077 строк засеянного реестра. |
| `uv run python -m compileall -q scripts/prohibitions_census.py tests/test_planning/test_plan_prohibitions_census.py` | Код 0. |

## Files Created/Modified

- [prohibitions_census.py](../../../scripts/prohibitions_census.py) проверяет дополнения, области решений и диспозиции кандидата.
- [test_plan_prohibitions_census.py](../../../tests/test_planning/test_plan_prohibitions_census.py) проверяет положительные и отрицательные сценарии в изолированных деревьях.
- [23-ADDITIONS.yaml](23-ADDITIONS.yaml) фиксирует размер разности, дату и версию исходного ответа.

## Decisions Made

Решения по классам взяты из ответа 23-14-v1. Пустая разность определена сверкой тождеств и отпечатков.

## Deviations from Plan

Отсутствуют. Граф обновляет оркестратор после интеграции согласно условиям запуска.

## Issues Encountered

Отсутствуют.

## User Setup Required

Дополнительная настройка не требуется.

## Next Phase Readiness

План 23-16 получает `_review_preview(root, records, document)` для единственной записи после проверки окончательного гейта.

## Self-Check: PASSED
