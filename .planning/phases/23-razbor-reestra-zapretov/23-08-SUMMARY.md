---
phase: 23-razbor-reestra-zapretov
plan: "08"
subsystem: planning
tags: [prohibitions, census, yaml, pytest]
requires:
  - phase: 23-razbor-reestra-zapretov
    provides: Формат карточек и проверка живой переписи из 23-01
  - phase: 16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel
    provides: Архивные планы 16-29…16-48 и источники исправлений гейтов и диспозиций ревью
provides:
  - 75 обоснованных карточек партии 08
  - Границы действующих проверок для уточнения классификации и связи с их предшественниками
affects: [23-12, 23-13, 23-16]
actuals:
  tokens: 17409
  tasks: 2
  commits: 2
  plan_head_before: 656d0ab24c5f4c0ff352f75358b4b16ca8949a3a
  plan_head_after: 2409fd1f60d9dd653e1fb4e6077e561679bf9f75
tech-stack:
  added: []
  patterns:
    - Ручная классификация по исходной задаче с автоматической сверкой тождеств
key-files:
  created:
    - .planning/phases/23-razbor-reestra-zapretov/23-BATCH-08.yaml
  modified: []
key-decisions:
  - "Условия анализаторов, матриц, исключений и сравнительных прогонов отнесены к gate-integrity."
  - "16-35#1 отнесён к superseded-text-kept: поправка WR-21 сохраняет прежнюю строку WR-16."
patterns-established:
  - Исторические ограничения и их последующие уточнения читаются по обоим источникам.
requirements-completed: [CENS-01, CENS-03]
coverage:
  - id: D1
    description: Тождества, отпечатки, цитаты и физические ссылки всех 75 карточек
    requirement: CENS-01
    verification:
      - kind: other
        ref: "uv run python scripts/prohibitions_census.py --review 08"
        status: pass
    human_judgment: false
  - id: D2
    description: Обоснованные классы и проверка границы между гейтами и поведением продукта
    requirement: CENS-03
    verification:
      - kind: other
        ref: "uv run python scripts/prohibitions_census.py --review 08 --evidence"
        status: pass
    human_judgment: true
    rationale: Проверка оценивает форму карточки. Область каждого запрета определена чтением исходной задачи и проверок.
duration: 7min
completed: 2026-12-13
status: complete
---

# Phase 23 Plan 08 — Разбор реестра запретов

**Разобраны 75 запретов из 20 архивных планов 16-29…16-48. Карточки связывают гейты приватности и единственного писателя с исходными ограничениями и последующими поправками.**

## Выполнение

- Начало 2026-12-13T18:14:07Z, окончание проверок и коммитов задач 2026-12-13T18:21:19Z.
- Выполнены 2 задачи. Создана одна таблица карточек и эта сводка.
- Прочитаны все 20 исходных планов из архива v2.2. Для 16-30, 16-33, 16-35, 16-40, 16-45 проверены ключи `#0…#2`. Для остальных планов диапазона проверены `#0…#3`. У каждого ключа сохранены полная цитата, отпечаток и точный фрагмент физического плана.

## Accomplishments

| Класс | Строк |
|---|---:|
| `gate-integrity` | 63 |
| `record-immutability` | 7 |
| `self-certification` | 4 |
| `superseded-text-kept` | 1 |

Остальные семь классов имеют по 0 строк. Спорные ключи D-04 и D-05 отсутствуют. Класс `product-invariant` и пары `candidates` не потребовались. По D-08 зафиксировано 0 полных правил, 0 частичных и 0 случаев отсутствующего правила. Эти нули относятся к инвариантам в карточках.

Запреты на исключения `16-29#0`, `16-32#0` и `16-48#0` задают пределы допуска статических гейтов. Сходные по предмету продуктовые тесты фиксируют результат работы журнала или писателя. Счётчики `16-41#2` и `16-48#2` отдельно относятся к количеству находок анализатора.

Для `16-35#1` сохранены оба источника вывода: WR-16 остаётся исторической строкой, а WR-21 в архивном `16-REVIEW-DISPOSITION.md` уточняет случай однословного идентификатора на позиции `SET`. Для `16-39#1` и `16-44#3` сохранены более поздние уточнения о затронутых матрицах и об ожидании `exact 1` для D2. В `16-34#3` исходный предел правки файла читается вместе с разрешением на перенос общей семантики в плане 16-37. Повторяющиеся запреты сохранены под отдельными тождествами.

## Проверки поиска

В исходных планах проверены прямые ссылки на правила и команды. В суите просмотрены определения, подготовка входа и утверждения правил по следующим запросам.

| Запрос и файлы | Наблюдение |
|---|---|
| `rg -n 'PHONE_LOG_EXCEPTIONS\|exception_registry\|live_trees' tests/test_phone_privacy_gate.py` | `test_the_exception_registry_stays_under_its_ceiling` проверяет список относительно текущей константы и отдельно отклоняет синтетическую запись при нуле. Локальный замер списка и константы дал `[]` и `0`. |
| `rg -n 'PHONE_WRITER_EXCEPTIONS\|exception_registry\|no_phone_write_outside' tests/test_application/test_phone_single_writer_gate.py` | `test_the_exception_registry_names_only_the_writer_module` требует единственный модуль, непустую причину и присутствие двух видов сырых находок. Отдельный замер дал шесть находок, пять именованных аргументов и одну запись атрибута. |
| `rg -n 'identification_and_carrier\|grammar_and_carriers\|place_count\|partial_value_place' tests/test_phone_gates_parity.py tests/test_phone_privacy_gate.py tests/test_application/test_phone_single_writer_gate.py` | Проверены тождество импортов и конечный словарь паритета, независимые ожидаемые числа на примерах WR-27 и WR-31 и отдельная строка IN-20. Исторические сравнения с базой и полный набор входов r9diff определены процедурами архивных планов. |
| `rg -n 'structlog_field_is_masked\|stdlib_record.*masked\|manual_number_survives' tests/test_logging_config.py tests/test_application/test_account_phone_writer.py` | Утверждения на исполняемом сценарии проверяют маску и сохранность остальных полей события JSON, а также `PhoneWrite.KEPT` и прежнее значение ручного номера в локальной SQLite. |
| `rg -n 'test_every_statement_digest_matches_the_statement_found_by_identity\|test_reconcile_seed_of_the_registry_is_idempotent_by_identity' tests/test_planning/test_plan_prohibitions_census.py` | Правила сверяют отпечаток по тождеству и дословное воспроизведение реестра при повторном засеве. |

Координаты проверенных определений сверены через `_measured_rules`. Целевой прогон смежных правил, включая оба гейта, паритет, маску JSON и сохранение ручного номера, дал 31 passed. Исторические одноразовые прогоны из архивных планов не требовались для определения класса.

## Приёмка

| Команда или сверка | Итог |
|---|---|
| `uv run python scripts/prohibitions_census.py --review 08` | Код 0. `СВЕРЕНО --review 08: записей 75, спорных 0, с evidence 0`. |
| `uv run python scripts/prohibitions_census.py --review 08 --evidence` | Код 0 при выполнении задачи и повторной приёмке. `СВЕРЕНО --review 08 --evidence: записей 75, спорных 0, с evidence 0`. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_batch` | 2 passed. Проверен отказ с кодом 1 при дубле тождества, изменении отпечатка и недопустимом классе. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k 'cens_batch or cens_evidence or test_every_statement_digest_matches_the_statement_found_by_identity or test_reconcile_seed_of_the_registry_is_idempotent_by_identity'` | 5 passed. |
| Прямое сравнение `census`, `_registry_rows` и `_review_batch` | Все 75 ключей согласованы с реестром. Фаза 10 содержит 321 ключ, пересечение пустое, разность содержит все 75, пропусков и посторонних карточек нет. |
| `gsd_run check evaluation-scope --plan 23-08 --commits-only --raw` | Найдены оба коммита задач на текущей ветке. |

## Task Commits

| Задача | Коммит |
|---|---|
| Прочитать исходные запреты и записать классификацию | `e0c37a39` |
| Снять меру покрытия и проверить границы исходных условий | `2409fd1f` |

## Файлы

- [23-BATCH-08.yaml](./23-BATCH-08.yaml) — полные цитаты, тождества, контекст, классы и обоснования.

## Deviations from Plan

Нет.

## Issues Encountered

Pytest сообщил о существующем предупреждении `passlib` об устаревании `crypt`. Проверки прошли.

## User Setup Required

Дополнительная настройка не требуется.

## Next Phase Readiness

Партия 08 готова к общей сверке 23-12. Решения по классам принимает владелец на контрольной точке фазы.

## Self-Check: PASSED
