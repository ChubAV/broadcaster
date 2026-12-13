---
phase: "23"
slug: "razbor-reestra-zapretov"
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-13"
---

# Фаза 23. Проверка покрытия тестами

Карта восстановлена по 17 планам и сводкам исполнения. Она связывает 40 задач и 71 объявленную автоматическую проверку с четырьмя требованиями. В сводках сохранены результаты команд, отрицательных контролей и решений владельца.

## Инфраструктура тестов

| Параметр | Значение |
|---|---|
| Среда | Python 3.12, pytest и uv |
| Настройки и фикстуры | `pyproject.toml`, `tests/conftest.py` |
| Быстрая проверка | `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q` |
| Полный набор | `uv run --locked --with pytest-xdist pytest -n 4 tests/ -q` |

## Проверки после волн

| Волна | Прошли | Пропущены | Время, с |
|---:|---:|---:|---:|
| 1 | 6608 | 2 | 643.98 |
| 2 | 6608 | 2 | 648.29 |
| 3 | 6611 | 2 | 802.51 |
| 4 | 6611 | 2 | 646.32 |
| 5 | 6611 | 2 | 640.23 |
| 6 | 6614 | 2 | 660.98 |
| 7 | 6619 | 2 | 650.14 |
| 8 | 6620 | 2 | 656.72 |

## Проверки после ревью

| Проверка | Результат |
|---|---|
| Модуль переписи после исправлений | 130 прошли |
| Коллекция pytest | Собираются все 490 уникальных ссылок на правила Фазы 23 |
| TDD-отсечки | Пять планов, ноль нарушений |
| Первый полный прогон | 6 622 прошли, два пропущены, один отказ из-за преждевременной отметки CENS-01…04. Коммит `b64f9be5` вернул статус `Pending` до верификации. |
| Проверка соответствия статусов отчётам | 20 прошли после исправления |
| Повторный полный прогон | 6 623 прошли, два пропущены, 632,30 с |

## Проверки по задачам

| Задача | Сводка | Волна | Требования плана | Ссылки на угрозы | Проверяемый результат | Метод | Команды плана | Результат |
|---|---|---:|---|---|---|---|---|---|
| 23-01-01 | [23-01](23-01-SUMMARY.md) | 1 | CENS-01, CENS-03, CENS-04 | T-23-01, T-23-02, T-23-SC | Проверить живую биекцию от исходного плана до строки реестра и обнаруживать изменение текста | pytest и CLI | `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_agreement`<br>`uv run python scripts/prohibitions_census.py --check`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q` | Подтверждено |
| 23-01-02 | [23-01](23-01-SUMMARY.md) | 1 | CENS-01, CENS-03, CENS-04 | T-23-01, T-23-02, T-23-SC | Проверять ручной выбор класса отдельно для каждой непересекающейся партии | pytest и CLI | `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_batch`<br>`uv run python scripts/prohibitions_census.py --review 01` | Подтверждено |
| 23-01-03 | [23-01](23-01-SUMMARY.md) | 1 | CENS-01, CENS-03, CENS-04 | T-23-01, T-23-02, T-23-SC | Проверить доказательства для каждого кандидата на инвариант | pytest и CLI | `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_evidence`<br>`uv run python scripts/prohibitions_census.py --review 01 --evidence`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q` | Подтверждено |
| 23-02-01 | [23-02](23-02-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-03, T-23-SC | Прочитать все исходные запреты партии 02 в контексте задач | CLI | `uv run python scripts/prohibitions_census.py --review 02` | Подтверждено |
| 23-02-02 | [23-02](23-02-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-03, T-23-SC | Снять меру покрытия и подготовить спорные случаи партии 02 | CLI | `uv run python scripts/prohibitions_census.py --review 02 --evidence` | Подтверждено |
| 23-03-01 | [23-03](23-03-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-04, T-23-SC | Прочитать все исходные запреты партии 03 в контексте задач | CLI | `uv run python scripts/prohibitions_census.py --review 03` | Подтверждено |
| 23-03-02 | [23-03](23-03-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-04, T-23-SC | Снять меру покрытия и подготовить спорные случаи партии 03 | CLI | `uv run python scripts/prohibitions_census.py --review 03 --evidence` | Подтверждено |
| 23-04-01 | [23-04](23-04-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-05, T-23-SC | Прочитать все исходные запреты партии 04 в контексте задач | CLI | `uv run python scripts/prohibitions_census.py --review 04` | Подтверждено |
| 23-04-02 | [23-04](23-04-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-05, T-23-SC | Снять меру покрытия и подготовить спорные случаи партии 04 | CLI | `uv run python scripts/prohibitions_census.py --review 04 --evidence` | Подтверждено |
| 23-05-01 | [23-05](23-05-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-06, T-23-SC | Прочитать все исходные запреты партии 05 в контексте задач | CLI | `uv run python scripts/prohibitions_census.py --review 05` | Подтверждено |
| 23-05-02 | [23-05](23-05-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-06, T-23-SC | Снять меру покрытия и подготовить спорные случаи партии 05 | CLI | `uv run python scripts/prohibitions_census.py --review 05 --evidence` | Подтверждено |
| 23-06-01 | [23-06](23-06-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-07, T-23-SC | Прочитать все исходные запреты партии 06 в контексте задач | CLI | `uv run python scripts/prohibitions_census.py --review 06` | Подтверждено |
| 23-06-02 | [23-06](23-06-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-07, T-23-SC | Снять меру покрытия и подготовить спорные случаи партии 06 | CLI | `uv run python scripts/prohibitions_census.py --review 06 --evidence` | Подтверждено |
| 23-07-01 | [23-07](23-07-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-08, T-23-SC | Прочитать все исходные запреты партии 07 в контексте задач | CLI | `uv run python scripts/prohibitions_census.py --review 07` | Подтверждено |
| 23-07-02 | [23-07](23-07-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-08, T-23-SC | Снять меру покрытия и подготовить спорные случаи партии 07 | CLI | `uv run python scripts/prohibitions_census.py --review 07 --evidence` | Подтверждено |
| 23-08-01 | [23-08](23-08-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-09, T-23-SC | Прочитать все исходные запреты партии 08 в контексте задач | CLI | `uv run python scripts/prohibitions_census.py --review 08` | Подтверждено |
| 23-08-02 | [23-08](23-08-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-09, T-23-SC | Снять меру покрытия и подготовить спорные случаи партии 08 | CLI | `uv run python scripts/prohibitions_census.py --review 08 --evidence` | Подтверждено |
| 23-09-01 | [23-09](23-09-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-10, T-23-SC | Прочитать все исходные запреты партии 09 в контексте задач | CLI | `uv run python scripts/prohibitions_census.py --review 09` | Подтверждено |
| 23-09-02 | [23-09](23-09-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-10, T-23-SC | Снять меру покрытия и подготовить спорные случаи партии 09 | CLI | `uv run python scripts/prohibitions_census.py --review 09 --evidence` | Подтверждено |
| 23-10-01 | [23-10](23-10-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-11, T-23-SC | Прочитать все исходные запреты партии 10 в контексте задач | CLI | `uv run python scripts/prohibitions_census.py --review 10` | Подтверждено |
| 23-10-02 | [23-10](23-10-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-11, T-23-SC | Снять меру покрытия и подготовить спорные случаи партии 10 | CLI | `uv run python scripts/prohibitions_census.py --review 10 --evidence` | Подтверждено |
| 23-11-01 | [23-11](23-11-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-12, T-23-SC | Прочитать все исходные запреты партии 11 в контексте задач | CLI | `uv run python scripts/prohibitions_census.py --review 11` | Подтверждено |
| 23-11-02 | [23-11](23-11-SUMMARY.md) | 2 | CENS-01, CENS-03 | T-23-12, T-23-SC | Снять меру покрытия и подготовить спорные случаи партии 11 | CLI | `uv run python scripts/prohibitions_census.py --review 11 --evidence` | Подтверждено |
| 23-12-01 | [23-12](23-12-SUMMARY.md) | 3 | CENS-01, CENS-02, CENS-03 | T-23-13, T-23-14, T-23-SC | Проверить полноту общей выборки и допустимость объединения спорных строк | pytest и CLI | `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_union`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_disputes`<br>`uv run python scripts/prohibitions_census.py --review all` | Подтверждено |
| 23-12-02 | [23-12](23-12-SUMMARY.md) | 3 | CENS-01, CENS-02, CENS-03 | T-23-13, T-23-14, T-23-SC | Развести показанные предложения и фактически полученные решения по классам | pytest и CLI | `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_owner`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q` | Подтверждено |
| 23-13-01 | [23-13](23-13-SUMMARY.md) | 4 | CENS-01, CENS-02, CENS-03 | T-23-15, T-23-16, T-23-SC | Собрать один перечень спорных случаев до сводки | CLI | `uv run python scripts/prohibitions_census.py --review all`<br>`uv run python scripts/prohibitions_census.py --review cases` | Подтверждено |
| 23-13-02 | [23-13](23-13-SUMMARY.md) | 4 | CENS-01, CENS-02, CENS-03 | T-23-15, T-23-16, T-23-SC | При непустой подборке получить выбор владельца по каждому спору | Проверка и ответ владельца | `uv run python scripts/prohibitions_census.py --review cases` | Подтверждено |
| 23-13-03 | [23-13](23-13-SUMMARY.md) | 4 | CENS-01, CENS-02, CENS-03 | T-23-15, T-23-16, T-23-SC | Сохранить ответы и пересчитать классы по отдельным строкам | pytest и CLI | `uv run python scripts/prohibitions_census.py --review resolved`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_disputes` | Подтверждено |
| 23-14-01 | [23-14](23-14-SUMMARY.md) | 5 | CENS-01, CENS-02, CENS-03 | T-23-17, T-23-18, T-23-SC | Построить окончательную сводку и зафиксировать версию предложения | pytest и CLI | `uv run python scripts/prohibitions_census.py --review resolved`<br>`uv run python scripts/prohibitions_census.py --review offer`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_owner` | Подтверждено |
| 23-14-02 | [23-14](23-14-SUMMARY.md) | 5 | CENS-01, CENS-02, CENS-03 | T-23-17, T-23-18, T-23-SC | Получить явный ответ по представленным классам и разрешить исключения до записи | Проверка и ответ владельца | `uv run python scripts/prohibitions_census.py --review offer`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_owner` | Подтверждено |
| 23-14-03 | [23-14](23-14-SUMMARY.md) | 5 | CENS-01, CENS-02, CENS-03 | T-23-17, T-23-18, T-23-SC | Сохранить ответ отдельно от предложений и проверить соответствие исключений | pytest и CLI | `uv run python scripts/prohibitions_census.py --review approved`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_owner` | Подтверждено |
| 23-15-01 | [23-15](23-15-SUMMARY.md) | 6 | CENS-01, CENS-02, CENS-03, CENS-04 | T-23-19, T-23-20, T-23-SC | Отдельно рассмотреть появившиеся после ответа запреты и проверить точную разность | pytest и CLI | `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_additions`<br>`uv run python scripts/prohibitions_census.py --review additions` | Подтверждено |
| 23-15-02 | [23-15](23-15-SUMMARY.md) | 6 | CENS-01, CENS-02, CENS-03, CENS-04 | T-23-19, T-23-20, T-23-SC | Разделить исторические и новые ответы по классу и области | pytest и CLI | `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_scopes`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q` | Подтверждено |
| 23-15-03 | [23-15](23-15-SUMMARY.md) | 6 | CENS-01, CENS-02, CENS-03, CENS-04 | T-23-19, T-23-20, T-23-SC | Собрать полный кандидат реестра с проверенной диспозицией для каждого ключа | pytest и CLI | `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_preview`<br>`uv run python scripts/prohibitions_census.py --review preview`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q` | Подтверждено |
| 23-16-01 | [23-16](23-16-SUMMARY.md) | 7 | CENS-01, CENS-02, CENS-03, CENS-04 | T-23-21, T-23-22, T-23-SC | Проверить окончательные состояния на копиях, включая независимые отрицания | pytest и CLI | `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_decision_matrix`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k strong_closing_rule`<br>`uv run python scripts/prohibitions_census.py --review preview` | Подтверждено |
| 23-16-02 | [23-16](23-16-SUMMARY.md) | 7 | CENS-01, CENS-02, CENS-03, CENS-04 | T-23-21, T-23-22, T-23-SC | Атомарно применить согласованные результаты и одновременно расширить живые проверки | pytest и CLI | `uv run python scripts/prohibitions_census.py --review applied`<br>`uv run python scripts/prohibitions_census.py --check`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q` | Подтверждено |
| 23-16-03 | [23-16](23-16-SUMMARY.md) | 7 | CENS-01, CENS-02, CENS-03, CENS-04 | T-23-21, T-23-22, T-23-SC | Доказать отказ для нового засеянного плана при полной биекции и закрепить порядок будущего засева | pytest и CLI | `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_seeded_plan`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k draft_classifier`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q`<br>`uv run python scripts/prohibitions_census.py --check` | Подтверждено |
| 23-17-01 | [23-17](23-17-SUMMARY.md) | 8 | CENS-01, CENS-02, CENS-03, CENS-04 | T-23-23, T-23-24, T-23-SC | Проверить достижимость каждой находки и действительность ссылки из верификации | pytest и CLI | `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q -k cens_gap_report`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q` | Подтверждено |
| 23-17-02 | [23-17](23-17-SUMMARY.md) | 8 | CENS-01, CENS-02, CENS-03, CENS-04 | T-23-23, T-23-24, T-23-SC | Сверить последние дополнения и составить список по последствиям для продукта | CLI | `uv run python scripts/prohibitions_census.py --review applied`<br>`uv run python scripts/prohibitions_census.py --review gaps`<br>`uv run python scripts/prohibitions_census.py --check` | Подтверждено |
| 23-17-03 | [23-17](23-17-SUMMARY.md) | 8 | CENS-01, CENS-02, CENS-03, CENS-04 | T-23-23, T-23-24, T-23-SC | Переместить исходный todo и передать верификатору обязательную обратную ссылку | pytest и CLI | `uv run python -c 'from pathlib import Path; import hashlib; old=Path(".planning/todos/pending/classify-420-prohibitions-outside-phase-10.md"); new=Path(".planning/todos/completed/classify-420-prohibitions-outside-phase-10.md"); b=new.read_bytes(); assert not old.exists() and hashlib.sha1(b"blob "+str(len(b)).encode()+bytes([0])+b).hexdigest()=="618e9761e457c9b066e68f4af3c09bb94962e9c6"; print("TODO_MOVED")'`<br>`uv run python scripts/prohibitions_census.py --review gaps`<br>`uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q`<br>`uv run python scripts/prohibitions_census.py --check` | Подтверждено |

## Действия владельца

| Проверка | Требования | Запись |
|---|---|---|
| Выбор для 72 спорных групп | CENS-01, CENS-03 | [Подтверждённые решения 23-13-v1](23-DISPUTES.yaml) |
| Решение для 11 классов | CENS-02, CENS-03 | [Подтверждённые решения 23-14-v1](23-OWNER.yaml) |

Для итоговой связки `23-VERIFICATION.md` → `23-GAPS.md` предусмотрена отдельная проверка `--review final` по сохранённому отчёту независимого верификатора. Автоматический тест уже проверяет корректную ссылку и отказы на копиях.

## Итог

У каждой задачи есть автоматическая проверка. Для приёмки применена существующая инфраструктура, дополнительная подготовительная волна не потребовалась. По всем четырём требованиям есть тесты и ссылки на результаты. Частичное или отсутствующее покрытие **продуктового поведения** отражено в [отчёте о пробелах](23-GAPS.md).
