---
phase: 23-razbor-reestra-zapretov
plan: "01"
subsystem: planning
tags: [prohibitions, census, yaml, pytest]
requires:
  - phase: 15-uprochnenie-i-svodnyy-obhod-47-form
    provides: Реестр, словарь классов и проверка ссылок на правила
  - phase: 22-nadezhnost-oplaty-i-servera
    provides: Засеянные строки планов фаз 21 и 22
provides:
  - Согласие исходных данных реестра с живой переписью
  - Распределение по проверяемым партиям и карточка 23-01#0
  - Проверка формы доказательства и координат правил
affects: [23-02–23-11, 23-12, 23-16]
actuals:
  tokens: 8114
  tasks: 3
  commits: 6
  plan_head_before: 5b95f1ae8d5adc6a33f09ca2e667cd4b0df13454
  plan_head_after: 22f159b196caacea64367d21b7e6594a9f47de49
tech-stack:
  added: []
  patterns:
    - Проверка карточек по живому множеству ключей и справочнику классов
    - Сверка координат правил по AST
key-files:
  created:
    - .planning/phases/23-razbor-reestra-zapretov/23-BATCH-01.yaml
  modified:
    - scripts/prohibitions_census.py
    - tests/test_planning/test_plan_prohibitions_census.py
key-decisions:
  - "23-01#0 отнесён к gate-integrity по смыслу двух ограничений разбора."
  - "Физическая ссылка в context принимает номер строки, диапазон или точное имя раздела либо задачи."
patterns-established:
  - Карточки используют логические тождества и физические ссылки на исходные планы.
  - Для спорной строки результат поиска обязателен при проверке с --evidence.
requirements-completed: [CENS-01, CENS-03, CENS-04]
coverage:
  - id: D1
    description: Согласие переписи и реестра с контролем изменений исходных полей
    requirement: CENS-04
    verification:
      - kind: integration
        ref: "uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_agreement"
        status: pass
      - kind: other
        ref: "uv run python scripts/prohibitions_census.py --check"
        status: pass
    human_judgment: false
  - id: D2
    description: Полнота партий и ручной выбор класса для 23-01#0
    requirement: CENS-01
    verification:
      - kind: integration
        ref: "uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_batch"
        status: pass
      - kind: other
        ref: "uv run python scripts/prohibitions_census.py --review 01"
        status: pass
    human_judgment: true
    rationale: Обоснованность класса оценивается по цитате и задаче исходного плана.
  - id: D3
    description: Форма полного, частичного и отсутствующего покрытия в карточках
    requirement: CENS-03
    verification:
      - kind: integration
        ref: "uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_evidence"
        status: pass
      - kind: other
        ref: "uv run python scripts/prohibitions_census.py --review 01 --evidence"
        status: pass
    human_judgment: false
duration: 9min
completed: 2026-12-13
status: complete
---

# Phase 23 Plan 01: Разбор реестра запретов — Summary

**Перепись сверяет исходные поля всех 1077 строк реестра, а первая карточка проходит проверку класса, точной цитаты и формы доказательств.**

## Выполнение

- Начало 2026-12-13T17:23:48Z, завершение проверок и коммитов задач 2026-12-13T17:33:17Z.
- Выполнено 3 задачи. Изменены 3 файла.

## Accomplishments

- Проверка биекции сравнивает тождества, число строк, фазу, наличие и значение `verification` и `declared_rule`, а также отпечаток текста. Синтетический перенос в архив сохранил ключ, дублирование плана вызвало отказ.
- Разбиение 01…11 покрывает все 756 ключей вне фазы 10 ровно по одному разу. Размеры партий в порядке номеров: 1, 87, 68, 90, 84, 91, 71, 75, 78, 54, 57.
- Сличены полная цитата и действие задачи 2 для `23-01#0` с отпечатком `6b462cfdb9c8`. Класс `gate-integrity` отражает оба ограничения исходного плана: исполнитель читает формулировку и сохраняет все тождества при сверке.
- Проверка доказательств различает три диспозиции и сверяет упорядоченные координаты с определениями тестов. В партии 01 одна карточка, ноль спорных случаев и ноль карточек, требующих доказательств поведения.

## Task Commits

| Задача | RED | GREEN |
|---|---|---|
| 1. Согласие реестра с исходными запретами | `f29295ad` | `9082a45a` |
| 2. Проверка карточек партий | `0c8e2de6` | `ed513ee8` |
| 3. Проверка доказательств | `a97066eb` | `22f159b1` |

## Проверки

Каждый RED выполнен командой `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_<имя> --junitxml=.gsd/tdd-evidence/23-01/<имя>.xml`. Все три отчёта получили `RED_EVIDENCE_OK`.

| Имя | Содержательный отказ |
|---|---|
| `agreement` | После правки текста и повторного засева `--check` вернул 0 вместо 1 при прежнем ключе и отпечатке. |
| `batch` | Корректная двухстрочная партия была подготовлена и команда завершилась кодом 2 на проверке ожидаемого успешного `--review 01`. |
| `evidence` | Карточка с двумя существующими синтетическими правилами и их координатами была подготовлена. Тест получил код 2 для `--evidence` вместо ожидаемого 0. |

| Команда | Итог |
|---|---|
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_agreement` | 2 passed |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_batch` | 2 passed |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_evidence` | 1 passed |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q` | 115 passed |
| `uv run python scripts/prohibitions_census.py --check` | 0, «биекция с переписью — согласие» |
| `uv run python scripts/prohibitions_census.py --review 01` | 0, СВЕРЕНО, 1 запись класса `gate-integrity` |
| `uv run python scripts/prohibitions_census.py --review 01 --evidence` | 0, СВЕРЕНО, записей 1, спорных 0, с evidence 0 |
| `uv run python scripts/prohibitions_census.py --seed-registry` | Оба запуска вернули 0. Сравнение YAML и байтов с исходным коммитом подтвердило 1077 → 1077 строк, включая 321 строку фазы 10 и 20 уже засеянных строк фазы 23. Совпали все старые строки, 11 `class_decisions` и 2 `row_decisions`. |
| `uv run python scripts/prohibitions_census.py --breakdown` | Фазы 07–15: 31, 24, 153, 321, 68, 22, 8, 23, 91. Фазы 16–23: 193, 19, 12, 28, 26, 15, 23, 20. Итого 1077. |

## Deviations from Plan

Нет. Реестр в исходном коммите уже содержал все строки живой переписи. Оба засева дали побайтово тот же документ.

## Issues Encountered

При подготовке первого контроля потребовалось создать каталог временного реестра. Повторный запуск достиг целевого утверждения об отпечатке, и именно этот отчёт прошёл проверку RED.

## User Setup Required

Настройка окружения пользователем не требуется.

## Next Phase Readiness

Партии 02…11 могут пройти проверку по формату первой карточки. Решения по классам остаются за владельцем на контрольной точке фазы 23. При интеграции 23-16 положительному примеру `test_cens_agreement` потребуется законная диспозиция для нового гейта. Обновление графа выполнит оркестратор на интегрированной ветке.

## Self-Check: PASSED
