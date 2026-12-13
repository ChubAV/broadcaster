---
phase: 23-razbor-reestra-zapretov
plan: 17
subsystem: planning
tags: [prohibitions-census, markdown, verifier-handoff, pytest]
requires:
  - phase: 23-14
    provides: Подтверждённый снимок 23-14-v1 и решения по всем 11 классам
  - phase: 23-15
    provides: Карточки поиска проверок и сверка дополнений к снимку
  - phase: 23-16
    provides: Применённый реестр и общий гейт всех фаз
provides:
  - Сверка полного набора находок и ссылок из итоговой верификации
  - Отчёт о 6 отсутствующих и 164 частичных проверках в 22 группах
  - Архивная копия исходного todo с тем же Git blob
affects: [верификация-фазы-23, следующая-веха]
actuals:
  tokens: 81696
  tasks: 3
  commits: 4
  plan_head_before: c48431326f2ddc621e9609a511616ee3f8cd7ec1
  plan_head_after: 6554583150c38f319d7f276ec540b6cdeebe1ea6
tech-stack:
  added: []
  patterns: [Сверка тождеств и ссылок на строки YAML, Проверка передачи по двум сохранённым файлам]
key-files:
  created:
    - .planning/phases/23-razbor-reestra-zapretov/23-GAPS.md
    - .planning/phases/23-razbor-reestra-zapretov/23-17-SUMMARY.md
  modified:
    - scripts/prohibitions_census.py
    - tests/test_planning/test_plan_prohibitions_census.py
    - .planning/todos/completed/classify-420-prohibitions-outside-phase-10.md
key-decisions:
  - Подтверждены ноль дополнений и полное совпадение текущей области со снимком 23-14-v1.
  - Группы упорядочены по последствиям для продукта. Одинаковая отметка серьёзности означает равный приоритет.
  - Сверка действительного отчёта CENS-03 ожидает независимой проверки после волны.
patterns-established:
  - Строка находки связывает полное тождество и digest с конкретными узлами YAML реестра и плана.
  - Проверка передачи принимает промежуточный статус и сверяет буквальное совпадение блока между планом и сводкой.
requirements-completed: [CENS-01, CENS-02, CENS-03, CENS-04]
coverage:
  - id: D1
    description: Точная сверка живой выборки с исходным снимком и карточками
    requirement: CENS-01
    verification:
      - kind: integration
        ref: "uv run python scripts/prohibitions_census.py --review all"
        status: pass
      - kind: integration
        ref: "uv run python scripts/prohibitions_census.py --review additions"
        status: pass
    human_judgment: false
  - id: D2
    description: Сверка реестра с подтверждёнными решениями по 11 классам
    requirement: CENS-02
    verification:
      - kind: integration
        ref: "uv run python scripts/prohibitions_census.py --review applied"
        status: pass
    human_judgment: false
  - id: D3
    description: Отчёт следующей вехи с полным набором находок, доказательствами и объяснением приоритетов
    requirement: CENS-03
    verification:
      - kind: integration
        ref: "uv run python scripts/prohibitions_census.py --review gaps"
        status: pass
    human_judgment: true
    rationale: Сверка проверяет состав, поля и координаты. Тяжесть последствий и качество объяснения порядка требуют оценки исходных сценариев.
  - id: D4
    description: Контракт ссылки, счётчиков, блока передачи и архивного todo на временных файлах
    requirement: CENS-03
    verification:
      - kind: integration
        ref: "tests/test_planning/test_plan_prohibitions_census.py#test_cens_gap_report"
        status: pass
    human_judgment: false
  - id: D5
    description: Единственная неизменная копия завершённого todo и зелёный гейт всех фаз
    requirement: CENS-04
    verification:
      - kind: other
        ref: "Проверка TODO_MOVED из задачи 3, Git blob 618e9761e457c9b066e68f4af3c09bb94962e9c6"
        status: pass
      - kind: integration
        ref: "uv run python scripts/prohibitions_census.py --check"
        status: pass
    human_judgment: false
duration: 10min
completed: 2026-12-13
status: complete
---

# Фаза 23, план 17. Передача находок реестра запретов

**Сверены 170 находок по поведению продукта, добавлена проверка обратной ссылки и перенесён исходный todo с сохранением Git blob.**

## Выполнение

- Начало — `2026-12-13T21:50:08Z`.
- Завершение задач — `2026-12-13T22:00:16Z`.
- Выполнены 3 задачи. Три файла добавлены или изменены, один перенесён.

## Результаты

- В отчёте 22 группы, 170 отдельных тождеств из 99 планов, 170 ссылок на строки реестра, 170 на исходные запреты, 170 на контекст и 511 ссылок на определения тестов. Для каждой частичной меры названы доказанная часть и остаток. Для каждого отсутствующего правила сохранены поиск и его результат. [23-GAPS.md](23-GAPS.md)
- Повторная сверка дала те же 756 ключей вне Фазы 10 при 1 077 строках во всём реестре. Дополнений к ответу `23-14-v1` — 0. Повторный засев сохранил файл побайтно. [23-OWNER.yaml](23-OWNER.yaml) · [23-ADDITIONS.yaml](23-ADDITIONS.yaml)
- Todo перенесён как переименование `R100`. Проверен исходный blob `618e9761e457c9b066e68f4af3c09bb94962e9c6`. [Завершённый todo](../../todos/completed/classify-420-prohibitions-outside-phase-10.md)

### Распределение области 23

| Класс | На момент ответа | После сверки | Итоговые диспозиции |
| --- | ---: | ---: | --- |
| gate-integrity | 256 | 256 | 256 permitted |
| live-environment-safety | 10 | 10 | 10 permitted |
| owner-decision-reserved | 38 | 38 | 38 permitted |
| plan-file-scope | 52 | 52 | 52 permitted |
| product-invariant | 236 | 236 | 66 enforced, 164 partially-enforced, 6 unresolved |
| record-immutability | 39 | 39 | 39 permitted |
| requirement-flag | 18 | 18 | 18 permitted |
| self-certification | 30 | 30 | 30 permitted |
| superseded-text-kept | 18 | 18 | 18 permitted |
| vendored-runtime-and-dependencies | 19 | 19 | 19 permitted |
| work-owned-elsewhere | 40 | 40 | 40 permitted |
| **Всего** | **756** | **756** | **520 permitted, 66 enforced, 164 partially-enforced, 6 unresolved** |

Во всём реестре 723 строки `permitted`, 159 `enforced`, 189 `partially-enforced`, 6 `unresolved`. По всем шести отсутствующим правилам повторён поиск из карточек. Ключи приведены здесь в сокращённом виде, а полный путь и индекс зафиксированы в отчёте: `09-02#0`, `09-05#1`, `18-01#2`, `20-03#3`, `22-02#0`, `22-02#1`. [23-GAPS.md](23-GAPS.md)

## Коммиты задач

| Задача | Коммиты в порядке зависимостей |
| --- | --- |
| 1. Проверить достижимость находок и обратную ссылку | RED `16c89a236d0b690fb2058dbb71478e514c89e5dc`, GREEN `d707825b221b6c19efeba5cc864100ef935f8bc5` |
| 2. Сверить дополнения и составить отчёт | `8d2ecf631cf4069be0ea1fde1e70c32e124aafc5` |
| 3. Перенести исходный todo | `6554583150c38f319d7f276ec540b6cdeebe1ea6` |

### Проверки приёмки

| Команда | Наблюдавшийся результат |
| --- | --- |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_gap_report --junitxml=.gsd/tdd-evidence/23-17/red.xml` | RED, код 1. Целевой тест дошёл до утверждения о пустом корректном отчёте. CLI вернул «ОТКАЗ: неизвестная партия \`gaps\`, допустимы 01…11». GSD подтвердил один целевой отказ JUnit вердиктом `RED_EVIDENCE_OK`. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_gap_report` | GREEN, 1 passed. Проверены пустой и полный наборы, отсутствующий документ, дубли, чужие ключи и координаты, порча доказательств, ссылка в примере и неверные счётчики. Подтверждены отказ при потере блока передачи и при порче или дублировании todo, успешный сценарий с `gaps_found`. |
| `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q` | 127 passed до и после переноса. Одно предупреждение Passlib об устаревании `crypt`. |
| `uv run python scripts/prohibitions_census.py --review all` | Код 0 и «СВЕРЕНО --review all: записей 756, спорных 72». |
| `uv run python scripts/prohibitions_census.py --review additions` | Код 0 и «СВЕРЕНО --review additions: снимок 23-14-v1 — 756, вне Фазы 10 сейчас 756, дополнений 0». |
| `uv run python scripts/prohibitions_census.py --seed-registry` | Код 0 и «реестр не изменился: 1077 строк». |
| `uv run python scripts/prohibitions_census.py --review applied` | Код 0 и «СВЕРЕНО --review applied: строк 1077, вне Фазы 10: 756, снимок: 756, дополнений: 0». |
| `uv run python scripts/prohibitions_census.py --review gaps` | Код 0 и «СВЕРЕНО gaps: Отсутствуют: 6, Частичные: 164» до и после переноса. Дополнительно проверены физические цели ссылок и строки определений тестов. |
| `uv run python scripts/prohibitions_census.py --check` | Код 0 и «реестр: 1077 строк, биекция с переписью — согласие» после подготовки отчёта и после переноса. |
| Проверка переноса из задачи 3 | Код 0, `TODO_MOVED`. Сохранены `id`, `resolves_phase: 23` и полный исходный Git blob. |

## Решения и отклонения

Приоритет групп определён по воздействию на хост, аккаунты, данные и деньги, затем по возможности восстановить пользовательскую операцию. Группы с одинаковой отметкой тяжести имеют равный приоритет. По плану обновление graphify выполняет оркестратор после интеграции.

Отклонений, внешней настройки и незапланированных изменений нет.

## Передача независимому верификатору

**CENS-03 ожидает независимой проверки.** Целевой тест прогнал `final` на временных файлах. Независимый `gsd-verifier` выполняет его на сохранённом отчёте фазы по блоку ниже. В разделе с заголовком `CENS-03` поместить ссылку отдельной строкой и два счётчика отдельными пунктами:

- Отсутствуют: 6
- Частичные: 164

[Находки для следующей вехи](23-GAPS.md)

<!-- CENS-03-POST-WAVE BEGIN -->
## Обязательная проверка CENS-03 перед закрытием фазы (D-07)

<post_wave_gate owner="gsd-verifier" gate="blocking" before="verification.status">
  <inputs>.planning/phases/23-razbor-reestra-zapretov/23-17-PLAN.md, .planning/phases/23-razbor-reestra-zapretov/23-17-SUMMARY.md, .planning/phases/23-razbor-reestra-zapretov/23-GAPS.md, .planning/milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml</inputs>
  <files>.planning/phases/23-razbor-reestra-zapretov/23-VERIFICATION.md</files>
  <trigger>Шаг verifier_dispatch из .codex/gsd-core/workflows/execute-phase/steps/verify-phase-goal.md передаёт gsd-verifier планы и сводки в required_reading. Выполнить при первичной и любой повторной верификации до возврата в execute-phase.</trigger>
  <action>
    1. В реальном 23-VERIFICATION.md сохранить отчёт с промежуточным status: gaps_found и открытым пунктом CENS-03 в gaps до проверки ссылки. Сохранить прочие находки. В разделе CENS-03 записать [Находки для следующей вехи](23-GAPS.md) и точные количества отсутствующих и частичных проверок. Использовать covered_files и covered_digest из штатной verification.fingerprint. До успешной проверки не записывать passed даже временно, поскольку при повторном входе такой отчёт допускает прямой переход к update_roadmap.
    2. Сразу после сохранения запустить из корня проекта следующую команду на настоящих файлах. Тестовый каталог и показанный в SUMMARY пример запуска не служат свидетельством.
  </action>
  <verify>
    <automated>uv run python scripts/prohibitions_census.py --review final</automated>
    <fails_when>Ненулевой код выхода, отсутствие строки СВЕРЕНО final либо отсутствие фактического запуска после сохранения отчёта.</fails_when>
    [VALIDATED: bash -n exit 0]
  </verify>
  <on_failure>Сохранить gaps_found и описать в gaps конкретный незакрытый пункт CENS-03, команду, код и вывод либо причину отсутствия запуска. При прерывании сохранённый промежуточный статус также удерживает фазу открытой. После исправления данных или отчёта повторить проверку с шага 1.</on_failure>
  <on_success>Записать в CENS-03 команду, время, код 0 и фактическую строку СВЕРЕНО final. Сохраняя промежуточный статус, повторить команду на итоговом тексте после добавления свидетельства. При сбое применить on_failure. Любая дальнейшая правка тела, ссылки, сводки или входных данных требует повторной проверки с шага 1. После подтверждения снять только этот пункт gaps и обновить только итоговые метаданные. Выставить passed лишь при отсутствии остальных препятствий по правилам gsd-verifier. Иначе оставить положенный gaps_found или human_needed. Сохранить актуальный штатный отпечаток.</on_success>
  <resume-signal>После самопроверки отчёта через verification.status вернуть оркестратору команду и фактический результат. Штатный повторный вызов verification.status после возврата верификатора допускает update_roadmap только при свежем passed. При другом результате фазу не закрывать.</resume-signal>
</post_wave_gate>
<!-- CENS-03-POST-WAVE END -->

## Self-Check: PASSED

Проверены четыре коммита задач в этой ветке, порядок RED → GREEN, наличие файлов, ограничение диффа и побайтовое совпадение блока передачи с планом.
