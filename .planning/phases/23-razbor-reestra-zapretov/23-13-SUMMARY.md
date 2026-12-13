---
phase: 23-razbor-reestra-zapretov
plan: 13
subsystem: planning
tags: [prohibitions-census, yaml, owner-review]
requires:
  - phase: 23-12
    provides: Сверка 11 партий, состава спорных групп и полноты ответов владельца
provides:
  - Подтверждённый выбор класса по каждой из 72 спорных групп
  - Итоговое распределение 756 записей вне Фазы 10 по 11 классам
affects: [23-14, 23-15, 23-16, 23-17]
actuals:
  tokens: 51297
  tasks: 3
  commits: 2
  plan_head_before: e89d981abba586af786c134147bf0c372cf9d5d6
  plan_head_after: 7fe3dc0441f01526d044a700bc0ba8425d90c6d7
tech-stack:
  added: []
  patterns: [Атрибуция выбора владельца по группам, Побайтовая сверка исходного пакета]
key-files:
  created:
    - .planning/phases/23-razbor-reestra-zapretov/23-DISPUTES.yaml
    - .planning/phases/23-razbor-reestra-zapretov/23-13-SUMMARY.md
  modified: []
key-decisions:
  - "Владелец подтвердил все 72 рекомендации пакета 23-13-v1. Каждая группа содержит дословный ответ и свой выбор из показанной пары."
  - "Разрешения по классам определяются отдельным решением владельца в плане 23-14."
patterns-established:
  - "Общий ответ на именованный пакет сохраняется дословно в каждой затронутой группе. Исходный пакет проверяется по Git-коммиту и SHA-256."
requirements-completed: [CENS-01, CENS-02, CENS-03]
coverage:
  - id: D1
    description: Подборка 23-13-v1 охватывает все спорные ключи и сохраняет ссылки и доказательства
    requirement: CENS-03
    verification:
      - kind: integration
        ref: "uv run python scripts/prohibitions_census.py --review all"
        status: pass
      - kind: integration
        ref: "uv run python scripts/prohibitions_census.py --review cases"
        status: pass
    human_judgment: false
  - id: D2
    description: Все 72 записи ответа воспроизводят подтверждение владельца и рекомендации исходного пакета
    requirement: CENS-02
    verification:
      - kind: other
        ref: "Побайтовая сверка с пакетом 23-13-v1 и проверка 72 блоков answer по дословному ответу владельца"
        status: pass
      - kind: integration
        ref: "uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_disputes"
        status: pass
    human_judgment: false
  - id: D3
    description: Каждая из 756 записей отнесена к одному из 11 классов по своему ключу
    requirement: CENS-01
    verification:
      - kind: integration
        ref: "uv run python scripts/prohibitions_census.py --review resolved"
        status: pass
    human_judgment: false
duration: 4min
completed: 2026-12-13
status: complete
---

# Phase 23 Plan 13 — Решения владельца по спорным строкам

**Владелец подтвердил все 72 рекомендации пакета 23-13-v1. Сверка по исходным ключам дала 756 записей вне Фазы 10 в 11 классах.**

## Performance

- Исходный пакет зафиксирован `2026-12-13T19:28:12Z`.
- Продолжение после ответа заняло 4 минуты, с `2026-12-13T19:35:04Z` до коммита с решениями в `2026-12-13T19:39:05Z`.
- Выполнены 3 задачи. Результат и сводка занимают 2 файла.

## Accomplishments

- [Подборка 23-13-v1](23-DISPUTES.yaml) содержит 72 группы по одному спорному ключу. Сверены состав групп, дословные цитаты, отпечатки, физические ссылки, пары классов и материалы о покрытии.
- Для каждой группы записаны слова владельца, автор, источник, время регистрации ответа и выбранный класс. При удалении только добавленных блоков `answer` файл побайтно совпадает с исходным пакетом.
- После раскрытия ответов подтверждены 72 спорных и 684 однозначных классификации. Среди 36 спорных строк, отнесённых к `product-invariant`, у 2 полное покрытие, у 30 частичное, у 4 зафиксировано отсутствие правила.

## Decisions Made

> Подтверждаю все рекомендации 23-13-v1

- Автор — Владелец проекта.
- Источник — Чат Codex, сообщение владельца с решением по контрольной точке 23-13-v1.
- Оркестратор зарегистрировал ответ в `2026-12-13T19:34:13Z`. Исходное поле `observed_at` перенесено в `groups[].answer.at` по схеме 23-12.
- Исходный пакет сохранён в коммите `721c30aacc20fc1cbbb65a5935b0367affd6e7cb`. SHA-256 исходных байтов — `2336363559db86720d4eef3661b698c97f63a2cf0db8656705d69aefee68c7f8`.
- Область подтверждения — выбор класса для каждой из 72 спорных групп. Разрешения классов составляют отдельный вопрос плана 23-14.

## Task Commits

| Задача | Результат |
|---|---|
| 1. Подготовить подборку | `721c30aacc20fc1cbbb65a5935b0367affd6e7cb` |
| 2. Получить явный выбор | Владелец подтвердил рекомендации для всех групп пакета 23-13-v1 |
| 3. Сохранить ответы и пересчитать классы | `7fe3dc0441f01526d044a700bc0ba8425d90c6d7` |

## Files Created/Modified

- [23-DISPUTES.yaml](23-DISPUTES.yaml) хранит предложенные варианты, доказательства и подтверждённый выбор каждой группы.
- [23-13-SUMMARY.md](23-13-SUMMARY.md) фиксирует источник ответа, сверку и распределение.

## Итоговое распределение

| Класс | Все строки вне Фазы 10 | Из них спорные |
|---|---:|---:|
| `gate-integrity` | 256 | 4 |
| `live-environment-safety` | 10 | 0 |
| `owner-decision-reserved` | 38 | 9 |
| `plan-file-scope` | 52 | 19 |
| `product-invariant` | 236 | 36 |
| `record-immutability` | 39 | 0 |
| `requirement-flag` | 18 | 0 |
| `self-certification` | 30 | 0 |
| `superseded-text-kept` | 18 | 0 |
| `vendored-runtime-and-dependencies` | 19 | 1 |
| `work-owned-elsewhere` | 40 | 3 |
| **Итого** | **756** | **72** |

## Проверки

| Команда или контроль | Результат |
|---|---|
| `uv run python scripts/prohibitions_census.py --review all` | Код 0 и «СВЕРЕНО --review all» до и после записи, 756 записей, 72 спорных. |
| `uv run python scripts/prohibitions_census.py --review cases` | Код 0 и «СВЕРЕНО --review cases» до и после записи, все 72 ключа покрыты ровно один раз. |
| `uv run python scripts/prohibitions_census.py --review resolved` | На исходном пакете ожидаемый код 1 с указанием на отсутствующее `answer`. После записи код 0 и «СВЕРЕНО --review resolved». Вывод совпал с независимой сверкой класса каждого из 756 ключей и содержит 11 чисел. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_disputes` | 1 passed. Проверены пустая подборка, неполные и недопустимые ответы, повтор ключа и объединение с различным поведением или покрытием. |
| SHA-256 исходного YAML и сверка ответов | Контрольная сумма совпала. Все 72 выбора входят в показанные пары и равны соответствующим рекомендациям. Поля автора, источника, времени и цитаты совпали с полученным ответом. |
| `git diff --check` и `gsd_run check evaluation-scope --plan 23-13 --commits-only --raw` | Проверены формат diff и оба коммита задач на текущей ветке. |

## Deviations from Plan

Нет.

## Issues Encountered

Pytest выдал предупреждение зависимости `passlib` об устаревшем модуле `crypt`. Проверка прошла.

## User Setup Required

Дополнительная настройка для локальных проверок не требуется.

## Next Phase Readiness

Распределение и карточки готовы для подготовки предложения по разрешениям классов в плане 23-14.

## Self-Check: PASSED
