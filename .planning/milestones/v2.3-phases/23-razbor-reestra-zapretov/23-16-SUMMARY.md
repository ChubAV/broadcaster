---
phase: 23-razbor-reestra-zapretov
plan: 16
subsystem: planning
tags: [prohibitions-census, yaml, scope-digest, atomic-replace, pytest]
requires:
  - phase: 23-14
    provides: Подтверждённый ответ владельца 23-14-v1 и исключения
  - phase: 23-15
    provides: Проверенные карточки, области, дополнения и воспроизводимый кандидат
provides:
  - Общая проверка класса, области и диспозиции всех запретов
  - Атомарное применение согласованного кандидата и побайтовая сверка
  - Отрицательные контроли нового плана до и после засева и инструкция автору
affects: [23-17, будущие планы с запретами]
actuals:
  tokens: 122748
  tasks: 3
  commits: 6
  plan_head_before: dbc167dede9380df914a00404787f0ba6229c429
  plan_head_after: 123ba741cdb4c5fdf77c699c3555cf1efa2b9401
tech-stack:
  added: []
  patterns: [Сверка отпечатков входов перед атомарной заменой, Общая проверка решений в CLI и pytest]
key-files:
  created:
    - .planning/phases/23-razbor-reestra-zapretov/23-16-SUMMARY.md
  modified:
    - scripts/prohibitions_census.py
    - tests/test_planning/test_plan_prohibitions_census.py
    - .planning/milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml
key-decisions:
  - В область 23 перенесены десять разрешений классов и require-enforcement для product-invariant из ответа 23-14-v1. Разность со снимком пуста.
  - Историческая Фаза 10 сохраняет сильную форму закрытия. Диспозиция unresolved с причиной «правила нет» допускается у product-invariant вне Фазы 10.
patterns-established:
  - Проверка биекции предшествует общей проверке класса, решения области и диспозиции.
  - Разбор будущего плана использует явный ответ по своей области с отпечатком состава.
requirements-completed: [CENS-01, CENS-02, CENS-03, CENS-04]
coverage:
  - id: D1
    description: Общий гейт классификации, диспозиций и исторического закрытия
    requirement: CENS-03
    verification:
      - kind: integration
        ref: "uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_decision_matrix"
        status: pass
      - kind: integration
        ref: "uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k strong_closing_rule"
        status: pass
    human_judgment: false
  - id: D2
    description: Согласованные решения применены и сверены с точным расчётом
    requirement: CENS-02
    verification:
      - kind: integration
        ref: "tests/test_planning/test_plan_prohibitions_census.py#test_cens_apply"
        status: pass
      - kind: integration
        ref: "uv run python scripts/prohibitions_census.py --review applied"
        status: pass
    human_judgment: false
  - id: D3
    description: Все строки живой переписи имеют класс и допустимую диспозицию
    requirement: CENS-01
    verification:
      - kind: integration
        ref: "tests/test_planning/test_plan_prohibitions_census.py#test_cens_live"
        status: pass
      - kind: integration
        ref: "uv run python scripts/prohibitions_census.py --check"
        status: pass
    human_judgment: false
  - id: D4
    description: Новый запрет обнаруживается до засева и после засева с полной биекцией
    requirement: CENS-04
    verification:
      - kind: integration
        ref: "uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_seeded_plan"
        status: pass
      - kind: integration
        ref: "uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k draft_classifier"
        status: pass
    human_judgment: false
duration: 16min
completed: 2026-12-13
status: complete
---

# Phase 23 Plan 16 — Применение решений и проверка всех фаз

**Реестр проверяет решения для всех 1 077 запретов. В область 23 внесены 520 разрешений и 236 результатов проверки покрытия.**

## Performance

- Выполнение с `2026-12-13T21:20:20Z` по `2026-12-13T21:36:28Z`, 16 минут.
- Три задачи и три изменённых файла в шести коммитах RED и GREEN. Сводка зафиксирована отдельно.
- Объём вычислен как число символов итогового `git diff --unified=0` по трём файлам, делённое на четыре с округлением вверх.

## Accomplishments

- `--check` и pytest проверяют каждое тождество после биекции. Класс и диспозиция проверяются отдельно. Форма решения, счётчики и SHA-256 состава проверяются в своей области. Существование названных правил проверяется по AST.
- `--apply-review` повторно рассчитывает кандидат, проверяет сохранность Фазы 10 и повторный засев, сверяет отпечатки входов и заменяет реестр одним вызовом. В тесте ошибка последней строки и изменение файла ответа дали отказ с сохранением байтов реестра. Повторное применение и засев сохранили байты шапки и документа.
- Для будущего плана `--help` описывает порядок от засева до записи ответа, расчёта `scope_digest` и запуска проверок. Контроль прошёл для одного логического тождества и в живом каталоге, и в архиве.
- По [ответу владельца](23-OWNER.yaml) подтверждены все 11 ветвей без исключений. Сверены адресат, дата, основания и счётчики каждого нового решения. [Фиксация дополнений](23-ADDITIONS.yaml) подтверждает нулевой прирост к снимку из 756 тождеств. [Подборка споров](23-DISPUTES.yaml) содержит 72 группы с 72 спорными тождествами. Байты этих трёх файлов совпали с базовым коммитом.

### Распределение области 23

| Класс | Строк | Решение и диспозиции |
| --- | ---: | --- |
| gate-integrity | 256 | permit-class, 256 permitted |
| live-environment-safety | 10 | permit-class, 10 permitted |
| owner-decision-reserved | 38 | permit-class, 38 permitted |
| plan-file-scope | 52 | permit-class, 52 permitted |
| product-invariant | 236 | require-enforcement, 66 enforced, 164 partially-enforced, 6 unresolved |
| record-immutability | 39 | permit-class, 39 permitted |
| requirement-flag | 18 | permit-class, 18 permitted |
| self-certification | 30 | permit-class, 30 permitted |
| superseded-text-kept | 18 | permit-class, 18 permitted |
| vendored-runtime-and-dependencies | 19 | permit-class, 19 permitted |
| work-owned-elsewhere | 40 | permit-class, 40 permitted |

У всех 164 частичных инвариантов сверены ссылка на правило и непокрытая часть. Причина «правила нет» стоит у `09-02#0`, `09-05#1`, `18-01#2`, `20-03#3`, `22-02#0` и `22-02#1`. Отпечаток области 23 — `efab711e0d662e8e9094eb6eaa351ecd0b420910fa89d06bc0e961d81770152d`.

### Сверка исторических значений

| Проверено до и после | Результат |
| --- | --- |
| Строки Фазы 10 | Равны по всем полям, 321 строка |
| Исторические `class_decisions` | Равны по всем полям, 11 решений |
| Исторические `row_decisions` | Равны по всем полям, 2 решения |
| Диспозиции Фазы 10 | 93 enforced, 25 partially-enforced с разрешённым остатком, 203 permitted |
| Диспозиции всех фаз | 159 enforced, 189 partially-enforced, 723 permitted, 6 unresolved |

SHA-256 реестра до применения — `b4f06364df98e29cce393cd668db26c1d5324d3d773abca740627830f1532988`. После применения и повторного засева — `41af6fadd00a4861e8615cc3dbb81425bd17af47e266e3f7b44dbe34f718de7d`.

## Task Commits

| Задача | RED | GREEN |
| --- | --- | --- |
| 1. Проверить окончательные состояния на копиях | `c3e60730c425bf0b15fe2377b074b145a6425695` | `364eefd2b98a63ada211854e845999842c647464` |
| 2. Применить решения и расширить живые проверки | `3e43700bdf157a975e4a42d84950769cf1710349` | `c6a7133cc064f6e4df41174db1e7d41bd14e2f4b` |
| 3. Проверить новый засеянный план и описать порядок действий | `6d80fbf71d957b227a968711348827bca3007a46` | `123ba741cdb4c5fdf77c699c3555cf1efa2b9401` |

### RED

Каждый целевой тест завершился с кодом 1 на утверждении ожидаемого поведения. GSD подтвердил четыре отчёта JUnit вердиктом `RED_EVIDENCE_OK`.

| Команда | Наблюдавшийся отказ |
| --- | --- |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_decision_matrix --junitxml=.gsd/tdd-evidence/23-16/matrix.xml` | Предпросмотр принял историческую диспозицию `unresolved` с причиной «правила нет». Ожидался `CensusError`. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_apply --junitxml=.gsd/tdd-evidence/23-16/apply.xml` | Старое правило отвергло полностью подготовленные строки как «строка не засеяна» и сочло `permit_scope` чужим полем. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_live --junitxml=.gsd/tdd-evidence/23-16/live.xml` | Новый гейт назвал отсутствующую область и засеянные класс и диспозицию реального реестра при успешной сверке биекции. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_seeded_plan --junitxml=.gsd/tdd-evidence/23-16/seeded-plan.xml` | Справка открылась с кодом 0. Утверждение «Новый план» упало из-за отсутствия порядка разбора после засева. |

После добавления справки тот же тест поймал лишние сообщения по уже решённым строкам Фаз 10 и 23 в случае отсутствующей области нового плана. Проверка сохранила общий отказ области, а сообщения о классе и диспозиции стали указывать только на новый долг.

### Проверки приёмки

| Команда | Результат |
| --- | --- |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_decision_matrix` | 1 passed. Проверены допустимые формы, ошибочные поля, отсутствующие решения и конфликт области. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k strong_closing_rule` | 3 passed. Исторический запрет открытой строки, обязательное разрешение остатка и запрет неправомерного разрешения сохранены. |
| `uv run python scripts/prohibitions_census.py --review preview` | Код 0 и «СВЕРЕНО --review preview». |
| `uv run python scripts/prohibitions_census.py --apply-review` | Код 0. Записано 1 077 строк после сверки входов. |
| `uv run python scripts/prohibitions_census.py --seed-registry` | Код 0. «реестр не изменился», сравнение `cmp` прошло. |
| `uv run python scripts/prohibitions_census.py --review applied` | Код 0 и «СВЕРЕНО --review applied». На диске 1 077 строк, дополнений 0. |
| `uv run python scripts/prohibitions_census.py --check` | Код 0 и «реестр: 1077 строк, биекция с переписью — согласие». |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_seeded_plan` | 2 passed. Проверены новая область, архив и порчи строк каждой текущей фазы. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k draft_classifier` | 1 passed. AST-свидетель сохранён. Сквозной тест также подменяет черновые вызовы функцией отказа. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q` | 126 passed. Одно предупреждение Passlib об устаревании `crypt`. |
| `uv run python scripts/prohibitions_census.py --breakdown` | Код 0. 321 строка в области 10 и 756 в области 23. |
| `uv run python scripts/prohibitions_census.py --review all`, `--review approved`, `--review additions` | СВЕРЕНО. 756 карточек, 72 спора, 11 ответов по классам, 0 дополнений. |
| `uv run python -m compileall -q scripts/prohibitions_census.py tests/test_planning/test_plan_prohibitions_census.py` | Код 0. |

Независимые результаты для временного плана `24-01`:

1. До засева код 1 и `запрет без строки реестра: .planning/phases/24-example/24-01-PLAN.md#0`.
2. После засева `rows_declared=1`, `statement_digest=cf13f8e99010`, `_agreement_problems=[]`. Код 1 и два сообщения для этого же тождества — «недопустимый `class` 'unclassified'» и «`disposition` unresolved, `unresolved_reason` None».
3. При согласованной тестовой записи код 0 и «реестр: 1 строк, биекция с переписью — согласие». Отдельные порчи только класса и только диспозиции были отклонены.

## Files Created/Modified

- [prohibitions_census.py](../../../scripts/prohibitions_census.py) проверяет решения и применяет подтверждённый расчёт.
- [test_plan_prohibitions_census.py](../../../tests/test_planning/test_plan_prohibitions_census.py) проверяет гейт на живом реестре и изолированных копиях.
- [15-prohibitions-registry.yaml](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml) содержит итоговые диспозиции и решения обеих областей.

## Decisions Made

Внесён подтверждённый ответ 23-14-v1. Форма `partially-enforced` указывает непокрытую часть, а причина «правила нет» фиксирует отсутствие правила для инварианта вне Фазы 10.

## Deviations from Plan

Отсутствуют. Обновление graphify выполняет оркестратор после интеграции согласно условиям запуска.

## Issues Encountered

При проверке пробные документы требовали канонической сериализации через `seed_registry`. Фикстуры приведены к этому формату, чтобы побайтовое сравнение проверяло засеянную шапку и порядок ключей.

## User Setup Required

Дополнительная настройка не требуется.

## Next Phase Readiness

План 23-17 получает сверенный реестр и 170 строк инвариантов с отсутствующим либо частичным покрытием для подготовки отчёта.

## Self-Check: PASSED

Проверены шесть коммитов задач в текущей ветке, существование артефактов и ограничение диффа файлами плана.
