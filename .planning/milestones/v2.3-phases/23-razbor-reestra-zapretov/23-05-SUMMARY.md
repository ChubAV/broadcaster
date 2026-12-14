---
phase: 23-razbor-reestra-zapretov
plan: "05"
subsystem: planning
tags: [prohibitions, census, yaml, pytest]
requires:
  - phase: 23-razbor-reestra-zapretov
    provides: Формат карточек и проверки живой переписи и координат правил из 23-01
provides:
  - Ручной разбор 84 запретов планов фаз 11–14 с сохранением исходных тождеств
  - Рекомендации и результаты поиска по 12 спорным строкам
  - Проверяемая мера покрытия 42 строк с прямым или возможным классом product-invariant
affects: [23-12, 23-13, 23-14, 23-16, 23-17]
actuals:
  tokens: 25197
  tasks: 2
  commits: 2
  plan_head_before: 656d0ab24c5f4c0ff352f75358b4b16ca8949a3a
  plan_head_after: 3379efaa0660a0df086ad7b24ca0560f2e0363c5
tech-stack:
  added: []
  patterns:
    - Контекст карточки указывает на физический архивный план, тождество берётся из переписи
    - Мера поведения опирается на конкретные утверждения теста и область его входов
key-files:
  created:
    - .planning/phases/23-razbor-reestra-zapretov/23-BATCH-05.yaml
  modified: []
key-decisions:
  - Двенадцать строк имеют две правдоподобные трактовки, меняющие обязанность доказывать поведение по D-04.
  - Для 11-21#5 не найдено действующее правило, сравнивающее рендер всех четырнадцати форм с исходной разметкой.
patterns-established:
  - Один и тот же тест может поддерживать разные карточки, если в каждой названы конкретные утверждения и границы.
requirements-completed: [CENS-01, CENS-03]
coverage:
  - id: D1
    description: Совпадение всех карточек партии по ключу, отпечатку, цитате и физической ссылке
    requirement: CENS-01
    verification:
      - kind: other
        ref: "uv run python scripts/prohibitions_census.py --review 05"
        status: pass
      - kind: integration
        ref: "tests/test_planning/test_plan_prohibitions_census.py::test_cens_batch"
        status: pass
    human_judgment: false
  - id: D2
    description: Обоснования классов, рекомендации по спорным строкам и мера покрытия
    requirement: CENS-03
    verification:
      - kind: other
        ref: "uv run python scripts/prohibitions_census.py --review 05 --evidence"
        status: pass
      - kind: integration
        ref: "tests/test_planning/test_plan_prohibitions_census.py::test_cens_evidence"
        status: pass
    human_judgment: true
    rationale: Гейт проверяет форму и координаты. Достаточность утверждений для исходного обещания и выбор класса требуют чтения.
duration: 11min
completed: 2026-12-13
status: complete
---

# Phase 23 Plan 05 — Разбор запретов фаз 11–14

**Партия 05 содержит 84 проверенные карточки по формам, изображениям, QR-мастеру и авторизации. Для 42 возможных инвариантов зафиксированы действующие проверки и границы их покрытия.**

## Выполнение

- Начало 2026-12-13T18:10:35Z. Проверки после коммитов задач завершены 2026-12-13T18:21:28Z.
- Выполнены 2 задачи. Карточки сведены в один YAML, результаты исполнения записаны в эту сводку.

## Accomplishments

- Прочитаны цели, действия и проверки 34 исходных планов. Ключи и отпечатки партии совпали с реестром и живой переписью.
- Для 72 однозначных строк указан класс. В 12 спорных карточках сохранены две трактовки, рекомендация и мера покрытия поведения.
- Результаты замера по 42 карточкам включают 9 полных, 32 частичных и 1 отсутствующее правило. Положительные ссылки ведут к 75 различным определениям тестов. Координаты сняты через `_measured_rules`.

| Источники | Планов с ключами | Строк |
|---|---:|---:|
| `11-13…11-21` | 9 | 31 |
| `12-01…12-09`, `12-11…12-13` | 12 | 22 |
| `13-01…13-06` | 6 | 8 |
| `14-01…14-07` | 7 | 23 |

| Класс однозначных строк | Число |
|---|---:|
| `product-invariant` | 30 |
| `gate-integrity` | 17 |
| `work-owned-elsewhere` | 10 |
| `plan-file-scope` | 6 |
| `record-immutability` | 3 |
| `self-certification` | 2 |
| `superseded-text-kept` | 2 |
| `owner-decision-reserved` | 1 |
| `requirement-flag` | 1 |
| `vendored-runtime-and-dependencies` | 0 |
| `live-environment-safety` | 0 |

## Спорные ключи D-04

У каждой строки второй кандидат указан в паре с `product-invariant`. В таблице приведены рекомендации для общей сверки D-05.

| Ключ | Второй кандидат | Рекомендация | Мера |
|---|---|---|---|
| `11-13#0` | `owner-decision-reserved` | `owner-decision-reserved` | Частично |
| `11-14#1` | `work-owned-elsewhere` | `work-owned-elsewhere` | Частично |
| `11-16#2` | `plan-file-scope` | `product-invariant` | Частично |
| `11-17#2` | `plan-file-scope` | `product-invariant` | Частично |
| `11-18#2` | `plan-file-scope` | `product-invariant` | Частично |
| `11-21#1` | `plan-file-scope` | `product-invariant` | Частично |
| `11-21#5` | `plan-file-scope` | `plan-file-scope` | Правила нет |
| `12-02#0` | `owner-decision-reserved` | `owner-decision-reserved` | Частично |
| `13-01#1` | `vendored-runtime-and-dependencies` | `vendored-runtime-and-dependencies` | Частично |
| `14-01#3` | `plan-file-scope` | `plan-file-scope` | Частично |
| `14-02#1` | `plan-file-scope` | `plan-file-scope` | Частично |
| `14-06#1` | `owner-decision-reserved` | `product-invariant` | Частично |

## Task Commits

| Задача | Коммит |
|---|---|
| 1. Прочитать все исходные запреты партии 05 в контексте задач | `aa0f7b38` |
| 2. Снять меру покрытия и подготовить спорные случаи партии 05 | `3379efaa` |

## Files Created/Modified

- `23-BATCH-05.yaml` — цитаты, ссылки на контекст, классы, рекомендации и доказательства.
- `23-05-SUMMARY.md` — результаты задач и проверок для общей сверки.

## Проверки

| Команда или сверка | Итог |
|---|---|
| `uv run python scripts/prohibitions_census.py --review 05` | 0, «СВЕРЕНО --review 05», 84 строки и 12 спорных |
| `uv run python scripts/prohibitions_census.py --review 05 --evidence` | 0, «СВЕРЕНО --review 05 --evidence», 42 карточки с доказательствами. Повторный запуск на закоммиченном YAML совпал |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k 'cens_batch or cens_evidence'` | 3 passed. Проверены отказы при подмене ключа, digest, класса и при неверной форме доказательства |
| `uv run pytest -q -p no:randomly` с адресами правил карточек | 116 passed в первом наборе и 5 passed для трёх добавленных определений. Итоговый набор из 75 ссылок покрыт обоими прогонами |
| Сверка множеств через `_review_batch` и `_batch_id` | 84 ключа партии, 321 ключ фазы 10, пересечение 0. Разность содержит все 84 ключа. Пропущенных и лишних карточек 0 |
| `gsd_run check evaluation-scope --plan 23-05 --commits-only --raw` | Найдены оба коммита задач в этой ветке |
| `git diff --check` | Код 0 |

Ссылки проверены от утверждения теста к цитате. Поиск начинался с имён и файлов исходного плана, затем расширялся на маршрут, действие или наблюдаемый результат в `tests/`. Для частичных правил в карточках указано непокрытое условие. Для `11-21#5` записан отрицательный поиск по рендеру и пробелам макроса.

## Decisions Made

Рекомендации по 12 спорным строкам принадлежат исполнителю. Итоговый класс этих строк определится на общей сверке с владельцем.

## Deviations from Plan

Отступлений от плана нет.

## Issues Encountered

Прогоны выдали предупреждения об устаревших интерфейсах Passlib и Starlette. Все выбранные проверки завершились успешно.

## User Setup Required

Дополнительная настройка не требуется.

## Next Phase Readiness

Карточки готовы для сверки 23-12 и последующего предъявления спорных строк владельцу. Обновление графа выполнит оркестратор на интегрированной ветке.

## Self-Check: PASSED
