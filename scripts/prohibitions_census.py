"""Перепись запретов планов вехи — ЧЕЛОВЕЧЕСКАЯ половина прибора.

Прибор один, половин две. Эта печатает перепись глазам человека и засевает скелет реестра;
принуждающая половина — `tests/test_planning/test_plan_prohibitions_census.py` — входит в
`just test` и импортирует РАЗБОРЩИК ОТСЮДА, а не держит второй. Обоснования, летописи чисел и
абзац «ЧЕГО ЭТОТ ФАЙЛ НЕ УТВЕРЖДАЕТ» живут в докстринге модуля теста: одно место одной
летописи.

ВСЕЛЕННАЯ — шапки файлов `.planning/phases/*/[0-9]*-PLAN.md`, текст между первой и второй
строкой-ограждением `---`, разобранный `yaml.safe_load`. ПЕРЕПИСЬ — элементы БЛОКА
`must_haves.prohibitions`; ключевание ПО БЛОКУ, а не по строке, поэтому порядок ключей элемента
на счёт не влияет (летопись D-01 — в модуле теста). ТОЖДЕСТВО — путь файла плана плюс
порядковый индекс элемента внутри блока; ключ по тексту формулировки не применяется нигде.

Все функции переписи — ЧИСТЫЕ функции от поданного отображения «путь → текст»: модульного
изменяемого состояния прибор не держит, поэтому ни порядок сбора pytest, ни параллельный
прогон его вердикт изменить не могут, а контроль может подать изменённую копию словаря.

НОВЫЙ ПЛАН. Запустите `--seed-registry` после добавления плана. `--check` отклоняет новые
засеянные строки до разбора. Прочтите запреты в контексте плана и запишите класс, явный
ответ владельца по своей области и диспозицию каждой строки. В `class_decisions` укажите
`scope_id`, отсортированные `scope_phases`, `scope_digest`, числа по классам, владельца,
дату и основание. Для отпечатка передайте в `_decision_digest(rows)` все строки области
с ключами `plan`, `index`, `statement_digest` и `class`. D-03 переносит подтверждённое решение
лишь на однозначные дополнения к согласованной области Фазы 23. Для новой области нужен свой
ответ. Перед приёмкой запустите `--check` и весь модуль `test_plan_prohibitions_census.py`.

Режимы:
  --check           сверка переписи с реестром, класса, области и диспозиции каждой строки.
                    Нарушение даёт код 1; число строк и решения печатаются для сверки.
  --list [--phase N] [--class NAME]
                    перечень записей глазам человека: тождество, фаза, `verification`, класс и
                    диспозиция из реестра, первые ~100 символов формулировки; `--class` —
                    перечень одного класса предмета
  --breakdown       разбивка по фазам, по значениям `verification`, по диспозициям и по КЛАССАМ
                    реестра, по областям и ветвям ответа владельца. Отдельно — историческая
                    группа Фазы 10 с `verification: test`.
  --draft-classes   ЧЕРНОВАЯ разбивка области решений по классам ключевыми словами: по каждому
                    запрету печатаются ВСЕ классы-кандидаты, а не первый, рядом — класс,
                    записанный в реестр. ⚠️ Режим — для человека и для улики в сводке; гейт
                    его НЕ ЗОВЁТ: класс есть записанное поле, а не вывод в момент прогона
  --reconcile       таблица сличения: разбор по блоку, наивная сеть по строке над вехой и
                    четыре исторические сети над планами Фазы 10 — каждая со СЛАГАЕМЫМИ
                    своего расхождения с переписью, а не только с разностью; веха — тремя
                    множествами: без планов Фазы 15, ФИКСИРОВАННЫЙ НАБОР (`through_fixed_set`,
                    по план 15-14 включительно — предмет чисел с именем Фазы 15) и целиком
  --seed-registry   засев скелета реестра; идемпотентен по тождествам — уже записанные поля
                    строк не двигаются, новые строки получают засеянные значения; блок ответа
                    владельца по классам (`class_decisions`) переносится как есть, не пишется
  --apply-review    атомарно применить подтверждённый разбор Фазы 23
  --review applied  сверить записанный реестр с повторным расчётом
  --record ТОЖДЕСТВО --disposition D --rule tests/…::имя [--rule …] [--coverage-note ТЕКСТ]
           [--permit-uncovered]
                    запись МЕРЫ ПОКРЫТИЯ одной строки области решений (план 15-22): диспозиция
                    `enforced` / `partially-enforced`, имена правил и их координаты через
                    `RULE_SEPARATOR`, непокрытая часть у частичной; `--permit-uncovered` — её
                    разрешение классом строки (`permit_scope_uncovered`), только у частичной
                    строки класса с ветвью `permit-class`. Каждое правило ищется
                    разбором `ast` в файле своей ссылки; всё, чего записывать нельзя, — отказ
                    `CensusError` по имени, и реестр тогда не пишется вовсе. ⚠️ Режим пишет
                    ТОЛЬКО меру покрытия: класса, разрешения владельца и вердикта он не пишет
                    (снимает лишь поля, которые запись меры делает ложными, — причину
                    «неразобрано» и область разрешения строки)
           [--superseded-by ПРЕЕМНИК …]
                    (план 15-32) поле строки `superseded_by`: чем замещена формулировка —
                    тождества переписи (`10-52-PLAN.md#0`) и/или номера планов (`11-02`)
                    через `RULE_SEPARATOR`. Каждое тождество обязано найтись в переписи,
                    каждый номер — файлом плана. Ставится только по ответу владельца
                    «принуждение преемника» (ветвь (а) чекпойнта 15-32)
  --record ТОЖДЕСТВО --disposition permitted
                    (план 15-32) РАЗРЕШЕНИЕ СТРОКИ: `permitted` с `permit_scope` = тождество
                    строки. Пишется только при записи блока `row_decisions` (ответ владельца,
                    ветвь `permit-row`) с той же областью и никогда — строке с
                    `verification: test` (D-05). Блок пишет ответ владельца, а не режим

Зависимость: PyYAML приходит транзитивно (`uvicorn[standard]`), объявленной не является; риск
назван в модуле теста. Решение оставить её транзитивной записано в журнале решений
(`.planning/STATE.md`, раздел `### Decisions`, 2026-09-25, план 15-15, находка IN-06); этот
модуль — один из прямых импортёров, объявленных перечнем `YAML_DIRECT_IMPORTERS` модуля теста.
"""

from __future__ import annotations

import argparse
import ast
import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Mapping

import yaml

TREE_ROOT = Path(__file__).resolve().parents[1]
PLAN_GLOB = ".planning/phases/*/[0-9]*-PLAN.md"
# ПЕРЕЕЗД В АРХИВ (закрытие вехи v2.1, 2026-10-08). Каталоги фаз 7…15 перенесены в
# `.planning/milestones/v2.1-phases/`. Вселенная — объединение живого каталога и архива вехи;
# тождество плана остаётся путём, под которым план исполнялся (`.planning/phases/<каталог>/…`),
# поэтому 741 строка реестра не переписывается. Один каталог в обоих местах — `CensusError`.
# ВТОРОЙ ПЕРЕЕЗД (закрытие вехи v2.2, 2026-11-24): фазы 16…20 ушли в `v2.2-phases/`. Вселенная —
# живой каталог плюс архивы ВСЕХ вех из `ARCHIVED_PHASES_DIRS`; следующее закрытие дописывает
# свой каталог сюда. `ARCHIVED_PHASES_DIR` остаётся адресом архива, где живёт сам реестр.
ARCHIVED_PHASES_DIR = ".planning/milestones/v2.1-phases"
V23_ARCHIVED_PHASES_DIR = ".planning/milestones/v2.3-phases"
ARCHIVED_PHASES_DIRS = (
    ARCHIVED_PHASES_DIR,
    ".planning/milestones/v2.2-phases",
    V23_ARCHIVED_PHASES_DIR,
)
LIVE_PHASES_DIR = ".planning/phases"
REGISTRY_RELATIVE_PATH = (
    f"{ARCHIVED_PHASES_DIR}/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml"
)

FRONTMATTER_FENCE = "---"
MUST_HAVES = "must_haves"
PROHIBITIONS_BLOCK = "prohibitions"
TRUTHS_BLOCK = "truths"
ASSUMPTIONS_BLOCK = "assumptions"
STATEMENT_KEY = "statement"
VERIFICATION_KEY = "verification"
# Подпись отсутствующего ключа `verification` в выводе (`--list`, `--breakdown`). Пустая строка
# ею не подписывается: ключ без значения — отказ разбора, а не «ключа нет» (IN-01).
ABSENT_VERIFICATION_LABEL = "—"

# Наивная сеть по строке — ради РАЗЛОЖЕНИЯ расхождения, а не ради счёта: перепись её не
# использует. Сопоставляется построчно, чтобы `\s*` не перешагнул через перевод строки.
NAIVE_STATEMENT_LINE = re.compile(r"\s*- statement:")

DIGEST_LENGTH = 12

# Засеянные значения строки реестра. ⚠️ Это ПРЕДМЕТ решения, а не решение: класс пишет план
# 15-12, диспозицию — план 15-13 по ответу владельца. Полей `permit_*` засев не пишет вовсе.
SEED_CLASS = "unclassified"
SEED_DISPOSITION = "unresolved"
# Признак ключа разрешения. Такие ключи заводит ОТВЕТ ВЛАДЕЛЬЦА.
PERMIT_PREFIX = "permit"

# Блок документа реестра с ОТВЕТОМ ВЛАДЕЛЬЦА по классам (план 15-12, задача 3). Засев его НЕ
# пишет и не правит — только переносит из существующего документа: иначе перезасев стёр бы
# решение владельца, а идемпотентность засева краснела бы на законной записи ответа.
CLASS_DECISIONS_KEY = "class_decisions"
# Поля, которыми решение называет свой класс: у разрешения — поле образца, у иного решения —
# своё, без признака разрешения в имени.
PERMIT_SCOPE_FIELD = "permit_scope"
DECISION_SCOPE_FIELD = "decision_scope"
DECISION_BRANCH_FIELD = "decision_branch"
PERMIT_SPREAD_FLAGS = ("permit_applies_to_phase", "permit_applies_to_milestone")
PERMIT_DECISION_FIELDS = frozenset({
    "permit_branch", "permitted_by", "permitted_on", "permit_basis", PERMIT_SCOPE_FIELD,
    "permit_covers_prohibitions", *PERMIT_SPREAD_FLAGS,
})
OTHER_DECISION_FIELDS = frozenset({
    DECISION_BRANCH_FIELD, "decided_by", "decided_on", "decision_basis", DECISION_SCOPE_FIELD,
    "decision_covers_prohibitions", "work_addressee",
})
DECISION_SCOPE_FIELDS = {"scope_id", "scope_phases", "scope_digest"}

# Порядок полей строки реестра — ради воспроизводимого вывода засева.
REGISTRY_FIELD_ORDER = (
    "plan",
    "index",
    "phase",
    "verification",
    "statement_digest",
    "class",
    "disposition",
    "declared_rule",
    # Мера покрытия по 61 запрету D-05 (план 15-13, задача 1): имя найденного правила, его
    # координата на день замера и непокрытая часть у «принуждается частично». Засев этих полей
    # не пишет — их пишет человеческое суждение, а засев только сохраняет их порядок.
    "rule_name",
    "rule_site",
    "coverage_note",
    # Чем замещена формулировка строки, принуждённой правилом преемника (план 15-32, ветвь (а)
    # ответа владельца): тождества переписи и/или номера планов через `RULE_SEPARATOR`.
    "superseded_by",
    # Решение по строке области решений (план 15-13, задача 2): названная причина у строки,
    # оставшейся «неразобрано», и область разрешения — имя класса — у строки «разрешено».
    "unresolved_reason",
    "permit_scope",
    # Разрешение НЕПОКРЫТОЙ части частичной строки разрешённого класса (план 15-22, задача 2):
    # имя класса строки. Пишет его только режим `--record --permit-uncovered`.
    "permit_scope_uncovered",
)

# Группа D-05: у запрета Фазы 10 с `verification: test` реестр несёт `declared_rule` — имя
# правила, которое НАЗВАЛ автор запрета, либо признак «имя не объявлено». Признак — отдельное
# значение, не пустая строка и не ноль, и именем Python-функции или модуля быть не может
# (угловые скобки): спутать его с объявленным именем нечем.
DECLARED_RULE_PHASE = "10"
DECLARED_RULE_VERIFICATION = "test"
RULE_UNDECLARED = "<undeclared>"
# Объявленное имя — формулировка запрета, ЦЕЛИКОМ заключённая в обратные кавычки и
# являющаяся голым идентификатором `test_…`. Путь (`tests/…/test_x.py`) и имя каталога внутри
# пути объявлением правила не считаются: они называют место, а не правило. Снимается ОДИН РАЗ
# засевом и коммитится; гейт предъявляет существование имени разбором `ast`, а не этим
# выражением.
DECLARED_RULE_TOKEN = re.compile(r"`(test_\w+)`")

# МЕРА ПОКРЫТИЯ И ЕЁ ЗАПИСЬ (план 15-22, задача 1). Строка реестра может назвать НЕСКОЛЬКО правил:
# `rule_name` и `rule_site` несут значения через `RULE_SEPARATOR` равной длины, и пары сличаются
# ПО ПОЗИЦИИ. Летопись: до плана 15-22 строка называла одно правило, и запрет, который держат два
# правила вместе, так не выражался. Одна строка YAML на запрет сохраняется. Модуль теста ввозит
# разделитель отсюда — второго носителя у него нет.
RULE_SEPARATOR = "; "
# Ссылка на правило в режиме записи: `tests/…/файл.py::имя` — путь от корня дерева и имя функции.
RULE_REFERENCE_SEPARATOR = "::"
SUITE_PREFIX = "tests/"
ENFORCED = "enforced"
PARTIALLY_ENFORCED = "partially-enforced"
COVERAGE_DISPOSITIONS = (ENFORCED, PARTIALLY_ENFORCED)
RULE_NAME_FIELD = "rule_name"
RULE_SITE_FIELD = "rule_site"
COVERAGE_NOTE_FIELD = "coverage_note"
UNRESOLVED_REASON_FIELD = "unresolved_reason"
# Разрешение непокрытой части (план 15-22, задача 2) стоит только у частичной строки класса, чей
# ответ владельца — ветвь `permit-class`; значение — имя класса строки (D-04).
PERMIT_SCOPE_UNCOVERED_FIELD = "permit_scope_uncovered"
PERMIT_CLASS_BRANCH = "permit-class"
PERMITTED = "permitted"

# ОТВЕТ ВЛАДЕЛЬЦА ПО СТРОКАМ (план 15-32, чекпойнт «строки, которые нельзя принудить как
# написаны»). Заведены ТОЛЬКО формы выбранных ветвей: (а) принуждение преемника — поле строки
# `superseded_by`; (б) разрешение строки — блок документа `row_decisions` с записью ветви
# `permit-row`. Форм ветвей (в) «оставить открытой» и (г) «привести дерево к букве» нет: владелец
# их не выбрал ни для одной строки.
SUPERSEDED_BY_FIELD = "superseded_by"
ROW_DECISIONS_KEY = "row_decisions"
PERMIT_ROW_BRANCH = "permit-row"
# Номер плана в перечне преемников — `ФАЗА-ПЛАН` без суффикса файла (`11-02`); тождество
# переписи несёт `-PLAN.md#`, поэтому две формы не смешиваются.
PLAN_NUMBER_FORM = re.compile(r"\d+-\d+")

REGISTRY_HEADER = """\
# Реестр тождеств запретов планов вехи v2.1 — строка на каждый элемент переписи.
#
# Источник строк — `scripts/prohibitions_census.py --seed-registry`; принуждение биекции
# «перепись ↔ реестр» — `tests/test_planning/test_plan_prohibitions_census.py`.
# Тождество строки — `plan` + `index` (порядковый номер элемента в блоке
# `must_haves.prohibitions`). `statement_digest` служит ОБНАРУЖЕНИЮ ПРАВКИ формулировки,
# а не ключеванию. `verification` отсутствует там, где элемент ключа не несёт: отсутствие
# есть признак «не объявлено», а не значение `none`.
#
# Исторические записи о формате и области решений Фазы 15.
#
# ⚠️ ПОЛЯ ВЕРДИКТА ЗДЕСЬ НЕТ НАМЕРЕННО, и поле разрешения в СТРОКЕ стоит ТОЛЬКО по ответу
# владельца: `permit_scope` (имя класса) несёт строка, чей класс получил в блоке
# `class_decisions` ветвь `permit-class`, — по своему усмотрению исполнитель его не пишет.
# `class: unclassified` и `disposition: unresolved` — засеянный ПРЕДМЕТ решения, а не решение:
# класс пишет план 15-12, диспозицию по ответу владельца — план 15-13. Исполнитель, поставивший
# поле вердикта сам, вынес бы вердикт вместо владельца. (Летопись первой фразы: до плана 15-13 она
# кончалась словами «и полей разрешения в СТРОКАХ исполнитель не пишет» — верными, пока строки
# диспозиций не несли; план 15-13 поставил `permit_scope` строкам разрешённых классов по
# записанному ответу. Летопись абзаца: до ответа владельца
# 2026-09-24 он начинался словами «ПОЛЕЙ `permit_*` И ЛЮБОГО ПОЛЯ ВЕРДИКТА ЗДЕСЬ НЕТ НАМЕРЕННО» —
# верными на день засева; поля разрешения с тех пор есть, но их завёл ОТВЕТ ВЛАДЕЛЬЦА, и стоят
# они только в блоке `class_decisions` ниже.)
#
# ⚠️ БЛОК `class_decisions` ЗАВОДИТ ОТВЕТ ВЛАДЕЛЬЦА, И ИДЁТ ОН СВЕРХ ШАПКИ ЗАМЕРА И ПОСЛЕ НЕЁ.
# Форма полей разрешения — образца `10-PROHIBITIONS-SUBJECT.md:1-36`; область разрешения —
# ИМЯ КЛАССА (D-04), и оно не распространяется ни на фазу целиком, ни на веху. Ответ `chubav`
# на чекпойнте плана 15-12 (задача 3), 2026-09-24T16:45Z, по классу: `product-invariant` (70) —
# требовать принуждения; остальные десять классов (251) — разрешить класс; построчного разбора
# не выбрано ни по одному. Основания СВОИМИ СЛОВАМИ владелец не дал — только выбор варианта;
# слова варианта принадлежат оркестратору, а не владельцу, и записаны дословно в
# `15-12-SUMMARY.md`. ⚠️ РАЗРЕШЕНИЕ НЕ ЕСТЬ СОБЛЮДЕНИЕ: запреты разрешённого класса остаются
# непринуждёнными машинно. Засев блок не пишет и не правит — только переносит; диспозиции строк
# по этому ответу ставит план 15-13.
#
# ⚠️ БЛОК `row_decisions` ЗАВОДИТ ОТВЕТ ВЛАДЕЛЬЦА ПО СТРОКАМ (план 15-32, 2026-09-26), и стоит он
# после блока по классам. Запись ветви `permit-row` имеет форму полей разрешения класса, но её
# область (`permit_scope`) — ТОЖДЕСТВО ОДНОЙ СТРОКИ, а не имя класса, и покрывает она ровно один
# запрет. Строка с такой областью несёт её либо как `permit_scope` при `permitted` (разрешена
# целиком), либо как `permit_scope_uncovered` при `partially-enforced` (разрешена непокрытая
# часть). Строке с `verification: test` разрешения строки нет (D-05). Поле `superseded_by`
# (ветвь (а) того же ответа) называет у строки, принуждённой правилом ПРЕЕМНИКА, чем замещена её
# формулировка: тождества переписи и/или номера планов. ⚠️ РАЗРЕШЕНИЕ НЕ ЕСТЬ СОБЛЮДЕНИЕ, а
# принуждение преемника держит букву преемника, а не свою. Засев блок не пишет и не правит —
# только переносит.
#
# `declared_rule` стоит только у запретов Фазы 10 с `verification: test` (группа D-05): имя
# правила, названное формулировкой запрета, либо `<undeclared>` — признак «имя не объявлено».
# Это ОБЪЯВЛЕНИЕ автора запрета, снятое засевом, а не вердикт о соблюдении.
#
# ДИСПОЗИЦИИ ОБЛАСТИ РЕШЕНИЙ (план 15-13). По 61 запрету с `verification: test` — МЕРА ПОКРЫТИЯ,
# снятая чтением предмета запрета и предмета правила: `enforced` / `partially-enforced` с
# `rule_name` и `rule_site` (координата — на день замера) и, у частичной, `coverage_note` —
# непокрытой частью; `unresolved` с причиной `declared-rule-absent`, если правила с таким
# предметом в дереве нет (находка D-05, не разрешение). Остальным — по ответу владельца:
# `permitted` с `permit_scope` у разрешённых классов, `unresolved` с причиной
# `enforcement-required` у класса `require-enforcement`. ⚠️ РАЗРЕШЕНИЕ НЕ ЕСТЬ СОБЛЮДЕНИЕ.
# Строки вне Фазы 10 не несут ни одного поля решения (D-02). (Летопись абзаца, план 15-33: абзац
# выше описывает диспозиции дня плана 15-13 и верен для него. По решению владельца Г-1
# (2026-09-25) планы 15-24…15-32 закрыли строки `product-invariant` и находки D-05 правилами —
# мера покрытия записана режимом `--record`; 16 строк, которые нельзя было принудить как написаны,
# закрыты ответом владельца на чекпойнте плана 15-32 (`superseded_by`, блок `row_decisions`).
# С 2026-09-26 ни одна строка области решений не несёт `unresolved`, и закрывающее правило
# критерия 6 стоит в СИЛЬНОЙ форме: причина «неразобрано» законной не считается.)
#
# `rows_declared` — длина реестра, равная переписи ВСЕЙ вселенной; строк, чьё тождество лежит в
# ФИКСИРОВАННОМ НАБОРЕ (планы по 15-14 включительно), ровно столько, сколько объявляет литерал
# модуля теста, а строки планов после набора засеяны и стоят вне области решений (D-02).
# Перегенерация реестра в другой размер краснит модуль. (Летопись: до плана 15-15 абзац гласил
# «`rows_declared` — второй носитель числа переписи (первый — литерал модуля теста)» — верно,
# пока набор и вселенная совпадали, то есть до 2026-09-25, когда легли планы закрытия гэпов.)
#
# `class` у строк Фазы 10 (область решений D-02) записан планом 15-12 ОДИН раз — чтением
# формулировки, а не порядком правил регулярных выражений; перечень классов объявлен в модуле
# теста (`PROHIBITION_CLASSES`). Строки вне области решений сохраняют `unclassified`. Черновая
# разбивка ключевыми словами (`--draft-classes`) есть улика для человека: гейт её не зовёт.
# Верность отнесения — человеческое суждение; гейт утверждает ПОЛНОТУ, а не правильность.
#
# Летопись (план 16-01, 2026-10-08, решение владельца О-2 прогона `/gsd-plan-phase 16`): с
# 2026-10-08 реестр несёт и строки v2.2 — планов `.planning/phases/16-…/16-NN-PLAN.md` и
# следующих фаз вехи, засеянные `unclassified` / `unresolved`. Первая строка шапки называет веху
# v2.1 — верно на день первого засева; файл остаётся в архиве v2.1, путь `REGISTRY_RELATIVE_PATH`
# не меняется; вариант "живой реестр v2.2" владелец отверг. `rows_declared`: 741 (засев
# 2026-09-25 по планам вехи v2.1) → 754 (засев 2026-10-08).
#
# Летопись (план 23-16, 2026-12-13). Описания засеянных строк вне области выше относятся к
# историческому порядку. Теперь CLI `--check` и pytest проверяют класс и диспозицию каждой
# строки. Строгая форма Фазы 10, её решения по классам и строкам сохраняются.
# Решения вне Фазы 10 перенесены из 23-OWNER.yaml#response по ответу 23-14-v1 от 2026-12-13.
# Дополнения к снимку перечислены в 23-ADDITIONS.yaml. Область связывают `scope_id`,
# `scope_phases` и `scope_digest`. `permitted` требует `permit_scope` со своим классом.
# `unresolved` с причиной «правила нет» фиксирует отсутствие правила у `product-invariant`
# вне Фазы 10. У `partially-enforced` указаны правило и непокрытая часть.
# Для будущего плана сначала засейте реестр, прочтите новый запрет и запишите класс,
# решение владельца для своей области и диспозицию. Перед приёмкой запустите `--check` и
# `tests/test_planning/test_plan_prohibitions_census.py`.
"""


def _safe_yaml(text: str):
    """Безопасный разбор YAML. Загрузчик ОДИН по смыслу — безопасный; реализация — libyaml.

    `yaml.CSafeLoader` есть тот же безопасный загрузчик, написанный на C: замер 2026-09-24 на
    всех 156 шапках планов и на реестре дал ПОСИМВОЛЬНО РАВНЫЕ результаты с `yaml.safe_load`
    при десятикратной разнице во времени (0.14 s против 1.39 s за проход). Правила переписи
    проходят вселенную несколько раз, и чистый загрузчик вывел бы каталог
    `tests/test_planning/` из бюджета быстрого прогона (T-15-06). Где libyaml нет, разбор идёт
    `yaml.safe_load` — сеть от этого не меняется.
    """
    loader = getattr(yaml, "CSafeLoader", None)
    if loader is None:
        return yaml.safe_load(text)
    return yaml.load(text, Loader=loader)  # noqa: S506 — загрузчик безопасный


class CensusError(ValueError):
    """Отказ разбора: шапка не YAML, блок не список, элемент не словарь с формулировкой."""


class _ReviewLoader(yaml.SafeLoader):
    """Запрещает повтор ключа в карточке, в том числе внутри доказательства."""

    # Сохраняет исходную запись времени ответа для проверки формата ISO 8601.
    def construct_timestamp_text(self, node):
        return self.construct_scalar(node)

    def construct_mapping(self, node, deep=False):
        self.flatten_mapping(node)
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node)
            if not isinstance(key, str):
                raise CensusError(f"{key_node.start_mark}: ключ карточки должен быть строкой")
            if key in seen:
                raise CensusError(f"{key_node.start_mark}: ключ `{key}` записан дважды")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


_ReviewLoader.add_constructor("tag:yaml.org,2002:timestamp", _ReviewLoader.construct_timestamp_text)


@dataclass(frozen=True, order=True)
class ProhibitionIdentity:
    """Тождество запрета: путь файла плана плюс порядковый индекс элемента в блоке."""

    plan_path: str
    index: int

    def __str__(self) -> str:
        return f"{self.plan_path}#{self.index}"


@dataclass(frozen=True)
class ProhibitionRecord:
    """Элемент блока `must_haves.prohibitions`.

    `verification` — значение ключа либо `None` — ПРИЗНАК «ключа нет», а не значение `none`:
    смешение двух вещей изъяло бы элемент из правила молча. Третьего состояния в записи НЕТ:
    ключ, присутствующий без значения (`verification:` или `verification: ""`), — отказ разбора
    `CensusError` с тождеством элемента, а не «ключа нет» (находка ревью IN-01, план 15-20).
    `first_key` — ключ, на котором стоит дефис списка; на счёт он не влияет и хранится ради
    разложения наивной сети.
    """

    identity: ProhibitionIdentity
    phase: str
    statement: str
    verification: str | None
    status: str | None
    first_key: str

    @property
    def digest(self) -> str:
        return hashlib.sha256(self.statement.encode("utf-8")).hexdigest()[:DIGEST_LENGTH]


@dataclass(frozen=True)
class NetDecomposition:
    """Слагаемые расхождения переписи с наивной сетью по строке `- statement:`.

    Каждое слагаемое — отдельная величина прибора. `reconstructed` собирает сеть из разбора,
    `line_net` снимает её счётом строк: две величины, полученные РАЗНЫМИ путями из одного
    источника, и их расхождение есть ошибка разбора, а не пропажа запрета.
    """

    prohibitions: int
    first_key_elsewhere: int
    truths: int
    assumptions: int
    line_net: int

    @property
    def reconstructed(self) -> int:
        return self.prohibitions - self.first_key_elsewhere + self.truths + self.assumptions


def phase_of(plan_path: str) -> str:
    """Номер фазы — префикс имени каталога фазы до первого дефиса (`10-rychag…` → `10`)."""
    return Path(plan_path).parent.name.split("-", 1)[0]


# ФИКСИРОВАННЫЙ НАБОР — предмет чисел, названных именем Фазы 15 (WR-04, план 15-15). Вселенная
# обхода растёт с каждым новым планом; числа, чьё имя утверждает состояние дня, растут вместе с
# ней только ложью. Поэтому объявленные числа меряются над набором, заданным НОМЕРАМИ, а не
# датой и не порядком обхода: все планы фаз до `FIXED_SET_PHASE` и планы самой этой фазы с
# номером не больше `FIXED_SET_LAST_PLAN`.
FIXED_SET_PHASE = "15"
FIXED_SET_LAST_PLAN = 14
PLAN_FILE_NAME = re.compile(r"(\d+)-(\d+)-PLAN\.md")


def plan_number_of(plan_path: str) -> int:
    """Номер плана — вторая часть имени файла `NN-MM-PLAN.md` (`15-14-PLAN.md` → 14).

    Имя другой формы — `CensusError`, а не пропуск: план, которого набор не умеет отнести,
    молча выпал бы из чисел либо из растущей половины.
    """
    match = PLAN_FILE_NAME.fullmatch(Path(plan_path).name)
    if match is None:
        raise CensusError(f"`{plan_path}`: имя файла плана не имеет формы `NN-MM-PLAN.md`")
    return int(match.group(2))


def _phase_number_of(plan_path: str) -> int:
    phase = phase_of(plan_path)
    if not phase.isdigit():
        raise CensusError(f"`{plan_path}`: номер фазы `{phase}` — не число")
    return int(phase)


def through_fixed_set(sources: Mapping[str, str]) -> dict[str, str]:
    """Подмножество вселенной — ФИКСИРОВАННЫЙ НАБОР планов, предмет чисел с именем Фазы 15.

    Набор — файлы планов, существовавшие 2026-09-24, — 156 штук; предмет чисел, названных
    именем Фазы 15. План входит в набор, если его фаза меньше `FIXED_SET_PHASE` либо равна ей
    при номере плана не больше `FIXED_SET_LAST_PLAN`. Отбор — по номерам фазы (каталог) и плана
    (имя файла), поэтому порядок подачи словаря на результат не влияет. Чистая функция: второй
    копии отбора нет ни здесь, ни в модуле теста.
    """
    boundary = (int(FIXED_SET_PHASE), FIXED_SET_LAST_PLAN)
    return {
        path: sources[path]
        for path in sorted(sources)
        if (_phase_number_of(path), plan_number_of(path)) <= boundary
    }


def _plan_files(root: Path) -> dict[str, Path]:
    """Файлы переписи по логическому пути плана в живом каталоге или архиве.

    Путь тождества — `.planning/phases/<каталог>/<файл>` для обоих источников: план архива
    отвечает тем путём, под которым исполнялся. Каталог фазы, найденный и в живом каталоге,
    и в архиве, — `CensusError`: вторая копия молча заместила бы первую.
    """
    files = {}
    for directory in (LIVE_PHASES_DIR, *ARCHIVED_PHASES_DIRS):
        pattern = PLAN_GLOB.replace(LIVE_PHASES_DIR, directory, 1)
        for path in sorted(root.glob(pattern)):
            identity = f"{LIVE_PHASES_DIR}/{path.relative_to(root / directory).as_posix()}"
            if identity in files:
                raise CensusError(
                    f"`{identity}`: план найден дважды — в живом каталоге или в архивах двух вех"
                )
            files[identity] = path
    return dict(sorted(files.items()))


def _plan_sources(root: Path) -> dict[str, str]:
    return {
        identity: path.read_text(encoding="utf-8") for identity, path in _plan_files(root).items()
    }


def _frontmatter(text: str) -> dict:
    """Шапка плана: YAML между первой и второй строкой-ограждением `---`.

    Файл без шапки даёт пустой словарь — у него нет блока, и это не отказ разбора.
    Шапка, не являющаяся YAML-отображением, — отказ, и он поднимается `CensusError`.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != FRONTMATTER_FENCE:
        return {}
    block: list[str] = []
    for line in lines[1:]:
        if line.strip() == FRONTMATTER_FENCE:
            break
        block.append(line)
    try:
        parsed = _safe_yaml("\n".join(block))
    except yaml.YAMLError as error:
        raise CensusError(f"шапка не разбирается YAML: {error}") from error
    if parsed is None:
        return {}
    if not isinstance(parsed, dict):
        raise CensusError(f"шапка — не отображение, а {type(parsed).__name__}")
    return parsed


def _block_elements(frontmatter: Mapping, block: str) -> list:
    """Элементы блока `must_haves.<block>`; отсутствие блока — пустой список."""
    must_haves = frontmatter.get(MUST_HAVES) or {}
    if not isinstance(must_haves, dict):
        raise CensusError(f"`{MUST_HAVES}` — не отображение")
    elements = must_haves.get(block) or []
    if not isinstance(elements, list):
        raise CensusError(f"`{MUST_HAVES}.{block}` — не список")
    return elements


def _verification_of(identity: ProhibitionIdentity, element: Mapping) -> str | None:
    """Значение ключа `verification` элемента: строка, либо `None` — ПРИЗНАК «ключа нет».

    Три случая, и третий — не значение: ключа нет → `None`; ключ есть, а значения нет (`None`
    YAML или пустая строка) → `CensusError` с тождеством; иначе строка значения. Слить второй
    случай с первым значило бы изъять элемент из правила двух значений молча (IN-01).
    """
    if VERIFICATION_KEY not in element:
        return None
    value = element[VERIFICATION_KEY]
    if value is None or (isinstance(value, str) and not value.strip()):
        raise CensusError(
            f"`{identity}`: ключ `{VERIFICATION_KEY}` присутствует без значения — объявите "
            f"значение или уберите ключ"
        )
    return str(value)


def verification_label(record: ProhibitionRecord) -> str:
    """Подпись значения `verification` в выводе прибора: «—» — ТОЛЬКО у записи без ключа."""
    return ABSENT_VERIFICATION_LABEL if record.verification is None else record.verification


def _records_of(plan_path: str, text: str) -> list[ProhibitionRecord]:
    records: list[ProhibitionRecord] = []
    for index, element in enumerate(_block_elements(_frontmatter(text), PROHIBITIONS_BLOCK)):
        if not isinstance(element, dict) or STATEMENT_KEY not in element:
            raise CensusError(
                f"элемент #{index} блока `{MUST_HAVES}.{PROHIBITIONS_BLOCK}` — не словарь с "
                f"ключом `{STATEMENT_KEY}`: форма записи, которую прибор не знает, называется, "
                f"а не пропускается"
            )
        identity = ProhibitionIdentity(plan_path, index)
        verification = _verification_of(identity, element)
        status = element.get("status")
        records.append(
            ProhibitionRecord(
                identity=identity,
                phase=phase_of(plan_path),
                statement=str(element[STATEMENT_KEY]),
                verification=verification,
                status=None if status is None else str(status),
                first_key=str(next(iter(element))),
            )
        )
    return records


def _sweep(sources: Mapping[str, str]) -> tuple[list[ProhibitionRecord], list[str]]:
    """ОДИН проход вселенной: записи переписи и ВСЕ отказы разбора («путь: причина»)."""
    records: list[ProhibitionRecord] = []
    failures: list[str] = []
    for plan_path in sorted(sources):
        try:
            records.extend(_records_of(plan_path, sources[plan_path]))
        except CensusError as error:
            failures.append(f"{plan_path}: {error}")
    return records, failures


def parse_failures(sources: Mapping[str, str]) -> list[str]:
    """ВСЕ отказы разбора одним списком, «путь: причина», а не первый."""
    return _sweep(sources)[1]


def census(sources: Mapping[str, str]) -> list[ProhibitionRecord]:
    """Перепись: элементы блока `must_haves.prohibitions` по всем поданным планам.

    Порядок записей — по пути плана, затем по индексу в блоке; порядок подачи словаря на
    результат не влияет. Отказ разбора хоть одного плана — `CensusError`, называющая ВСЕ
    отказы: пропуск плана молча выбросил бы его запреты из переписи.
    """
    records, failures = _sweep(sources)
    if failures:
        raise CensusError("отказы разбора шапок планов:\n" + "\n".join(failures))
    return records


def _statement_first(elements: Iterable) -> int:
    """Элементы-словари, у которых дефис списка стоит на ключе формулировки."""
    return sum(
        1
        for element in elements
        if isinstance(element, dict) and element and next(iter(element)) == STATEMENT_KEY
    )


def _naive_line_net(sources: Mapping[str, str]) -> int:
    """Наивная сеть: строки, начинающиеся (после пробелов) с `- statement:`, по файлу целиком."""
    return sum(
        1
        for text in sources.values()
        for line in text.splitlines()
        if NAIVE_STATEMENT_LINE.match(line)
    )


def decomposition(sources: Mapping[str, str]) -> NetDecomposition:
    """Разложение наивной сети на слагаемые, каждое — отдельная величина прибора."""
    records = census(sources)
    truths = assumptions = 0
    for plan_path in sorted(sources):
        frontmatter = _frontmatter(sources[plan_path])
        truths += _statement_first(_block_elements(frontmatter, TRUTHS_BLOCK))
        assumptions += _statement_first(_block_elements(frontmatter, ASSUMPTIONS_BLOCK))
    return NetDecomposition(
        prohibitions=len(records),
        first_key_elsewhere=sum(1 for record in records if record.first_key != STATEMENT_KEY),
        truths=truths,
        assumptions=assumptions,
        line_net=_naive_line_net(sources),
    )


def phase_breakdown(records: Iterable[ProhibitionRecord]) -> dict[str, int]:
    """Число записей по фазам, фазы по возрастанию."""
    counts = Counter(record.phase for record in records)
    return {phase: counts[phase] for phase in sorted(counts)}


# --- реестр ------------------------------------------------------------------------


def load_registry(path: Path) -> dict:
    """Документ реестра как есть; отсутствие файла или пустой документ — пустой реестр.

    Документ, не являющийся отображением, — `CensusError` с его типом, а не `AttributeError`
    мимо пути отказа `main()` (находка ревью IN-02, план 15-20). Строки судит `_registry_rows`,
    решения по классам — `_class_decisions`: порча называется, а не чинится подстановкой.
    """
    if not path.exists():
        return {"rows_declared": 0, "rows": []}
    try:
        document = _safe_yaml(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise CensusError(f"реестр `{path.name}` не разбирается YAML: {error}") from error
    if document is None:
        document = {}
    if not isinstance(document, dict):
        raise CensusError(
            f"реестр `{path.name}` — не отображение, а {type(document).__name__}"
        )
    document.setdefault("rows", [])
    return document


def _registry_row_problem(row: object) -> str:
    """Порча одной строки реестра словами, либо пустая строка. Чистая функция строки."""
    if not isinstance(row, dict):
        return f"строка — не отображение, а {type(row).__name__}"
    if "plan" not in row:
        return "нет ключа `plan`"
    if not isinstance(row["plan"], str):
        return f"`plan` — не строка, а {type(row['plan']).__name__}"
    if "index" not in row:
        return "нет ключа `index`"
    # Булево в Python — подкласс целого: `index: true` иначе прошёл бы как 1.
    if isinstance(row["index"], bool) or not isinstance(row["index"], int):
        return f"`index` — не целое, а {type(row['index']).__name__}"
    return ""


def _registry_rows(document: Mapping) -> dict[ProhibitionIdentity, dict]:
    """Строки реестра по тождеству. Повтор тождества — отказ: биекция не терпит дублей.

    Каждая строка — отображение с `plan` (строка) и `index` (целое, не булево); иначе
    `CensusError` с позицией строки и найденным. Проверка формы — чистая функция поданного
    документа: порча отказывает, в каком бы месте списка она ни стояла.
    """
    listed = document.get("rows") or []
    if not isinstance(listed, list):
        raise CensusError(f"блок `rows` реестра — не список, а {type(listed).__name__}")
    rows: dict[ProhibitionIdentity, dict] = {}
    for position, row in enumerate(listed):
        problem = _registry_row_problem(row)
        if problem:
            raise CensusError(f"строка реестра на позиции {position}: {problem}; найдено {row!r}")
        identity = ProhibitionIdentity(row["plan"], row["index"])
        if identity in rows:
            raise CensusError(f"тождество `{identity}` встречается в реестре дважды")
        rows[identity] = row
    return rows


def _class_decisions(document: Mapping) -> list[dict]:
    """Блок `CLASS_DECISIONS_KEY` — список отображений, либо `CensusError` с позицией.

    Единственный вход в блок для `_check` и `_branch_by_class`: решение-строка иначе прошло бы
    подстрочным тестом `in` и упало бы `TypeError` на индексации (IN-02). Отсутствие блока —
    пустой список, как прежде.
    """
    decisions = document.get(CLASS_DECISIONS_KEY, [])
    if not isinstance(decisions, list):
        raise CensusError(
            f"блок `{CLASS_DECISIONS_KEY}` реестра — не список, а {type(decisions).__name__}"
        )
    for position, decision in enumerate(decisions):
        if not isinstance(decision, dict):
            raise CensusError(
                f"решение блока `{CLASS_DECISIONS_KEY}` на позиции {position} — не "
                f"отображение, а {type(decision).__name__}; найдено {decision!r}"
            )
    return decisions


def _row_decisions(document: Mapping) -> list[dict]:
    """Блок `ROW_DECISIONS_KEY` — список отображений, либо `CensusError` с позицией.

    Единственный вход в блок ответа владельца по строкам (план 15-32) для прибора. Отсутствие
    блока — пустой список: строк с разрешением строки тогда нет, и режим записи его откажет.
    """
    decisions = document.get(ROW_DECISIONS_KEY, [])
    if not isinstance(decisions, list):
        raise CensusError(
            f"блок `{ROW_DECISIONS_KEY}` реестра — не список, а {type(decisions).__name__}"
        )
    for position, decision in enumerate(decisions):
        if not isinstance(decision, dict):
            raise CensusError(
                f"решение блока `{ROW_DECISIONS_KEY}` на позиции {position} — не "
                f"отображение, а {type(decision).__name__}; найдено {decision!r}"
            )
    return decisions


def _row_permits(document: Mapping) -> frozenset[str]:
    """Тождества строк, которым ответ владельца дал разрешение строки (ветвь `permit-row`).

    Форму записи судит модуль теста; режим записи берёт отсюда только ОБЛАСТЬ записи.
    """
    permits = set()
    for decision in _row_decisions(document):
        key = decision.get(PERMIT_SCOPE_FIELD)
        if decision.get("permit_branch") == PERMIT_ROW_BRANCH and isinstance(key, str):
            plan, _, index = key.rpartition("#")
            if phase_of(plan) == HISTORIC_PHASE and index.isdecimal():
                permits.add(key)
    return frozenset(permits)


def plan_numbers(sources: Mapping[str, str]) -> frozenset[str]:
    """Номера планов `ФАЗА-ПЛАН` по файлам вселенной (`…/11-02-PLAN.md` → `11-02`)."""
    return frozenset(Path(path).name.removesuffix("-PLAN.md") for path in sources)


def declared_rule_of(record: ProhibitionRecord) -> str:
    """Имя правила, объявленное формулировкой запрета, либо `RULE_UNDECLARED`.

    Больше одного объявленного имени — отказ: какое из них стережёт запрет, решает человек,
    и засев молча выбрать не вправе.
    """
    names = DECLARED_RULE_TOKEN.findall(record.statement)
    if len(names) > 1:
        raise CensusError(f"`{record.identity}` объявляет больше одного правила: {names}")
    return names[0] if names else RULE_UNDECLARED


def _carries_declared_rule(record: ProhibitionRecord) -> bool:
    return (
        record.phase == DECLARED_RULE_PHASE
        and record.verification == DECLARED_RULE_VERIFICATION
    )


def registry_row(record: ProhibitionRecord) -> dict:
    """Засеянная строка реестра для записи переписи."""
    row: dict = {
        "plan": record.identity.plan_path,
        "index": record.identity.index,
        "phase": record.phase,
    }
    if record.verification is not None:
        row["verification"] = record.verification
    row["statement_digest"] = record.digest
    row["class"] = SEED_CLASS
    row["disposition"] = SEED_DISPOSITION
    if _carries_declared_rule(record):
        row["declared_rule"] = declared_rule_of(record)
    return row


def _ordered(row: Mapping) -> dict:
    ordered = {field: row[field] for field in REGISTRY_FIELD_ORDER if field in row}
    ordered.update({field: value for field, value in row.items() if field not in ordered})
    return ordered


def seed_registry(
    records: list[ProhibitionRecord], existing: Mapping | None, measured: str
) -> dict:
    """Новый документ реестра. ИДЕМПОТЕНТЕН ПО ТОЖДЕСТВАМ.

    Строка с уже записанным тождеством сохраняет ВСЕ свои поля — в том числе `class`,
    `disposition` и отпечаток: правка формулировки не «лечится» перезасевом, её ловит правило
    согласия строки с элементом. Недостающие поля строки добавляются засеянными. Строка
    реестра, чьего тождества в переписи нет, — отказ: снять её молча значило бы потерять
    записанное решение, и это решает человек.

    Блок `CLASS_DECISIONS_KEY` (ответ владельца по классам) ПЕРЕНОСИТСЯ как есть и встаёт
    после шапки замера, перед строками; засев его не пишет, не дополняет и не правит. Так же —
    блок `ROW_DECISIONS_KEY` (ответ владельца по строкам, план 15-32): он встаёт после блока по
    классам.
    """
    old_rows = _registry_rows(existing or {})
    current = {record.identity for record in records}
    vanished = sorted(set(old_rows) - current)
    if vanished:
        raise CensusError(
            "строки реестра без запрета в переписи — засев их не снимает:\n"
            + "\n".join(f"  {identity}" for identity in vanished)
        )
    rows: list[dict] = []
    added = 0
    for record in sorted(records, key=lambda item: item.identity):
        fresh = registry_row(record)
        old = old_rows.get(record.identity)
        if old is None:
            added += 1
            rows.append(_ordered(fresh))
            continue
        merged = dict(old)
        for field, value in fresh.items():
            merged.setdefault(field, value)
        rows.append(_ordered(merged))
    keep_date = existing and not added and existing.get("measured")
    document: dict = {
        "measured": str(existing["measured"]) if keep_date else measured,
        "rows_declared": len(rows),
    }
    for key in (CLASS_DECISIONS_KEY, ROW_DECISIONS_KEY):
        if existing and key in existing:
            document[key] = existing[key]
    document["rows"] = rows
    return document


def dump_registry(document: Mapping) -> str:
    """Текст реестра: шапка-комментарий и по одной строке YAML на запрет."""
    body = yaml.safe_dump(
        dict(document),
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=None,
        width=100_000,
    )
    return REGISTRY_HEADER + "\n" + body


# --- запись меры покрытия (план 15-22) ---------------------------------------------


def _resolve_identity(
    records: Iterable[ProhibitionRecord], identity: str
) -> ProhibitionRecord:
    """Запись переписи по тождеству: полный путь `…/10-01-PLAN.md#2` либо уникальный хвост.

    Хвост сличается по границе сегмента пути (`10-01-PLAN.md#2` не совпадает с
    `110-01-PLAN.md#2`). Ни одного совпадения — «вне переписи»; больше одного — отказ, а не
    первая попавшаяся строка.
    """
    matches = [
        record
        for record in records
        if str(record.identity) == identity or str(record.identity).endswith(f"/{identity}")
    ]
    if not matches:
        raise CensusError(f"тождество `{identity}` вне переписи")
    if len(matches) > 1:
        listed = ", ".join(str(record.identity) for record in matches)
        raise CensusError(f"тождество `{identity}` неоднозначно: {listed}")
    return matches[0]


def _definition_line(path: Path, name: str, *, strict_test: bool = False) -> int | None:
    """Строка первого определения функции `name` в файле — по дереву `ast`, а не по тексту."""
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise CensusError(f"`{path.name}` не читается: {error}") from error
    return _definition_lines(path, source, strict_test=strict_test).get(name)


@lru_cache(maxsize=64)
def _definition_lines(path: Path, source: str, *, strict_test: bool = False) -> dict[str, int]:
    """Повторные ссылки из карточек используют разбор того же содержимого файла."""
    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as error:
        raise CensusError(f"`{path.name}` не разбирается `ast`: {error}") from error
    if strict_test and not (path.name.startswith("test_") or path.name.endswith("_test.py")):
        return {}
    lines: dict[str, int] = {}
    repeated = set()
    for node in tree.body if strict_test else ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name in lines:
                repeated.add(node.name)
            if strict_test and any(
                ast.unparse(decorator.func if isinstance(decorator, ast.Call) else decorator)
                in {"pytest.fixture", "fixture"} for decorator in node.decorator_list
            ):
                repeated.add(node.name)
            lines[node.name] = min(lines.get(node.name, node.lineno), node.lineno)
    if strict_test:
        for node in tree.body:
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                    if isinstance(target, ast.Name) and target.id == "__test__":
                        if isinstance(node.value, ast.Constant) and node.value.value is False:
                            return {}
                    elif isinstance(target, ast.Attribute) and target.attr == "__test__":
                        if isinstance(target.value, ast.Name):
                            repeated.add(target.value.id)
                    elif isinstance(target, ast.Name):
                        repeated.add(target.id)
        return {name: line for name, line in lines.items()
                if name.startswith("test_") and name not in repeated}
    return lines


def _rule_pairs(row: Mapping) -> list[tuple[str, str]]:
    """Записанные пары «имя, координата» строки; строка без правил — пустой список."""
    names, sites = row.get(RULE_NAME_FIELD), row.get(RULE_SITE_FIELD)
    if not isinstance(names, str) or not isinstance(sites, str):
        return []
    return list(zip(names.split(RULE_SEPARATOR), sites.split(RULE_SEPARATOR)))


def _measured_rules(
    rules: list[str], recorded: list[tuple[str, str]], suite_root: Path, *, strict_test: bool = False,
) -> list[tuple[str, str]]:
    """Пары «имя, координата» по ссылкам `tests/…::имя`; каждое правило найдено деревом.

    Координата — `путь:строка` определения, снятая разбором `ast`. ⚠️ КООРДИНАТА ЕСТЬ ДЕНЬ
    ЗАМЕРА: если строка уже называет то же правило в том же файле, записанная координата
    сохраняется — иначе запись меры по одной строке двигала бы номер строки у каждой
    перезаписанной строки, чей файл с тех пор вырос (гейт номер строки не утверждает). Новое
    правило получает координату, снятую сейчас.
    """
    if not rules:
        raise CensusError("не названо ни одного правила: мера покрытия без правил не пишется")
    pairs: list[tuple[str, str]] = []
    seen: set[str] = set()
    for reference in rules:
        path, separator, name = reference.rpartition(RULE_REFERENCE_SEPARATOR)
        if not separator or not path or not name:
            raise CensusError(
                f"ссылка на правило `{reference}` не в форме `tests/…py{RULE_REFERENCE_SEPARATOR}имя`"
            )
        if not path.startswith(SUITE_PREFIX) or not path.endswith(".py"):
            raise CensusError(f"ссылка `{reference}`: файл правила не в каталоге `{SUITE_PREFIX}`")
        if reference in seen:
            raise CensusError(f"правило `{reference}` названо дважды")
        seen.add(reference)
        source = suite_root / path[len(SUITE_PREFIX):]
        try:
            within_suite = source.resolve().is_relative_to(suite_root.resolve())
        except (OSError, RuntimeError, ValueError) as error:
            raise CensusError(f"ссылка `{reference}`: невозможно открыть файл правила") from error
        if ".." in Path(path).parts or not within_suite:
            raise CensusError(f"ссылка `{reference}`: файл правила должен оставаться внутри tests/")
        if not source.is_file():
            raise CensusError(f"ссылка `{reference}`: файла `{path}` в дереве суиты нет")
        line = _definition_line(source, name, strict_test=strict_test)
        if line is None:
            if strict_test:
                raise CensusError(f"`{reference}`: не найден однозначный тест уровня модуля pytest")
            raise CensusError(
                f"правила `{name}` в `{path}` по разбору `ast` нет — объявление правила не есть "
                f"правило"
            )
        kept = next(
            (
                site
                for recorded_name, site in recorded
                if recorded_name == name and site.rpartition(":")[0] == path
            ),
            None,
        )
        pairs.append((name, kept or f"{path}:{line}"))
    return pairs


def _coverage_fields(
    identity: ProhibitionIdentity,
    disposition: str,
    rules: list[str],
    coverage_note: str | None,
    recorded: list[tuple[str, str]],
    suite_root: Path,
) -> dict:
    if disposition not in COVERAGE_DISPOSITIONS:
        raise CensusError(
            f"диспозиция `{disposition}` не есть мера покрытия: режим записи пишет только "
            f"{', '.join(f'`{value}`' for value in COVERAGE_DISPOSITIONS)}"
        )
    note = coverage_note.strip() if isinstance(coverage_note, str) else ""
    if disposition == PARTIALLY_ENFORCED and not note:
        raise CensusError(
            f"`{identity}`: частичная диспозиция без `{COVERAGE_NOTE_FIELD}` — непокрытая "
            f"часть называется, а не подразумевается"
        )
    if disposition == ENFORCED and note:
        raise CensusError(
            f"`{identity}`: `{COVERAGE_NOTE_FIELD}` при полной диспозиции — непокрытой "
            f"части у неё нет"
        )
    pairs = _measured_rules(rules, recorded, suite_root)
    fields = {
        "disposition": disposition,
        RULE_NAME_FIELD: RULE_SEPARATOR.join(name for name, _ in pairs),
        RULE_SITE_FIELD: RULE_SEPARATOR.join(site for _, site in pairs),
    }
    if disposition == PARTIALLY_ENFORCED:
        fields[COVERAGE_NOTE_FIELD] = note
    return fields


def record_coverage(
    document: dict,
    records: list[ProhibitionRecord],
    identity: str,
    disposition: str,
    rules: list[str],
    coverage_note: str | None,
    permit_uncovered: bool,
    suite_root: Path,
    *,
    superseded_by: Iterable[str] = (),
    known_plans: Iterable[str] | None = None,
) -> dict:
    """ЕДИНСТВЕННОЕ место записи меры покрытия строки области решений; возвращает строку.

    Находит строку по тождеству (полный путь либо уникальный хвост), требует область решений
    (D-02), диспозицию из `COVERAGE_DISPOSITIONS`, правило каждой ссылки `tests/…::имя` —
    найденным разбором `ast` в файле ссылки, непустую непокрытую часть у частичной и её
    отсутствие у полной. Пишет `disposition`, `rule_name` и `rule_site` (через
    `RULE_SEPARATOR`), `coverage_note` у частичной; снимает `unresolved_reason` и
    `permit_scope` — поля, которые запись меры делает ложными. По `permit_uncovered` ставит
    `permit_scope_uncovered` = класс строки — только частичной строке класса с ветвью
    `permit-class` (план 15-22, задача 2; правила — `_permit_uncovered_fields`), а с плана 15-32
    — ещё и частичной строке, которой ответ владельца дал разрешение строки: тогда значение —
    тождество строки. Класса, блоков ответа владельца и вердикта не пишет.

    `superseded_by` (план 15-32, ветвь (а) ответа владельца): преемники формулировки —
    тождества переписи (уникальный хвост либо полный путь) и номера планов `ФАЗА-ПЛАН`. Каждое
    тождество обязано найтись в переписи и не быть самой строкой, каждый номер — среди
    `known_plans` (номера файлов планов; `None` — снять с дерева `TREE_ROOT`). Тождество
    пишется хвостом `NN-MM-PLAN.md#i`. Запись без преемников поле СНИМАЕТ: запись меры есть
    запись целиком, и поле, которого запись не назвала, было бы чужим.

    Любой отказ — `CensusError` ДО первой записи: документ либо изменён целиком, либо не изменён
    вовсе. `suite_root` — каталог суиты (`tests/`), от которого разрешаются ссылки.
    """
    record = _resolve_identity(records, identity)
    row = _registry_rows(document).get(record.identity)
    if row is None:
        raise CensusError(f"тождество `{record.identity}` без строки реестра — засейте реестр")
    if record.phase != DECISION_SCOPE_PHASE:
        raise CensusError(
            f"`{record.identity}` вне области решений (D-02, фаза {DECISION_SCOPE_PHASE}): "
            f"мера покрытия там не пишется"
        )
    coverage = _coverage_fields(
        record.identity, disposition, rules, coverage_note, _rule_pairs(row), suite_root,
    )
    permit_fields = _permit_uncovered_fields(document, row, disposition, permit_uncovered)
    successors = _successors(records, record, list(superseded_by), known_plans)

    updated = {
        field: value
        for field, value in row.items()
        if field
        not in (UNRESOLVED_REASON_FIELD, PERMIT_SCOPE_FIELD, COVERAGE_NOTE_FIELD, SUPERSEDED_BY_FIELD)
        and field not in permit_fields
    }
    updated.update(coverage)
    if successors:
        updated[SUPERSEDED_BY_FIELD] = RULE_SEPARATOR.join(successors)
    updated.update({field: value for field, value in permit_fields.items() if value is not None})
    ordered = _ordered(updated)
    position = next(index for index, item in enumerate(document["rows"]) if item is row)
    document["rows"][position] = ordered
    return ordered


def _permit_uncovered_fields(
    document: Mapping, row: Mapping, disposition: str, permit_uncovered: bool
) -> dict:
    """Поля разрешения непокрытой части, которые запись ставит (значение) или снимает (`None`).

    Флаг ставит `permit_scope_uncovered` = класс строки и отказывает, если диспозиция не
    частичная или ветвь ответа владельца по классу не `permit-class`. Без флага поле снимается;
    но частичная строка разрешённого класса без флага — отказ: запись оставила бы остаток её
    предмета не закрытым ничем, и гейт назвал бы строку. Отказ поднимается ДО первой записи.
    """
    klass = str(row.get("class"))
    branch = _branch_by_class(document, phase=str(row.get("phase"))).get(klass)
    permitted_class = branch == PERMIT_CLASS_BRANCH
    identity = f"{row.get('plan')}#{row.get('index')}"
    # Разрешение строки (план 15-32): запись блока `row_decisions` с областью = тождество.
    permitted_row = identity in _row_permits(document)
    if permit_uncovered:
        if disposition != PARTIALLY_ENFORCED:
            raise CensusError(
                f"`{identity}`: `{PERMIT_SCOPE_UNCOVERED_FIELD}` только у `{PARTIALLY_ENFORCED}`, "
                f"а записывается `{disposition}` — у полной непокрытой части нет"
            )
        if permitted_class:
            return {PERMIT_SCOPE_UNCOVERED_FIELD: klass}
        if permitted_row:
            if row.get("verification") == DECLARED_RULE_VERIFICATION:
                raise CensusError(
                    f"`{identity}`: `verification: {DECLARED_RULE_VERIFICATION}` — разрешения "
                    f"строки по такому запрету нет (D-05)"
                )
            return {PERMIT_SCOPE_UNCOVERED_FIELD: identity}
        raise CensusError(
            f"`{identity}`: класс `{klass}` получил ветвь `{branch}`, а не "
            f"`{PERMIT_CLASS_BRANCH}`, и записи `{PERMIT_ROW_BRANCH}` блока `{ROW_DECISIONS_KEY}` "
            f"с этой областью нет — разрешения остатка владелец не давал"
        )
    if disposition == PARTIALLY_ENFORCED and (permitted_class or permitted_row):
        raise CensusError(
            f"`{identity}`: частичная строка с разрешённым остатком (класс `{klass}` или запись "
            f"блока `{ROW_DECISIONS_KEY}`) без `{PERMIT_SCOPE_UNCOVERED_FIELD}` — передайте "
            f"`--permit-uncovered`, иначе остаток её предмета не закрыт ничем"
        )
    return {PERMIT_SCOPE_UNCOVERED_FIELD: None}


def _successors(
    records: list[ProhibitionRecord],
    record: ProhibitionRecord,
    items: list[str],
    known_plans: Iterable[str] | None,
) -> list[str]:
    """Перечень преемников формулировки в записанной форме; любой негодный — `CensusError`.

    Номер плана `ФАЗА-ПЛАН` обязан быть номером файла плана; тождество — найтись в переписи
    (`_resolve_identity`: полный путь либо уникальный хвост) и не быть самой строкой. Пустой
    элемент и повтор — отказ. Тождество пишется хвостом файла плана с индексом.
    """
    if known_plans is not None:
        plans = frozenset(known_plans)
    elif any(PLAN_NUMBER_FORM.fullmatch(item.strip()) for item in items):
        plans = plan_numbers(_plan_sources(TREE_ROOT))
    else:
        plans = frozenset()
    written: list[str] = []
    for raw in items:
        item = raw.strip()
        if not item:
            raise CensusError(f"`{record.identity}`: пустой преемник в `{SUPERSEDED_BY_FIELD}`")
        if PLAN_NUMBER_FORM.fullmatch(item):
            if item not in plans:
                raise CensusError(
                    f"`{record.identity}`: преемник `{item}` — номер плана, файла которого нет"
                )
            value = item
        else:
            successor = _resolve_identity(records, item)
            if successor.identity == record.identity:
                raise CensusError(f"`{record.identity}`: строка названа своим же преемником")
            value = f"{Path(successor.identity.plan_path).name}#{successor.identity.index}"
        if value in written:
            raise CensusError(f"`{record.identity}`: преемник `{value}` назван дважды")
        written.append(value)
    return written


def record_row_permission(
    document: dict, records: list[ProhibitionRecord], identity: str
) -> dict:
    """Запись РАЗРЕШЕНИЯ СТРОКИ (план 15-32, ветвь (б) ответа владельца); возвращает строку.

    Пишет `permitted` и `permit_scope` = тождество строки — только если блок `row_decisions`
    несёт запись ветви `permit-row` с этой областью (ответ владельца записан) и строка не
    объявила `verification: test` (D-05: по такому запрету предъявляется правило, а не
    разрешение). Снимает поля, которые разрешение делает ложными: причину «неразобрано», меру
    покрытия, преемников и разрешение остатка. Блока не пишет. ⚠️ РАЗРЕШЕНИЕ НЕ ЕСТЬ СОБЛЮДЕНИЕ.
    Любой отказ — `CensusError` до первой записи.
    """
    record = _resolve_identity(records, identity)
    row = _registry_rows(document).get(record.identity)
    if row is None:
        raise CensusError(f"тождество `{record.identity}` без строки реестра — засейте реестр")
    if record.phase != DECISION_SCOPE_PHASE:
        raise CensusError(
            f"`{record.identity}` вне области решений (D-02, фаза {DECISION_SCOPE_PHASE}): "
            f"разрешение строки там не пишется"
        )
    if record.verification == DECLARED_RULE_VERIFICATION:
        raise CensusError(
            f"`{record.identity}`: `verification: {DECLARED_RULE_VERIFICATION}` — по такому "
            f"запрету предъявляется правило, а не разрешение (D-05)"
        )
    if str(record.identity) not in _row_permits(document):
        raise CensusError(
            f"`{record.identity}`: записи `{PERMIT_ROW_BRANCH}` блока `{ROW_DECISIONS_KEY}` с этой "
            f"областью нет — разрешение строки ставит только записанный ответ владельца"
        )
    dropped = (
        UNRESOLVED_REASON_FIELD,
        RULE_NAME_FIELD,
        RULE_SITE_FIELD,
        COVERAGE_NOTE_FIELD,
        SUPERSEDED_BY_FIELD,
        PERMIT_SCOPE_UNCOVERED_FIELD,
    )
    updated = {field: value for field, value in row.items() if field not in dropped}
    updated["disposition"] = PERMITTED
    updated[PERMIT_SCOPE_FIELD] = str(record.identity)
    ordered = _ordered(updated)
    position = next(index for index, item in enumerate(document["rows"]) if item is row)
    document["rows"][position] = ordered
    return ordered


# --- исторические сети ------------------------------------------------------------
#
# Четыре сети, давшие на 57 планах Фазы 10 четыре числа (374 / 76 / 57 / 38; критерий 6 ROADMAP
# называет их предметом расхождения). Прибор их ВОСПРОИЗВОДИТ и раскладывает каждую на
# слагаемые: это доказывает СОГЛАСИЕ прибора с тем множеством, которое сеть измеряет, и умение
# это множество назвать, — а не верность сети. Сеть считает СТРОКИ файла целиком (шапка и
# тело), как `grep` по склеенным файлам.
#
# ⚠️ СЛАГАЕМЫЕ СНИМАЮТСЯ НЕЗАВИСИМО ОТ ЧИСЛА СЕТИ: элементы блоков — разбором шапки, тело плана
# и проза шапки — счётом строк. Остатка «число сети минус известное» среди слагаемых НЕТ: он
# сошёлся бы всегда. Равенство суммы слагаемых числу сети есть проверка, а не определение.

HISTORIC_PHASE = "10"
HISTORIC_PROHIBITIONS_KEY_LINE = re.compile(r"\s*prohibitions:")
HISTORIC_VERIFICATION_TEST_TEXT = "verification: test"
HISTORIC_VERIFICATION_TEST_KEY_LINE = re.compile(r"\s*(?:- )?verification:\s*test\s*$")
HISTORIC_PROSE_MARKERS = re.compile(r"MUST NOT|НЕ ДОЛЖ|ЗАПРЕЩ")

# Имена слагаемых — одно место на прибор; на них ссылаются правила согласия модуля теста.
ADDEND_CENSUS = "элементы переписи"
ADDEND_DASH_ELSEWHERE = "элементы переписи с дефисом на чужом ключе"
ADDEND_TRUTHS_STATEMENT_FIRST = "элементы truths с дефисом на формулировке"
ADDEND_ASSUMPTIONS_STATEMENT_FIRST = "элементы assumptions с дефисом на формулировке"
ADDEND_BODY_LINES = "строки тела плана"
ADDEND_VERIFICATION_TEST_CENSUS = "элементы переписи с `verification: test`"
ADDEND_VERIFICATION_TEST_TRUTHS = "элементы truths с `verification: test`"
ADDEND_VERIFICATION_TEST_ASSUMPTIONS = "элементы assumptions с `verification: test`"
ADDEND_VERIFICATION_TEST_FRONTMATTER_PROSE = "упоминания фразы в прозе шапки"
ADDEND_VERIFICATION_TEST_BODY_PROSE = "упоминания фразы в теле плана"
ADDEND_PLANS_WITH_BLOCK = "планы с блоком `must_haves.prohibitions` (блоки, а не элементы)"
ADDEND_MARKERS_CENSUS = "элементы переписи с маркером"
ADDEND_MARKERS_TRUTHS = "элементы truths с маркером"
ADDEND_MARKERS_ASSUMPTIONS = "элементы assumptions с маркером"

ADD, SUBTRACT = 1, -1


@dataclass(frozen=True)
class HistoricNet:
    """Историческая сеть: образец, число и слагаемые «знак, имя, величина».

    Знак хранится отдельно от величины: вычитаемое слагаемое, равное нулю, остаётся
    ВЫЧИТАЕМЫМ — его имя говорит, что сеть теряет такие элементы, даже когда их ноль.
    """

    pattern: str
    count: int
    addends: tuple[tuple[int, str, int], ...]

    @property
    def addends_total(self) -> int:
        return sum(sign * value for sign, _, value in self.addends)

    def addend(self, name: str) -> int:
        return next(value for _, label, value in self.addends if label == name)


def historic_sources(sources: Mapping[str, str]) -> dict[str, str]:
    """Подмножество вселенной — планы Фазы 10, на которых сняты четыре исторические сети."""
    return {path: text for path, text in sources.items() if phase_of(path) == HISTORIC_PHASE}


def _split_frontmatter(text: str) -> tuple[list[str], list[str]]:
    """Строки шапки (с ограждениями) и строки тела. Файл без шапки — всё тело."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != FRONTMATTER_FENCE:
        return [], lines
    for position in range(1, len(lines)):
        if lines[position].strip() == FRONTMATTER_FENCE:
            return lines[: position + 1], lines[position + 1 :]
    return lines, []


def _element_text(element) -> str:
    if isinstance(element, dict):
        return str(element.get(STATEMENT_KEY, ""))
    return str(element)


def _verification_test(elements: Iterable) -> int:
    return sum(
        1
        for element in elements
        if isinstance(element, dict)
        and str(element.get(VERIFICATION_KEY)) == DECLARED_RULE_VERIFICATION
    )


def _with_markers(elements: Iterable) -> int:
    return sum(1 for element in elements if HISTORIC_PROSE_MARKERS.search(_element_text(element)))


def historic_nets(sources: Mapping[str, str]) -> list[HistoricNet]:
    """Четыре исторические сети над поданными исходниками — со слагаемыми расхождения."""
    records = census(sources)
    parsed = [_frontmatter(sources[path]) for path in sorted(sources)]
    split = [_split_frontmatter(sources[path]) for path in sorted(sources)]

    def elements(block: str) -> list:
        return [item for frontmatter in parsed for item in _block_elements(frontmatter, block)]

    prohibitions = elements(PROHIBITIONS_BLOCK)
    truths = elements(TRUTHS_BLOCK)
    assumptions = elements(ASSUMPTIONS_BLOCK)

    def frontmatter_lines(predicate) -> int:
        return sum(1 for head, _ in split for line in head if predicate(line))

    def body_lines(predicate) -> int:
        return sum(1 for _, body in split for line in body if predicate(line))

    def all_lines(predicate) -> int:
        return frontmatter_lines(predicate) + body_lines(predicate)

    def is_statement(line: str) -> bool:
        return bool(NAIVE_STATEMENT_LINE.match(line))

    def is_prohibitions_key(line: str) -> bool:
        return bool(HISTORIC_PROHIBITIONS_KEY_LINE.match(line))

    def is_verification_test(line: str) -> bool:
        return HISTORIC_VERIFICATION_TEST_TEXT in line

    def is_verification_test_prose(line: str) -> bool:
        return is_verification_test(line) and not HISTORIC_VERIFICATION_TEST_KEY_LINE.match(line)

    def has_marker(line: str) -> bool:
        return bool(HISTORIC_PROSE_MARKERS.search(line))

    plans_with_block = sum(
        1 for frontmatter in parsed if PROHIBITIONS_BLOCK in (frontmatter.get(MUST_HAVES) or {})
    )
    return [
        HistoricNet(
            pattern=r"^\s*- statement:",
            count=all_lines(is_statement),
            addends=(
                (ADD, ADDEND_CENSUS, len(records)),
                (
                    SUBTRACT,
                    ADDEND_DASH_ELSEWHERE,
                    sum(1 for record in records if record.first_key != STATEMENT_KEY),
                ),
                (ADD, ADDEND_TRUTHS_STATEMENT_FIRST, _statement_first(truths)),
                (ADD, ADDEND_ASSUMPTIONS_STATEMENT_FIRST, _statement_first(assumptions)),
                (ADD, ADDEND_BODY_LINES, body_lines(is_statement)),
            ),
        ),
        HistoricNet(
            pattern=HISTORIC_VERIFICATION_TEST_TEXT,
            count=all_lines(is_verification_test),
            addends=(
                (ADD, ADDEND_VERIFICATION_TEST_CENSUS, _verification_test(prohibitions)),
                (ADD, ADDEND_VERIFICATION_TEST_TRUTHS, _verification_test(truths)),
                (ADD, ADDEND_VERIFICATION_TEST_ASSUMPTIONS, _verification_test(assumptions)),
                (
                    ADD,
                    ADDEND_VERIFICATION_TEST_FRONTMATTER_PROSE,
                    frontmatter_lines(is_verification_test_prose),
                ),
                (ADD, ADDEND_VERIFICATION_TEST_BODY_PROSE, body_lines(is_verification_test)),
            ),
        ),
        HistoricNet(
            pattern=r"^\s*prohibitions:",
            count=all_lines(is_prohibitions_key),
            addends=(
                (ADD, ADDEND_PLANS_WITH_BLOCK, plans_with_block),
                (ADD, ADDEND_BODY_LINES, body_lines(is_prohibitions_key)),
            ),
        ),
        HistoricNet(
            pattern=HISTORIC_PROSE_MARKERS.pattern,
            count=all_lines(has_marker),
            addends=(
                (ADD, ADDEND_MARKERS_CENSUS, _with_markers(prohibitions)),
                (ADD, ADDEND_MARKERS_TRUTHS, _with_markers(truths)),
                (ADD, ADDEND_MARKERS_ASSUMPTIONS, _with_markers(assumptions)),
                (ADD, ADDEND_BODY_LINES, body_lines(has_marker)),
            ),
        ),
    ]


def _terms(addends) -> str:
    terms = []
    for position, (sign, name, value) in enumerate(addends):
        prefix = "" if position == 0 and sign == ADD else ("+ " if sign == ADD else "− ")
        terms.append(f"{prefix}{value} {name}")
    return " ".join(terms)


def reconcile_lines(sources: Mapping[str, str]) -> list[str]:
    """Таблица сличения «сеть → число → чем отличается от переписи», по строке на сеть."""
    # ЛЕТОПИСЬ ОТБОРА (план 16-01, 2026-10-08): до плана 16-01 отбор был "все, кроме Фазы 15"
    # (`phase_of(path) != "15"`) — верно, пока Фаза 15 была последней; планы фазы 16 вошли бы
    # в "до Фазы 15" и сдвинули числа (`148 == 142`, `663 != 650`); отбор теперь по номеру, как
    # у `through_fixed_set`.
    before = {
        path: text
        for path, text in sources.items()
        if _phase_number_of(path) < int(FIXED_SET_PHASE)
    }
    lines = [
        "| Сеть | Множество | Число | Слагаемые расхождения с переписью |",
        "|---|---|---:|---|",
    ]
    universes = (
        ("веха без планов Фазы 15", before),
        (
            f"веха по план {FIXED_SET_PHASE}-{FIXED_SET_LAST_PLAN} включительно",
            through_fixed_set(sources),
        ),
        ("веха целиком", sources),
    )
    for label, universe in universes:
        parts = decomposition(universe)
        lines.append(
            f"| разбор блока `must_haves.prohibitions` | {label}, планов {len(universe)} | "
            f"{parts.prohibitions} | целевое множество — перепись |"
        )
        addends = (
            (ADD, ADDEND_CENSUS, parts.prohibitions),
            (SUBTRACT, ADDEND_DASH_ELSEWHERE, parts.first_key_elsewhere),
            (ADD, ADDEND_TRUTHS_STATEMENT_FIRST, parts.truths),
            (ADD, ADDEND_ASSUMPTIONS_STATEMENT_FIRST, parts.assumptions),
        )
        lines.append(
            f"| `^\\s*- statement:` | {label}, планов {len(universe)} | {parts.line_net} | "
            f"{_terms(addends)} = {parts.reconstructed} |"
        )
    phase_10 = historic_sources(sources)
    for net in historic_nets(phase_10):
        pattern = net.pattern.replace("|", "\\|")
        lines.append(
            f"| `{pattern}` | Фаза 10, планов {len(phase_10)} | {net.count} | "
            f"{_terms(net.addends)} = {net.addends_total} |"
        )
    return lines


# --- черновая разбивка по классам ---------------------------------------------------
#
# ⚠️ ЧЕРНОВИК, А НЕ КЛАССИФИКАТОР. Замер разведки (15-RESEARCH.md Ф-04) на восьми классах: 139
# запретов из 321 попадают в два и более класса, 64 — ни в один, и «первое совпадение
# выигрывает» делает класс функцией ПОРЯДКА правил в этом перечне: переставьте два правила — и
# `permit_scope` сотни запретов сменит имя. Поэтому функция ниже возвращает ВСЕ классы-кандидаты
# (в порядке имён, чтобы и порядок вывода не зависел от порядка правил), класс записывается в
# реестр ЧТЕНИЕМ формулировки один раз, а принуждающая половина прибора этот раздел не
# импортирует и не зовёт. Имена классов — те же, что в `PROHIBITION_CLASSES` модуля теста;
# расхождение имён видно в выводе `--draft-classes` как класс реестра вне всех кандидатов.

DECISION_SCOPE_PHASE = "10"

PRODUCT_INVARIANT = "product-invariant"
PROHIBITION_CLASSES = frozenset({
    PRODUCT_INVARIANT,
    "vendored-runtime-and-dependencies",
    "plan-file-scope",
    "work-owned-elsewhere",
    "record-immutability",
    "superseded-text-kept",
    "self-certification",
    "requirement-flag",
    "owner-decision-reserved",
    "gate-integrity",
    "live-environment-safety",
})

DRAFT_CLASS_PATTERNS: dict[str, re.Pattern] = {
    "gate-integrity": re.compile(
        r"правил|контрол|вакуум|литерал|объявленн\w* числ|подгон|pytest\.skip|синтетик|"
        r"констант|подмен\w* \w*\s?рантайм|D-33|зелен|зелён|изъяти|вселенн",
        re.IGNORECASE,
    ),
    "live-environment-safety": re.compile(
        r"посев|DATABASE_URL|боев\w* баз|live_dom_uat|\bпрод\b|стенд", re.IGNORECASE
    ),
    "owner-decision-reserved": re.compile(
        r"решени\w* владельц|владел\w* вехи|не принимается внутри|имя принявшего|не сочиняется|"
        r"запер|решени\w* вехи|решение уровня вехи|ветв\w* не предлагается|D-01|D-11|D-13",
        re.IGNORECASE,
    ),
    "plan-file-scope": re.compile(
        r"этим планом|настоящим планом|files_modified|`app/|app\.css|не правится ни на|"
        r"не правятся ни на|не трогается|не трогаются",
        re.IGNORECASE,
    ),
    "product-invariant": re.compile(
        r"оптимистичн|панел|плашк|заготовк|уведомлен|notice|гард|фокус|селектор|"
        r"идентификатор|скоуп|x-data|hx-on|hx-confirm|T-\d\d-\d\d|WR-04|отказ",
        re.IGNORECASE,
    ),
    "record-immutability": re.compile(
        r"исполненн\w* план|сводк|\.planning/research|ROADMAP|роадмап|CONTEXT\.md|реестр\w* окон|"
        r"PROHIBITIONS-SUBJECT|задним числом|переписанн\w* истори",
        re.IGNORECASE,
    ),
    "requirement-flag": re.compile(
        r"FORM-06|REQUIREMENTS\.md|требовани\w* не помечается|отмечается выполненным",
        re.IGNORECASE,
    ),
    "self-certification": re.compile(
        r"UAT|отметк|терминальн|самозаверен|вердикт|VERIFICATION|гэп|G-10-7|обход",
        re.IGNORECASE,
    ),
    "superseded-text-kept": re.compile(
        r"вычёркива|вычеркива|стира|опровергнут|D-30/D-32|летопис", re.IGNORECASE
    ),
    "vendored-runtime-and-dependencies": re.compile(
        r"вендорен|htmx\.min|alpine\.min|строки JS|зависимост|build-шаг|playwright|selenium",
        re.IGNORECASE,
    ),
    "work-owned-elsewhere": re.compile(
        r"Фаз[еыаи] 1[15]|отложен|предсуществующ|IN-0\d|UI-\d|не чинится|не чинятся|"
        r"не втягивается|перемаршрутиз|владел\w* котор",
        re.IGNORECASE,
    ),
}


def _draft_class_candidates(record: ProhibitionRecord) -> tuple[str, ...]:
    """ВСЕ классы-кандидаты формулировки по ключевым словам — в порядке имён, а не правил."""
    return tuple(
        name
        for name in sorted(DRAFT_CLASS_PATTERNS)
        if DRAFT_CLASS_PATTERNS[name].search(record.statement)
    )


def _decision_scope(records: Iterable[ProhibitionRecord]) -> list[ProhibitionRecord]:
    return [record for record in records if record.phase == DECISION_SCOPE_PHASE]


# --- карточки ручного разбора Фазы 23 ------------------------------------------------

REVIEW_PHASE_DIR = f"{LIVE_PHASES_DIR}/23-razbor-reestra-zapretov"
# Включительные границы. None означает полный остаток фазы.
REVIEW_BATCH_ENDS = (
    ("02", 9, 6), ("03", 9, 15), ("04", 11, 12), ("05", 14, None),
    ("06", 15, None), ("07", 16, 28), ("08", 16, 48), ("09", 18, None),
    ("10", 20, None), ("11", 23, None),
)
REVIEW_BATCH_IDS = ("01", *(batch_id for batch_id, _, _ in REVIEW_BATCH_ENDS))
DISPUTES_FILENAME = "23-DISPUTES.yaml"
OWNER_FILENAME = "23-OWNER.yaml"
ADDITIONS_FILENAME = "23-ADDITIONS.yaml"
REVIEW_SCOPE_ID = "23"
RULE_MISSING_REASON = "правила нет"
NO_CURRENT_EXAMPLE = "нет текущего примера"
REQUIRE_ENFORCEMENT_BRANCH = "require-enforcement"
ROW_BY_ROW_BRANCH = "row-by-row"
REVIEW_CLASS_BRANCHES = (PERMIT_CLASS_BRANCH, REQUIRE_ENFORCEMENT_BRANCH, ROW_BY_ROW_BRANCH)
GROUP_COVERAGE_FIELDS = (
    "behavior", "disposition", "rules", "sites", COVERAGE_NOTE_FIELD, UNRESOLVED_REASON_FIELD,
)


def _review_phase_dir(root: Path) -> Path:
    live = root / REVIEW_PHASE_DIR
    archived = root / V23_ARCHIVED_PHASES_DIR / live.name
    if archived.is_dir():
        if live.is_dir():
            raise CensusError(f"`{live.name}`: материалы разбора найдены в двух каталогах")
        return archived
    return live


def _batch_id(record: ProhibitionRecord) -> str | None:
    path = record.identity.plan_path
    phase = _phase_number_of(path)
    if phase == int(HISTORIC_PHASE):
        return None
    plan = plan_number_of(path)
    if (phase, plan) == (23, 1):
        return "01"
    for batch_id, last_phase, last_plan in REVIEW_BATCH_ENDS:
        if phase < last_phase or (phase == last_phase and (last_plan is None or plan <= last_plan)):
            return batch_id
    raise CensusError(f"{record.identity}: за пределами партий Фазы 23")


def _read_review_yaml(path: Path) -> dict:
    try:
        with path.open(encoding="utf-8") as source:
            document = yaml.load(source, Loader=_ReviewLoader)  # noqa: S506 — безопасный загрузчик
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise CensusError(f"{path.name}: {error}") from error
    if not isinstance(document, dict):
        raise CensusError(f"{path.name}: верхний уровень должен быть отображением YAML")
    return document


def _review_text(fields: Mapping, field: str) -> str:
    value = fields.get(field)
    if not isinstance(value, str) or not value.strip():
        raise CensusError(f"`{field}` должно быть непустой строкой")
    return value


def _verify_owner_proposal(root: Path, response: Mapping) -> None:
    relative = Path(REVIEW_PHASE_DIR) / OWNER_FILENAME
    commit = _review_text(response, "proposal_commit")
    if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit):
        raise CensusError(f"{OWNER_FILENAME}: неверный `proposal_commit`")
    digest = _review_text(response, "proposal_sha256")
    try:
        proposal, heading, _ = (_review_phase_dir(root) / OWNER_FILENAME).read_bytes().partition(b"\nresponse:")
        committed = subprocess.run(
            ["git", "show", f"{commit}^{{commit}}:{relative.as_posix()}"],
            cwd=root, capture_output=True, check=False,
        )
    except OSError as error:
        raise CensusError(f"{OWNER_FILENAME}: {error}") from error
    proposal += b"\n"
    if not heading or hashlib.sha256(proposal).hexdigest() != digest:
        raise CensusError(f"{OWNER_FILENAME}: `proposal_sha256` расходится с байтами исходного предложения")
    if committed.returncode or committed.stdout != proposal:
        raise CensusError(f"{OWNER_FILENAME}: исходное предложение не совпадает с `proposal_commit`")


def _review_context(root: Path, logical_path: str, context: str) -> None:
    path, _, section = context.partition("#")
    suffix = Path(logical_path).relative_to(LIVE_PHASES_DIR).as_posix()
    physical_paths = {f"{directory}/{suffix}" for directory in (LIVE_PHASES_DIR, *ARCHIVED_PHASES_DIRS)}
    if path not in physical_paths:
        raise CensusError(f"`context`: нужен физический путь исходного плана, получено {path!r}")
    physical_plan = root / path
    if path == logical_path and not physical_plan.is_file():
        # Карточка сохраняет путь, по которому план наблюдали до архивации.
        archived = [
            root / directory / suffix for directory in ARCHIVED_PHASES_DIRS
            if (root / directory / suffix).is_file()
        ]
        if len(archived) == 1:
            physical_plan = archived[0]
    if not physical_plan.is_file() or not section.strip():
        raise CensusError(f"`context`: не найден файл или раздел `{context}`")
    lines = physical_plan.read_text(encoding="utf-8").splitlines()
    line_range = re.fullmatch(r"L([1-9][0-9]*)(?:-L([1-9][0-9]*))?", section)
    if line_range:
        first, last = line_range.groups()
        if 1 <= int(first) <= int(last or first) <= len(lines):
            return
    elif any(
        line.strip().lstrip("#").strip() == section and line.lstrip().startswith("#")
        or line.strip() in (f"<{section}>", f"<name>{section}</name>")
        for line in lines
    ):
        return
    raise CensusError(f"`context`: раздел `{section}` не найден в `{path}`")


def _review_card(
    root: Path, row: Mapping, record: ProhibitionRecord, registered: Mapping,
) -> None:
    allowed = {
        "plan", "index", "statement_digest", "quote", "context", "rationale",
        "class", "candidates", "recommendation", "evidence",
    }
    if unknown := sorted(row.keys() - allowed):
        raise CensusError(f"недопустимые поля карточки: {unknown}")
    if row.get("statement_digest") != record.digest or (
        row.get("statement_digest") != registered.get("statement_digest")
    ):
        raise CensusError("`statement_digest` не совпадает с переписью и реестром")
    if row.get("quote") != record.statement:
        raise CensusError("`quote` не совпадает с полным текстом запрета")
    _review_text(row, "rationale")
    _review_context(root, record.identity.plan_path, _review_text(row, "context"))
    if "class" in row:
        if _review_text(row, "class") not in PROHIBITION_CLASSES:
            raise CensusError(f"неизвестный `class`: {row['class']!r}")
        if "candidates" in row or "recommendation" in row:
            raise CensusError("`class` нельзя совмещать с `candidates` или `recommendation`")
        return
    candidates = row.get("candidates")
    if not (
        isinstance(candidates, list)
        and len(candidates) == 2
        and all(isinstance(item, str) and item in PROHIBITION_CLASSES for item in candidates)
        and candidates[0] != candidates[1]
        and PRODUCT_INVARIANT in candidates
    ):
        raise CensusError("`candidates`: нужны два разных класса, включая product-invariant")
    if row.get("recommendation") not in candidates:
        raise CensusError("`recommendation` должна называть один из `candidates`")


def _evidence_rule_pairs(evidence: Mapping) -> list[tuple[str, str]]:
    return [(rule.rpartition(RULE_REFERENCE_SEPARATOR)[2], site)
            for rule, site in zip(evidence.get("rules", []), evidence.get("sites", []), strict=True)]


def _review_evidence(
    root: Path, evidence: object, recorded: list[tuple[str, str]] | None = None,
    *, historic_measurement: bool = False,
) -> None:
    """Проверить форму замера и снять текущие координаты названных правил."""
    if not isinstance(evidence, dict):
        raise CensusError("`evidence` должно быть отображением с результатом поиска")
    for field in ("behavior", "search", "finding"):
        _review_text(evidence, field)
    disposition = _review_text(evidence, "disposition")
    fields = {"behavior", "search", "finding", "disposition"}
    if disposition == SEED_DISPOSITION:
        fields.add(UNRESOLVED_REASON_FIELD)
    elif disposition in COVERAGE_DISPOSITIONS:
        fields.update(("rules", "sites"))
        if disposition == PARTIALLY_ENFORCED:
            fields.add(COVERAGE_NOTE_FIELD)
    else:
        raise CensusError(f"недопустимая диспозиция `evidence`: {disposition!r}")
    if unknown := sorted(evidence.keys() - fields):
        raise CensusError(f"недопустимые поля `evidence` для {disposition}: {unknown}")
    if disposition == SEED_DISPOSITION:
        if evidence.get(UNRESOLVED_REASON_FIELD) != RULE_MISSING_REASON:
            raise CensusError(f"`unresolved_reason` должно быть «{RULE_MISSING_REASON}»")
        return
    if disposition == PARTIALLY_ENFORCED:
        _review_text(evidence, COVERAGE_NOTE_FIELD)

    rules = evidence.get("rules")
    if not isinstance(rules, list) or not rules:
        raise CensusError("`rules`: нужен непустой список ссылок на тесты")
    suite_root = root.resolve() / "tests"
    for reference in rules:
        if not isinstance(reference, str) or not re.fullmatch(r"tests/.+\.py::test_\w+", reference):
            raise CensusError(f"`rules`: нужна ссылка `tests/…py::test_…`, получено {reference!r}")
        source = Path(reference.rpartition(RULE_REFERENCE_SEPARATOR)[0])
        try:
            within_suite = (root / source).resolve().is_relative_to(suite_root)
        except (OSError, RuntimeError, ValueError) as error:
            raise CensusError(f"`rules`: невозможно прочитать ссылку `{reference}`") from error
        if ".." in source.parts or not within_suite:
            raise CensusError(f"`rules`: ссылка `{reference}` должна оставаться внутри tests/")
    if historic_measurement:
        # У разрешённой строки реестра нет rule_site. Карточка сохраняет день замера,
        # но правило по-прежнему должно существовать в том же файле тестов.
        sites = evidence.get("sites")
        if not isinstance(sites, list) or len(sites) != len(rules):
            raise CensusError("`sites`: нужны координаты для всех правил")
        for rule, site in zip(rules, sites, strict=True):
            path = rule.rpartition(RULE_REFERENCE_SEPARATOR)[0]
            if not isinstance(site, str) or not re.fullmatch(rf"{re.escape(path)}:[1-9][0-9]*", site):
                raise CensusError(f"`sites`: неверная координата правила {rule}")
        recorded = _evidence_rule_pairs(evidence)
    sites = [site for _, site in _measured_rules(rules, recorded or [], suite_root, strict_test=True)]
    if evidence.get("sites") != sites:
        raise CensusError(f"`sites`: ожидаются координаты правил по порядку: {sites}")


def _review_batch(
    root: Path,
    batch_id: str,
    records: Iterable[ProhibitionRecord],
    registry: Mapping[ProhibitionIdentity, dict],
    *,
    require_evidence: bool = False,
) -> dict[ProhibitionIdentity, dict]:
    """Прочитать одну карточку на каждое тождество партии и сверить её с источниками."""
    if batch_id not in REVIEW_BATCH_IDS:
        raise CensusError(f"неизвестная партия `{batch_id}`, допустимы 01…11")
    path = _review_phase_dir(root) / f"23-BATCH-{batch_id}.yaml"
    document = _read_review_yaml(path)
    if document.keys() != {"rows"} or not isinstance(document["rows"], list):
        raise CensusError(f"{path.name}: ожидается только поле `rows` со списком карточек")
    expected = {record.identity: record for record in records if _batch_id(record) == batch_id}
    cards: dict[ProhibitionIdentity, dict] = {}
    for position, row in enumerate(document["rows"]):
        if problem := _registry_row_problem(row):
            raise CensusError(f"{path.name}, позиция {position}: {problem}")
        identity = ProhibitionIdentity(row["plan"], row["index"])
        if identity.index < 0:
            raise CensusError(f"{path.name}: {identity}: `index` должен быть неотрицательным")
        if identity in cards:
            raise CensusError(f"{path.name}: {identity} записано дважды")
        if identity not in expected or identity not in registry:
            raise CensusError(f"{path.name}: {identity} вне партии {batch_id} или реестра")
        try:
            _review_card(root, row, expected[identity], registry[identity])
            needs_proof = "candidates" in row or row.get("class") == PRODUCT_INVARIANT
            if "evidence" in row or (require_evidence and needs_proof):
                saved = registry[identity]
                _review_evidence(root, row.get("evidence"), _rule_pairs(saved),
                                 historic_measurement=saved.get("disposition") == PERMITTED)
        except CensusError as error:
            raise CensusError(f"{path.name}: {identity}: {error}") from error
        cards[identity] = row
    if missing := sorted(expected.keys() - cards.keys()):
        raise CensusError(
            f"{path.name}: отсутствуют карточки:\n"
            + "\n".join(f"  {identity}" for identity in missing)
        )
    if not cards:
        raise CensusError(f"{path.name}: партия пуста")
    return cards


def _review_union(
    root: Path,
    records: list[ProhibitionRecord],
    registry: Mapping[ProhibitionIdentity, dict],
) -> dict[ProhibitionIdentity, dict]:
    """Проверить все партии с доказательствами и точную кратность каждого тождества."""
    expected = Counter(record.identity for record in records if record.phase != HISTORIC_PHASE)
    counts: Counter[ProhibitionIdentity] = Counter()
    cards: dict[ProhibitionIdentity, dict] = {}
    for batch_id in REVIEW_BATCH_IDS:
        batch = _review_batch(root, batch_id, records, registry, require_evidence=True)
        counts.update(batch.keys())
        cards.update(batch)
    if counts != expected or any(count != 1 for count in expected.values()):
        changed = sorted(
            identity for identity in counts.keys() | expected.keys()
            if counts[identity] != expected[identity] or expected[identity] != 1
        )
        details = "\n".join(
            f"  {identity}: в партиях {counts[identity]}, в переписи {expected[identity]}"
            for identity in changed
        )
        raise CensusError(f"кратности тождеств вне Фазы {HISTORIC_PHASE}:\n{details}")
    return cards


def _review_list(fields: Mapping, field: str) -> list:
    value = fields.get(field)
    if not isinstance(value, list):
        raise CensusError(f"`{field}` должно быть списком")
    return value


def _review_mapping(value: object, field: str) -> dict:
    if not isinstance(value, dict):
        raise CensusError(f"`{field}` должно быть отображением YAML")
    return value


def _review_answer(value: object, field: str) -> dict:
    answer = _review_mapping(value, field)
    for name in ("by", "source", "quote"):
        _review_text(answer, name)
    at = _review_text(answer, "at")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}.*", at):
        raise CensusError("`at`: нужны дата и время в ISO 8601")
    try:
        datetime.fromisoformat(at)
    except ValueError as error:
        raise CensusError("`at`: неверная дата или время в ISO 8601") from error
    return answer


def _review_cases(
    root: Path,
    cards: Mapping[ProhibitionIdentity, dict],
    document: Mapping,
    *,
    resolved: bool,
) -> dict[ProhibitionIdentity, str]:
    """Сверить группы с переданными карточками, включая группы будущих дополнений."""
    candidates = {str(identity): identity for identity, card in cards.items() if "candidates" in card}
    classes = {identity: card["class"] for identity, card in cards.items() if "class" in card}
    group_ids: set[str] = set()
    seen: set[str] = set()
    for group_value in _review_list(document, "groups"):
        group = _review_mapping(group_value, "groups")
        group_id = _review_text(group, "id")
        if group_id in group_ids:
            raise CensusError(f"группа {group_id!r} записана дважды")
        group_ids.add(group_id)
        try:
            members = _review_list(group, "members")
            if not members:
                raise CensusError("`members`: нужен хотя бы один спорный ключ")
            pair = _review_list(group, "candidates")
            if len(pair) != 2 or not all(isinstance(name, str) for name in pair):
                raise CensusError("`candidates`: нужна пара классов")
            if group.get("recommendation") not in pair:
                raise CensusError("`recommendation` должна называть один из `candidates`")
            _review_text(group, "rationale")
            behavior = _review_text(group, "behavior")
            evidence = _review_mapping(group.get("evidence"), "evidence")
            if evidence.get("behavior") != behavior:
                raise CensusError("`behavior` должно совпадать с поведением в `evidence`")
            for member_value in members:
                member = _review_mapping(member_value, "members")
                key = _review_text(member, "key")
                if key not in candidates:
                    raise CensusError(f"{key}: нет спорной карточки")
                if key in seen:
                    raise CensusError(f"{key}: записано дважды")
                identity = candidates[key]
                card = cards[identity]
                for field, card_field in (
                    ("digest", "statement_digest"), ("quote", "quote"), ("context", "context"),
                ):
                    if member.get(field) != card[card_field]:
                        raise CensusError(f"{key}: `{field}` не совпадает с карточкой")
                if set(pair) != set(card["candidates"]):
                    raise CensusError(f"{key}: `candidates` не совпадает с карточкой")
                for field in GROUP_COVERAGE_FIELDS:
                    if evidence.get(field) != card["evidence"].get(field):
                        raise CensusError(f"{key}: `evidence.{field}` не совпадает с карточкой")
                _review_evidence(root, evidence, _evidence_rule_pairs(card["evidence"]))
                seen.add(key)
            if resolved:
                keys = ", ".join(member["key"] for member in members)
                try:
                    answer = _review_answer(group.get("answer"), "answer")
                    choice = _review_text(answer, "choice")
                    if choice not in pair:
                        raise CensusError("`choice` должно называть один из `candidates`")
                except CensusError as error:
                    raise CensusError(f"{keys}: {error}") from error
                classes.update({candidates[member["key"]]: choice for member in members})
        except CensusError as error:
            raise CensusError(f"группа {group_id!r}: {error}") from error
    if missing := sorted(candidates.keys() - seen):
        raise CensusError("спорные карточки без группы:\n" + "\n".join(missing))
    return classes


def _review_class_table(document: Mapping, field: str) -> dict[str, dict]:
    table: dict[str, dict] = {}
    for value in _review_list(document, field):
        entry = _review_mapping(value, field)
        name = _review_text(entry, "class")
        if name not in PROHIBITION_CLASSES:
            raise CensusError(f"`{field}`: неизвестный класс {name!r}")
        if name in table:
            raise CensusError(f"`{field}`: класс {name!r} записан дважды")
        table[name] = entry
    if missing := sorted(PROHIBITION_CLASSES - table.keys()):
        raise CensusError(f"`{field}`: отсутствуют классы: {', '.join(missing)}")
    return table


def _review_class_branch(entry: Mapping, field: str, name: str) -> str:
    branch = _review_text(entry, field)
    if branch not in REVIEW_CLASS_BRANCHES:
        raise CensusError(f"{name}: неизвестная ветвь `{field}`: {branch!r}")
    if name == PRODUCT_INVARIANT and branch == PERMIT_CLASS_BRANCH:
        raise CensusError(f"{name}: `{field}` не допускает {PERMIT_CLASS_BRANCH} (D-08)")
    return branch


def _decision_digest(rows: Iterable[Mapping]) -> str:
    entries = sorted(
        (row["plan"], row["index"], row["statement_digest"], row["class"])
        for row in rows
    )
    return hashlib.sha256(
        json.dumps(entries, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _scoped_decisions(
    document: Mapping, *, allow_seeded: bool = False,
) -> tuple[dict[str, str], dict[tuple[str, str], dict]]:
    """Проверить непересекающиеся области и вернуть индексы по фазе и по (область, класс)."""
    rows_by_phase: dict[str, list[dict]] = {}
    for identity, row in _registry_rows(document).items():
        phase = phase_of(identity.plan_path)
        if row.get("phase") != phase:
            raise CensusError(f"{identity}: `phase` расходится с фазой плана {phase}")
        rows_by_phase.setdefault(phase, []).append(row)
    by_scope_class: dict[tuple[str, str], dict] = {}
    phases_by_scope: dict[str, tuple[str, ...]] = {}
    phase_to_scope = {HISTORIC_PHASE: HISTORIC_PHASE}
    for decision in _class_decisions(document):
        scope_fields = decision.keys() & DECISION_SCOPE_FIELDS
        fields = decision.keys() - DECISION_SCOPE_FIELDS
        if scope_fields and scope_fields != DECISION_SCOPE_FIELDS:
            raise CensusError(f"неполные поля области: {sorted(DECISION_SCOPE_FIELDS - scope_fields)}")
        scope = HISTORIC_PHASE
        if scope_fields:
            scope = _review_text(decision, "scope_id")
            phases = decision["scope_phases"]
            if scope == HISTORIC_PHASE or not (
                isinstance(phases, list) and phases
                and all(isinstance(phase, str) and phase != HISTORIC_PHASE for phase in phases)
                and phases == sorted(set(phases))
            ):
                raise CensusError(f"{scope}: недопустимые `scope_phases`: {phases!r}")
            digest = _review_text(decision, "scope_digest")
            if not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise CensusError(f"{scope}: неверный `scope_digest`")
            if phases_by_scope.setdefault(scope, tuple(phases)) != tuple(phases):
                raise CensusError(f"{scope}: разные `scope_phases` внутри области")
            for phase in phases:
                if phase_to_scope.setdefault(phase, scope) != scope:
                    raise CensusError(f"фаза {phase} включена в две области")

        if fields == PERMIT_DECISION_FIELDS:
            name = _review_text(decision, PERMIT_SCOPE_FIELD)
            if decision["permit_branch"] != PERMIT_CLASS_BRANCH:
                raise CensusError(f"{scope}/{name}: неверная ветвь `permit_branch`")
            for flag in PERMIT_SPREAD_FLAGS:
                if decision[flag] is not False:
                    raise CensusError(f"{scope}/{name}: `{flag}` должно быть false")
            for field in ("permitted_by", "permitted_on", "permit_basis"):
                _review_text(decision, field)
            if scope_fields:
                _review_class_branch(decision, "permit_branch", name)
        elif fields == OTHER_DECISION_FIELDS:
            name = _review_text(decision, DECISION_SCOPE_FIELD)
            if decision[DECISION_BRANCH_FIELD] not in (REQUIRE_ENFORCEMENT_BRANCH, ROW_BY_ROW_BRANCH):
                raise CensusError(f"{scope}/{name}: неверная ветвь `{DECISION_BRANCH_FIELD}`")
            for field in ("decided_by", "decided_on", "decision_basis", "work_addressee"):
                _review_text(decision, field)
        else:
            raise CensusError(f"{scope}: поля решения не совпадают с формой: {sorted(map(str, fields))}")
        if name not in PROHIBITION_CLASSES or (scope, name) in by_scope_class:
            raise CensusError(f"{scope}/{name}: неизвестный или повторный класс")
        by_scope_class[scope, name] = decision

    if not allow_seeded:
        if missing := sorted(rows_by_phase.keys() - phase_to_scope.keys()):
            raise CensusError(f"фазы без области решения: {', '.join(missing)}")
    if any(scope == HISTORIC_PHASE for scope, _ in by_scope_class) or (
        HISTORIC_PHASE in rows_by_phase and (not allow_seeded or phases_by_scope)
    ):
        phases_by_scope[HISTORIC_PHASE] = (HISTORIC_PHASE,)
    for scope, phases in sorted(phases_by_scope.items()):
        if scope != HISTORIC_PHASE and (unknown := sorted(set(phases) - rows_by_phase.keys())):
            raise CensusError(f"{scope}: лишние фазы в `scope_phases`: {', '.join(unknown)}")
        rows = [row for phase in phases for row in rows_by_phase.get(phase, ())]
        if allow_seeded and scope != HISTORIC_PHASE:
            rows = [row for row in rows if not (
                row.get("class") == SEED_CLASS and row.get("disposition") == SEED_DISPOSITION
            )]
        for row in rows:
            klass = row.get("class")
            if not isinstance(klass, str) or klass not in PROHIBITION_CLASSES:
                raise CensusError(f"{row['plan']}#{row['index']}: неизвестный класс {klass!r}")
            digest = row.get("statement_digest")
            if scope != HISTORIC_PHASE and (
                not isinstance(digest, str) or not re.fullmatch(rf"[0-9a-f]{{{DIGEST_LENGTH}}}", digest)
            ):
                raise CensusError(f"{row['plan']}#{row['index']}: неверный `statement_digest`")
        counts = Counter(row["class"] for row in rows)
        digest = _decision_digest(rows) if scope != HISTORIC_PHASE else None
        for name in sorted(PROHIBITION_CLASSES):
            decision = by_scope_class.get((scope, name))
            if decision is None:
                raise CensusError(f"{scope}/{name}: решение отсутствует")
            if digest is not None and decision["scope_digest"] != digest:
                raise CensusError(f"{scope}/{name}: `scope_digest` расходится с составом области")
            field = (
                "permit_covers_prohibitions" if PERMIT_SCOPE_FIELD in decision
                else "decision_covers_prohibitions"
            )
            covers = decision[field]
            if type(covers) is not int or covers != counts[name]:
                raise CensusError(f"{scope}/{name}: `{field}` {covers!r}, ожидается {counts[name]}")
    return phase_to_scope, by_scope_class


def _review_owner_rows(
    root: Path, decision: Mapping, cards: Mapping[str, dict], registry: Mapping[str, dict],
) -> None:
    name = decision["class"]
    branch = decision["branch"]
    if branch == PERMIT_CLASS_BRANCH:
        if "rows" in decision or "work_addressee" in decision:
            raise CensusError(f"{name}: {branch} допускает только разрешение класса целиком")
        return
    _review_text(decision, "work_addressee")
    if name == PRODUCT_INVARIANT and branch == REQUIRE_ENFORCEMENT_BRANCH and "rows" not in decision:
        # Обязательное доказательство по D-08 уже сверено в карточках и группах.
        return

    rows = _review_mapping(decision.get("rows", {}), "rows")
    if changed := sorted(rows.keys() ^ cards.keys()):
        raise CensusError(f"{name}: `rows` не совпадает с составом класса: {', '.join(changed)}")
    for key, evidence in rows.items():
        try:
            _review_evidence(root, evidence, _rule_pairs(registry.get(key, {})))
            if name == PRODUCT_INVARIANT:
                measured = cards[key]["evidence"]
                for field in GROUP_COVERAGE_FIELDS:
                    if evidence.get(field) != measured.get(field):
                        raise CensusError(f"D-08: evidence.{field} расходится с карточкой")
            elif evidence["disposition"] != ENFORCED:
                raise CensusError(f"`evidence.disposition`: требуется полное покрытие {ENFORCED}")
        except CensusError as error:
            raise CensusError(f"{name}: {key}: {error}") from error


def _review_owner_response(
    root: Path,
    document: Mapping,
    offers: Mapping[str, dict],
    by_class: Mapping[str, dict[str, dict]],
    registry: Mapping[str, dict],
) -> dict[str, dict]:
    response = _review_answer(document.get("response"), "response")
    if "version" in document or "version" in response:
        if _review_text(response, "version") != _review_text(document, "version"):
            raise CensusError("`response.version` не совпадает с версией предложения")
    decisions = _review_class_table(response, "decisions")
    changed_branches: dict[str, str] = {}
    for name, decision in decisions.items():
        branch = _review_class_branch(decision, "branch", name)
        _review_text(decision, "basis")
        if unknown := sorted(decision.keys() - {"class", "branch", "basis", "work_addressee", "rows"}):
            raise CensusError(f"{name}: недопустимые поля `decisions`: {unknown}")
        _review_owner_rows(root, decision, by_class[name], registry)
        if branch != offers[name]["proposal"]:
            changed_branches[name] = branch

    exceptions: dict[str, str] = {}
    for value in _review_list(response, "exceptions"):
        exception = _review_mapping(value, "exceptions")
        name = _review_text(exception, "class")
        if name not in changed_branches:
            raise CensusError(f"`exceptions`: {name}: нет изменения ветви класса")
        branch = _review_text(exception, "branch")
        if branch != changed_branches[name] or name in exceptions:
            raise CensusError(f"`exceptions`: {name}: повтор или ветвь расходится с решением")
        if unknown := sorted(exception.keys() - {"class", "branch", "keys"}):
            raise CensusError(f"{name}: недопустимые поля `exceptions`: {unknown}")
        if "keys" in exception:
            keys = _review_list(exception, "keys")
            if not all(isinstance(key, str) and key.strip() for key in keys):
                raise CensusError(f"`exceptions`: {name}: нужны строковые `keys`")
            if len(keys) != len(set(keys)) or not keys:
                raise CensusError(f"`exceptions`: {name}: пустой список или повтор в `keys`")
            decision_keys = decisions[name].get("rows", {})
            if missing := sorted(set(keys) - decision_keys.keys()):
                raise CensusError(f"`exceptions`: {name}: нет решения по {', '.join(missing)}")
        exceptions[name] = branch
    if missing := sorted(changed_branches.keys() - exceptions.keys()):
        raise CensusError(f"`exceptions`: не подтверждены изменения по классам: {', '.join(missing)}")
    return decisions


def _review_owner(
    root: Path,
    cards: Mapping[ProhibitionIdentity, dict],
    classes: Mapping[ProhibitionIdentity, str],
    document: Mapping,
    *,
    approved: bool,
    registry: Mapping[ProhibitionIdentity, dict],
) -> dict[str, dict]:
    """Сверить предложение и, для approved, отдельное подтверждение каждой ветви."""
    snapshot = _review_mapping(document.get("snapshot"), "snapshot")
    expected = {
        str(identity): {"digest": cards[identity]["statement_digest"], "class": name}
        for identity, name in classes.items()
    }
    changed = snapshot.keys() ^ expected.keys()
    changed.update(key for key in snapshot.keys() & expected.keys() if snapshot[key] != expected[key])
    if changed:
        raise CensusError("`snapshot` расходится с распределением:\n" + "\n".join(sorted(changed)))

    _review_text(document, "question")
    if "version" in document:
        _review_text(document, "version")
    offers = _review_class_table(document, "offer")
    by_class: dict[str, dict[str, dict]] = {name: {} for name in PROHIBITION_CLASSES}
    for identity, name in classes.items():
        by_class[name][str(identity)] = cards[identity]
    for name, entry in offers.items():
        _review_class_branch(entry, "proposal", name)
        current = by_class[name]
        count = entry.get("count")
        if type(count) is not int or count != len(current):
            raise CensusError(f"{name}: `count` {count!r}, ожидается {len(current)}")
        if not current:
            if entry.get("example") != NO_CURRENT_EXAMPLE:
                raise CensusError(f"{name}: `example` для нулевого класса — «{NO_CURRENT_EXAMPLE}»")
            continue
        example = _review_mapping(entry.get("example"), "example")
        key = _review_text(example, "key")
        if key not in current:
            raise CensusError(f"{name}: `example` с ключом {key} вне класса")
        for field in ("quote", "context"):
            if example.get(field) != current[key][field]:
                raise CensusError(f"{name}: `example.{field}` не совпадает с карточкой {key}")
    if approved:
        decisions = _review_owner_response(
            root, document, offers, by_class, {str(identity): row for identity, row in registry.items()},
        )
        _review_confirmation(root, document, decisions)
        return decisions
    return offers


def _review_snapshot(
    records: list[ProhibitionRecord], owner: Mapping,
) -> list[ProhibitionRecord]:
    """Выбрать исходные ключи, проверяя, что ни одна согласованная строка не изменилась."""
    snapshot = _review_mapping(owner.get("snapshot"), "snapshot")
    current = {str(record.identity): record for record in records if record.phase != HISTORIC_PHASE}
    for key, entry in snapshot.items():
        record = current.get(key)
        if record is None:
            raise CensusError(f"`snapshot`: {key}: согласованный ключ исчез или вне области")
        if not isinstance(entry, dict) or entry.get("digest") != record.digest:
            raise CensusError(f"`snapshot`: {key}: изменён или отсутствует согласованный digest")
    return [record for key, record in current.items() if key in snapshot]


def _review_approved(
    root: Path,
    records: list[ProhibitionRecord],
    registry: Mapping[ProhibitionIdentity, dict],
    owner: Mapping,
) -> tuple[dict[ProhibitionIdentity, dict], dict[ProhibitionIdentity, str], dict[str, dict]]:
    cards = _review_union(root, _review_snapshot(records, owner), registry)
    disputes = _read_review_yaml(_review_phase_dir(root) / DISPUTES_FILENAME)
    classes = _review_cases(root, cards, disputes, resolved=True)
    decisions = _review_owner(root, cards, classes, owner, approved=True, registry=registry)
    return cards, classes, decisions


def _review_additions(
    root: Path,
    records: list[ProhibitionRecord],
    registry: Mapping[ProhibitionIdentity, dict],
    owner: Mapping,
    original_cards: Mapping[ProhibitionIdentity, dict],
    decisions: Mapping[str, dict],
) -> tuple[dict[ProhibitionIdentity, dict], dict[ProhibitionIdentity, str]]:
    """Сверить точную разность и применимость первого ответа к новым ключам."""
    path = _review_phase_dir(root) / ADDITIONS_FILENAME
    document = _read_review_yaml(path)
    if document.keys() != {"owner_version", "reviewed_on", "rows", "groups"}:
        raise CensusError(f"{path.name}: нужны поля owner_version, reviewed_on, rows и groups")
    if _review_text(document, "owner_version") != _review_text(owner, "version"):
        raise CensusError(f"{path.name}: `owner_version` расходится с версией ответа")
    reviewed_on = _review_text(document, "reviewed_on")
    try:
        if date.fromisoformat(reviewed_on).isoformat() != reviewed_on:
            raise ValueError(reviewed_on)
    except ValueError as error:
        raise CensusError(f"{path.name}: `reviewed_on`: нужна дата YYYY-MM-DD") from error
    expected = {
        record.identity: record for record in records
        if record.phase != HISTORIC_PHASE and record.identity not in original_cards
    }
    for identity, record in sorted(expected.items()):
        if record.phase != REVIEW_SCOPE_ID:
            raise CensusError(f"{identity}: новый ключ вне Фазы 23 требует согласования по 23-14")

    cards = {}
    for position, row in enumerate(_review_list(document, "rows")):
        if problem := _registry_row_problem(row):
            raise CensusError(f"{path.name}, позиция {position}: {problem}")
        identity = ProhibitionIdentity(row["plan"], row["index"])
        if identity in cards or identity not in expected:
            raise CensusError(f"{path.name}: {identity}: повтор или ключ вне дополнений")
        try:
            _review_card(root, row, expected[identity], registry[identity])
            if "evidence" in row or "candidates" in row or row.get("class") == PRODUCT_INVARIANT:
                saved = registry[identity]
                _review_evidence(root, row.get("evidence"), _rule_pairs(saved),
                                 historic_measurement=saved.get("disposition") == PERMITTED)
        except CensusError as error:
            raise CensusError(f"{path.name}: {identity}: {error}") from error
        cards[identity] = row
    if missing := sorted(expected.keys() - cards.keys()):
        raise CensusError(f"{path.name}: отсутствуют карточки:\n" + "\n".join(map(str, missing)))

    classes = _review_cases(root, cards, document, resolved=True)
    for identity, name in sorted(classes.items()):
        decision = decisions[name]
        branch = decision["branch"]
        if branch == PERMIT_CLASS_BRANCH or (
            name == PRODUCT_INVARIANT and branch == REQUIRE_ENFORCEMENT_BRANCH
            and "rows" not in decision
        ):
            continue
        raise CensusError(
            f"{identity}: {name} ({branch}) требует уточнения области или исключения по 23-14"
        )
    return cards, classes


def _review_confirmation(root: Path, owner: Mapping, decisions: Mapping[str, dict]) -> None:
    """Сличить дословный ответ с зафиксированным предложением и всеми исключениями."""
    question = owner["question"]
    response = owner["response"]
    for exception in response["exceptions"]:
        name = exception["class"]
        rows = decisions[name].get("rows", {})
        if set(exception.get("keys", [])) != rows.keys():
            raise CensusError(f"{name}: исключение охватывает часть класса, требуется уточнение по 23-14")
    confirmations = re.findall(r"^[ \t]*- `confirm` — «([^»\n]+)»", question, re.MULTILINE)
    if len(confirmations) != 1 or _review_text(owner, "version") not in confirmations[0]:
        raise CensusError("в исходном вопросе нужен один вариант confirm с версией 23-14")
    confirmation = confirmations[0]
    quote = response["quote"]
    exceptions = response["exceptions"]
    if exceptions:
        lines = [line.strip() for line in quote.splitlines() if line.strip()]
        explicit = {f"Подтверждаю остальные предложения {owner['version']}.", "Остальные предложения подтверждаю."}
        expected = []
        for exception in exceptions:
            name, branch = exception["class"], exception["branch"]
            addressee = decisions[name].get("work_addressee")
            line = f"{name}: {branch}."
            if addressee:
                line += f" Адресат: {addressee.rstrip('.')}."
            expected.append(line)
            for key, evidence in decisions[name].get("rows", {}).items():
                finding = " ".join(evidence["finding"].split())
                rules = ", ".join(evidence.get("rules", [])) or "правила нет"
                expected.append(f"{key} — {finding} ({rules})")
        if not lines or lines[0] not in explicit or Counter(lines[1:]) != Counter(expected):
            raise CensusError(
                "response.quote требует явного согласия с остальными предложениями, "
                "решения по каждому исключению и строк `ключ — основание (ссылки на правила)`"
            )
    elif quote != confirmation:
        raise CensusError("response.quote не совпадает с вариантом confirm (23-14)")
    addressee = re.search(r"Предлагаемый адресат этой работы — ([^.]+)\.", question)
    if addressee and all(item["class"] != PRODUCT_INVARIANT for item in exceptions) and (
        decisions[PRODUCT_INVARIANT].get("work_addressee") != addressee[1]
    ):
        raise CensusError("product-invariant: work_addressee расходится с вопросом владельцу (23-14)")
    _verify_owner_proposal(root, response)


def _preview_row(
    root: Path, record: ProhibitionRecord, name: str, card: Mapping, decision: Mapping,
) -> dict:
    row = registry_row(record)
    row["class"] = name
    if decision["branch"] == PERMIT_CLASS_BRANCH:
        row.update({"disposition": PERMITTED, PERMIT_SCOPE_FIELD: name})
        return _ordered(row)

    evidence = decision.get("rows", {}).get(str(record.identity))
    if name == PRODUCT_INVARIANT:
        evidence = card["evidence"] if evidence is None else evidence
    if not evidence or (name != PRODUCT_INVARIANT and evidence["disposition"] != ENFORCED):
        raise CensusError("требуется подтверждённое полное покрытие или уточнение ответа по 23-14")
    disposition = evidence["disposition"]
    if disposition == SEED_DISPOSITION:
        row[UNRESOLVED_REASON_FIELD] = RULE_MISSING_REASON
        return _ordered(row)
    if name == PRODUCT_INVARIANT and any(
        rule.startswith("tests/test_planning/test_plan_prohibitions_census.py::")
        for rule in evidence["rules"]
    ):
        raise CensusError("тест переписи не подтверждает поведение продукта (D-08)")
    row.update(_coverage_fields(
        record.identity, disposition, evidence["rules"], evidence.get(COVERAGE_NOTE_FIELD),
        _evidence_rule_pairs(evidence), root / SUITE_PREFIX.rstrip("/"),
    ))
    if row[RULE_SITE_FIELD] != RULE_SEPARATOR.join(evidence["sites"]):
        raise CensusError("измеренные координаты правил изменились")
    return _ordered(row)


def _preview_decisions(
    owner: Mapping,
    decisions: Mapping[str, dict],
    original_classes: Mapping[ProhibitionIdentity, str],
    rows: list[dict],
) -> list[dict]:
    scope = {
        "scope_id": REVIEW_SCOPE_ID,
        "scope_phases": sorted({row["phase"] for row in rows}),
        "scope_digest": _decision_digest(rows),
    }
    initial = Counter(original_classes.values())
    counts = Counter(row["class"] for row in rows)
    response = owner["response"]
    by = response["by"]
    on = datetime.fromisoformat(response["at"]).date().isoformat()
    result = []
    for name, decision in sorted(decisions.items()):
        branch = decision["branch"]
        basis = (
            f"{decision['basis']} Ответ {owner['version']} в {OWNER_FILENAME}#response. "
            f"Исключения зафиксированы в {OWNER_FILENAME}#response.exceptions."
        )
        if added := counts[name] - initial[name]:
            basis += (
                f" D-03. На день ответа {initial[name]}, дополнений {added} "
                f"по {ADDITIONS_FILENAME}, текущий охват {counts[name]}."
            )
        if branch == PERMIT_CLASS_BRANCH:
            result.append({
                **scope, "permit_branch": branch, "permitted_by": by, "permitted_on": on,
                "permit_basis": basis, PERMIT_SCOPE_FIELD: name, "permit_covers_prohibitions": counts[name],
                **dict.fromkeys(PERMIT_SPREAD_FLAGS, False),
            })
        else:
            result.append({
                **scope, DECISION_BRANCH_FIELD: branch, "decided_by": by, "decided_on": on,
                "decision_basis": basis, DECISION_SCOPE_FIELD: name,
                "decision_covers_prohibitions": counts[name], "work_addressee": decision["work_addressee"],
            })
    return result


def _review_preview_with_cards(
    root: Path, records: list[ProhibitionRecord], document: Mapping,
) -> tuple[dict, dict, dict[ProhibitionIdentity, dict]]:
    """Рассчитать полный документ, сохранив переданный реестр и исходные решения."""
    registry = _registry_rows(document)
    if problems := _agreement_problems(records, document, registry):
        raise CensusError("расхождение переписи с реестром:\n" + "\n".join(problems))
    owner = _read_review_yaml(_review_phase_dir(root) / OWNER_FILENAME)
    original, original_classes, decisions = _review_approved(root, records, registry, owner)
    additions, new_classes = _review_additions(root, records, registry, owner, original, decisions)
    cards = original | additions
    classes = original_classes | new_classes

    candidate = deepcopy(dict(document))
    expected = {record.identity for record in records if record.phase != HISTORIC_PHASE}
    if changed := (
        (expected ^ classes.keys()) | (expected ^ cards.keys()) | (original.keys() & additions.keys())
    ):
        raise CensusError("неоднозначный состав кандидата:\n" + "\n".join(map(str, sorted(changed))))
    updated = {}
    for record in records:
        identity = record.identity
        if identity not in expected:
            continue
        name = classes[identity]
        try:
            row = _preview_row(root, record, name, cards[identity], decisions[name])
            previous = registry[identity]
            if previous != registry_row(record) and previous != row:
                fields = previous.keys() | row.keys()
                changed = sorted(field for field in fields if (
                    (field in previous, previous.get(field)) != (field in row, row.get(field))
                ))
                raise CensusError(f"записанные поля расходятся с подтверждённой диспозицией: {changed}")
        except CensusError as error:
            raise CensusError(f"{identity}: {error}") from error
        updated[identity] = row

    for index, row in enumerate(candidate["rows"]):
        key = ProhibitionIdentity(row["plan"], row["index"])
        if key in updated:
            candidate["rows"][index] = updated[key]
    saved = _class_decisions(candidate)
    historical = [decision for decision in saved if not decision.keys() & DECISION_SCOPE_FIELDS]
    scoped = _preview_decisions(owner, decisions, original_classes, list(updated.values()))
    if len(historical) != len(saved):
        pending = {
            record.identity for record in records
            if record.identity in additions and registry[record.identity] == registry_row(record)
        }
        applied = {
            identity: row for identity, row in registry.items() if identity not in pending
        }
        _, table = _scoped_decisions({**document, "rows": list(applied.values())})
        applied_decisions = _preview_decisions(owner, decisions, original_classes, [
            row for identity, row in updated.items() if identity not in pending
        ])
        expected_decisions = {
            (REVIEW_SCOPE_ID, entry.get(PERMIT_SCOPE_FIELD, entry.get(DECISION_SCOPE_FIELD))): entry
            for entry in applied_decisions
        }
        if {key: entry for key, entry in table.items() if key[0] != HISTORIC_PHASE} != expected_decisions:
            raise CensusError("class_decisions расходится с подтверждённым ответом или дополнениями")
    _row_decisions(candidate)
    candidate[CLASS_DECISIONS_KEY] = historical + scoped
    if problems := _decision_problems(root, records, candidate, _registry_rows(candidate)):
        raise CensusError("нарушения решений реестра:\n" + "\n".join(problems))
    return candidate, owner, cards


def _review_preview(root: Path, records: list[ProhibitionRecord], document: Mapping) -> dict:
    candidate, _, _ = _review_preview_with_cards(root, records, document)
    return candidate


def _print_review_preview(candidate: Mapping, snapshot_size: int, mode: str) -> None:
    phase_to_scope, _ = _scoped_decisions(candidate)
    counts = Counter(
        (phase_to_scope[row["phase"]], row["class"], row["disposition"])
        for row in candidate["rows"]
    )
    reviewed = sum(count for (scope, _, _), count in counts.items() if scope != HISTORIC_PHASE)
    print(
        f"СВЕРЕНО --review {mode}: строк {len(candidate['rows'])}, "
        f"вне Фазы 10: {reviewed}, снимок: {snapshot_size}, дополнений: {reviewed - snapshot_size}"
    )
    for (scope, name, disposition), count in sorted(counts.items()):
        print(f"  область {scope}, {name}, {disposition}: {count}")


# --- режимы ------------------------------------------------------------------------


def _print_breakdown(records: list[ProhibitionRecord]) -> None:
    print(f"элементов блока must_haves.prohibitions: {len(records)}")
    for phase, count in phase_breakdown(records).items():
        print(f"  фаза {phase}: {count}")


def _agreement_problems(
    records: list[ProhibitionRecord],
    document: Mapping,
    registry: Mapping[ProhibitionIdentity, dict],
) -> list[str]:
    """Сверить тождества и поля, происходящие из исходного запрета."""
    problems: list[str] = []
    declared = document.get("rows_declared")
    if type(declared) is not int or declared != len(records):
        problems.append(
            f"`rows_declared` реестра {declared!r}, перепись {len(records)}"
        )
    if len(registry) != len(records):
        problems.append(f"строк реестра {len(registry)}, перепись {len(records)}")
    census_ids = {record.identity for record in records}
    for identity in sorted(census_ids - set(registry)):
        problems.append(f"запрет без строки реестра: {identity}")
    for identity in sorted(set(registry) - census_ids):
        problems.append(f"строка реестра без запрета: {identity}")
    for record in records:
        row = registry.get(record.identity)
        if row is None:
            continue
        expected = registry_row(record)
        for field in ("phase", VERIFICATION_KEY, "statement_digest", "declared_rule"):
            if (field in row, row.get(field)) != (field in expected, expected.get(field)):
                seen = repr(row[field]) if field in row else "нет поля"
                wanted = repr(expected[field]) if field in expected else "нет поля"
                problems.append(
                    f"{record.identity}: `{field}` в реестре {seen}, в переписи {wanted}"
                )
    return problems


def _validate_rule_sites(row: Mapping, suite: Path) -> None:
    parts = [
        _review_text(row, field).split(RULE_SEPARATOR)
        for field in (RULE_NAME_FIELD, RULE_SITE_FIELD)
    ]
    names, sites = parts
    if len(names) != len(sites) or any(not part.strip() for part in names + sites):
        raise CensusError("нужны непустые пары `rule_name` и `rule_site` одинаковой длины")
    references = []
    for name, site in zip(names, sites):
        path, _, line = site.rpartition(":")
        if not re.fullmatch(r"[0-9]+", line) or not line.lstrip("0"):
            raise CensusError(f"`rule_site`: координата {site!r} должна иметь форму tests/…py:строка")
        references.append(f"{path}{RULE_REFERENCE_SEPARATOR}{name}")
    try:
        # Координата относится ко дню замера. AST подтверждает имя и файл правила.
        _measured_rules(references, [], suite, strict_test=row.get("phase") != HISTORIC_PHASE)
    except CensusError as error:
        raise CensusError(f"`rule_name` / `rule_site`: {error}") from error


def _validated_row_permits(
    document: Mapping, registry: Mapping[ProhibitionIdentity, dict], problems: list[str]
) -> set[str]:
    by_key = {str(identity): row for identity, row in registry.items()}
    seen: set[str] = set()
    permits: set[str] = set()
    for position, decision in enumerate(_row_decisions(document)):
        name = f"{ROW_DECISIONS_KEY}[{position}]"
        try:
            scope = _review_text(decision, PERMIT_SCOPE_FIELD)
            name = f"{scope}: {name}"
            if decision.keys() != PERMIT_DECISION_FIELDS or decision["permit_branch"] != PERMIT_ROW_BRANCH:
                raise CensusError("поля или ветвь не совпадают с формой разрешения строки")
            if scope in seen:
                raise CensusError("повтор решения по строке")
            seen.add(scope)
            for flag in PERMIT_SPREAD_FLAGS:
                if decision[flag] is not False:
                    raise CensusError(f"`{flag}` должно быть false")
            for field in ("permitted_by", "permitted_on", "permit_basis"):
                _review_text(decision, field)
            covers = decision["permit_covers_prohibitions"]
            if type(covers) is not int or covers != 1:
                raise CensusError("`permit_covers_prohibitions` должно быть равно 1")
            row = by_key.get(scope)
            if row is None or phase_of(row["plan"]) != HISTORIC_PHASE:
                raise CensusError("разрешение отдельной строки допустимо только в Фазе 10")
            if row.get(VERIFICATION_KEY) == DECLARED_RULE_VERIFICATION:
                raise CensusError("разрешение строки с `verification: test` запрещено")
            disposition = row.get("disposition")
            carries = (
                disposition == PERMITTED and row.get(PERMIT_SCOPE_FIELD) == scope
            ) or (
                disposition == PARTIALLY_ENFORCED and row.get(PERMIT_SCOPE_UNCOVERED_FIELD) == scope
            )
            if not carries:
                raise CensusError("строка не несёт разрешения из ответа")
            permits.add(scope)
        except CensusError as error:
            problems.append(f"{name}: {error}")
    return permits


def _historic_reference_problems(
    root: Path, records: list[ProhibitionRecord], registry: Mapping[ProhibitionIdentity, dict]
) -> list[str]:
    problems = []
    declared = {}
    known_plans = None
    for record in records:
        row = registry.get(record.identity)
        if row is None or record.phase != HISTORIC_PHASE:
            continue
        if _carries_declared_rule(record) and (name := declared_rule_of(record)) != RULE_UNDECLARED:
            declared[record.identity] = name
        if SUPERSEDED_BY_FIELD not in row:
            continue
        try:
            if known_plans is None:
                known_plans = plan_numbers(_plan_sources(root))
            parts = _review_text(row, SUPERSEDED_BY_FIELD).split(RULE_SEPARATOR)
            successors = _successors(records, record, parts, known_plans)
            for successor in successors:
                if PLAN_NUMBER_FORM.fullmatch(successor):
                    continue
                identity = _resolve_identity(records, successor).identity
                if registry.get(identity, {}).get("disposition") not in COVERAGE_DISPOSITIONS:
                    raise CensusError(f"преемник {successor} сам не принуждён")
        except CensusError as error:
            problems.append(f"{record.identity}: `{SUPERSEDED_BY_FIELD}`: {error}")
    missing = set(declared.values())
    for path in (root / SUITE_PREFIX).rglob("*.py"):
        if not missing:
            break
        try:
            source = path.read_text(encoding="utf-8")
            if path.stem in missing or any(name in source for name in missing):
                names = _definition_lines(path, source).keys() | {path.stem}
                missing.difference_update(names)
        except (CensusError, OSError, UnicodeError) as error:
            problems.append(f"`declared_rule`: {path.relative_to(root)}: {error}")
    problems.extend(
        f"{identity}: `declared_rule` {name!r} отсутствует в дереве суиты"
        for identity, name in declared.items() if name in missing
    )
    return problems


def _decision_problems(
    root: Path, records: list[ProhibitionRecord], document: Mapping,
    registry: Mapping[ProhibitionIdentity, dict],
) -> list[str]:
    """Проверить диспозиции всех строк после отдельной сверки с переписью."""
    problems: list[str] = []
    allowed = {"measured", "rows_declared", "rows", CLASS_DECISIONS_KEY, ROW_DECISIONS_KEY}
    if extra := document.keys() - allowed:
        problems.append(f"лишние поля документа реестра: {sorted(map(str, extra))}")
    try:
        phase_to_scope, decisions = _scoped_decisions(document)
    except CensusError as error:
        # Неполная область не должна скрывать самостоятельную порчу класса или диспозиции.
        problems.append(str(error))
        phase_to_scope, decisions = {}, {}
    try:
        row_permits = _validated_row_permits(document, registry, problems)
    except CensusError as error:
        problems.append(str(error))
        row_permits = set()

    suite = root / SUITE_PREFIX.rstrip("/")
    for record in records:
        key = str(record.identity)
        row = registry.get(record.identity)
        if row is None:
            problems.append(f"{key}: нет строки для проверки решения")
            continue
        historical = record.phase == HISTORIC_PHASE
        klass, disposition = row.get("class"), row.get("disposition")
        valid_class = isinstance(klass, str) and klass in PROHIBITION_CLASSES
        if not valid_class:
            problems.append(f"{key}: недопустимый `class` {klass!r}")
        if disposition not in (*COVERAGE_DISPOSITIONS, PERMITTED, SEED_DISPOSITION):
            problems.append(f"{key}: недопустимая `disposition` {disposition!r}")
            continue

        scope = phase_to_scope.get(record.phase)
        decision = decisions.get((scope, klass), {}) if valid_class else {}
        branch = decision.get("permit_branch", decision.get(DECISION_BRANCH_FIELD))
        fields = set(registry_row(record))
        if disposition in COVERAGE_DISPOSITIONS:
            fields.update((RULE_NAME_FIELD, RULE_SITE_FIELD))
            if historical:
                fields.add(SUPERSEDED_BY_FIELD)
            try:
                _validate_rule_sites(row, suite)
            except CensusError as error:
                problems.append(f"{key}: {error}")
        if disposition == PARTIALLY_ENFORCED:
            fields.add(COVERAGE_NOTE_FIELD)
            note = row.get(COVERAGE_NOTE_FIELD)
            if not isinstance(note, str) or not note.strip():
                problems.append(f"{key}: непокрытая часть требует `{COVERAGE_NOTE_FIELD}`")
        permissions = set()
        # При ошибке области форма ссылки на свой класс всё ещё проверяема, а право
        # на это разрешение уже отклонено общей диагностикой области.
        if valid_class and (branch == PERMIT_CLASS_BRANCH or scope is None):
            permissions.add(klass)
        if historical and key in row_permits:
            permissions.add(key)
        if disposition == PERMITTED:
            fields.add(PERMIT_SCOPE_FIELD)
            permit_scope = row.get(PERMIT_SCOPE_FIELD)
            if not isinstance(permit_scope, str) or not permit_scope.strip() or (
                valid_class and permit_scope not in permissions
            ):
                problems.append(f"{key}: `disposition` permitted без подходящего `permit_scope`")
            if historical and record.verification == DECLARED_RULE_VERIFICATION:
                problems.append(f"{key}: `disposition` permitted запрещена при `verification: test`")
        if historical and disposition == PARTIALLY_ENFORCED:
            fields.add(PERMIT_SCOPE_UNCOVERED_FIELD)
            uncovered = row.get(PERMIT_SCOPE_UNCOVERED_FIELD)
            if not isinstance(uncovered, str) or not uncovered.strip() or (
                valid_class and uncovered not in permissions
            ):
                problems.append(f"{key}: остаток требует разрешения `{PERMIT_SCOPE_UNCOVERED_FIELD}`")
        if disposition == SEED_DISPOSITION:
            fields.add(UNRESOLVED_REASON_FIELD)
            reason = row.get(UNRESOLVED_REASON_FIELD)
            if historical or klass != PRODUCT_INVARIANT or reason != RULE_MISSING_REASON:
                problems.append(
                    f"{key}: `disposition` unresolved, `unresolved_reason` {reason!r}; "
                    f"«{RULE_MISSING_REASON}» допустимо только для {PRODUCT_INVARIANT} вне Фазы 10"
                )
        if not historical and branch == PERMIT_CLASS_BRANCH and disposition != PERMITTED:
            problems.append(f"{key}: `disposition` {disposition!r} при permit-class, требуется permitted")
        if not historical and klass != PRODUCT_INVARIANT and disposition == PARTIALLY_ENFORCED:
            problems.append(f"{key}: `disposition` partially-enforced допустима только для {PRODUCT_INVARIANT}")
        if extra := row.keys() - fields:
            problems.append(f"{key}: лишние поля для `disposition` {disposition!r}: {sorted(map(str, extra))}")
    problems.extend(_historic_reference_problems(root, records, registry))
    return problems


def _check(root: Path) -> int:
    records = census(_plan_sources(root))
    _print_breakdown(records)
    document = load_registry(root / REGISTRY_RELATIVE_PATH)
    registry = _registry_rows(document)
    problems = _agreement_problems(records, document, registry)
    permit_keys = sum(
        1 for row in registry.values() for field in row if str(field).startswith(PERMIT_PREFIX)
    )
    print(f"ключей разрешения (`{PERMIT_PREFIX}*`) в строках реестра: {permit_keys}")
    decisions = _class_decisions(document)
    permitted = sorted(
        str(decision[PERMIT_SCOPE_FIELD])
        for decision in decisions
        if PERMIT_SCOPE_FIELD in decision
    )
    print(
        f"решений владельца по классам (`{CLASS_DECISIONS_KEY}`): {len(decisions)}; "
        f"разрешённых классов (`{PERMIT_SCOPE_FIELD}`): {len(permitted)}"
    )
    for name in permitted:
        print(f"  разрешён класс: {name}")
    for decision in decisions:
        if DECISION_SCOPE_FIELD in decision:
            print(
                f"  класс {decision[DECISION_SCOPE_FIELD]}: "
                f"{decision.get(DECISION_BRANCH_FIELD)}"
            )
    row_decisions = _row_decisions(document)
    print(f"решений владельца по строкам (`{ROW_DECISIONS_KEY}`): {len(row_decisions)}")
    for decision in row_decisions:
        print(f"  строка {decision.get(PERMIT_SCOPE_FIELD)}: {decision.get('permit_branch')}")
    if problems:
        print("РАСХОЖДЕНИЕ переписи с реестром:")
        for problem in problems:
            print(f"  {problem}")
        return 1
    if problems := _decision_problems(root, records, document, registry):
        print("НАРУШЕНИЯ решений реестра:")
        for problem in problems:
            print(f"  {problem}")
        return 1
    print(f"реестр: {len(registry)} строк, биекция с переписью — согласие")
    return 0


def _historical_registry(document: Mapping) -> tuple[dict, list, list]:
    return (
        {identity: row for identity, row in _registry_rows(document).items()
         if phase_of(identity.plan_path) == HISTORIC_PHASE},
        [decision for decision in _class_decisions(document) if not DECISION_SCOPE_FIELDS & decision.keys()],
        _row_decisions(document),
    )


def _seed_review_candidate(
    records: list[ProhibitionRecord], original: Mapping, candidate: Mapping,
) -> tuple[dict, bytes]:
    canonical = seed_registry(records, candidate, date.today().isoformat())
    if _historical_registry(canonical) != _historical_registry(original):
        raise CensusError("кандидат изменяет строки или решения Фазы 10")
    if problems := _agreement_problems(records, canonical, _registry_rows(canonical)):
        raise CensusError("расхождение после засева кандидата:\n" + "\n".join(problems))
    payload = dump_registry(canonical).encode("utf-8")
    if dump_registry(seed_registry(records, canonical, date.today().isoformat())).encode("utf-8") != payload:
        raise CensusError("повторный засев кандидата изменяет байты реестра")
    return canonical, payload


def _review_inputs(root: Path) -> dict[Path, bytes]:
    phase = _review_phase_dir(root)
    paths = [
        root / REGISTRY_RELATIVE_PATH,
        *(phase / f"23-BATCH-{batch}.yaml" for batch in REVIEW_BATCH_IDS),
        *(phase / filename for filename in (DISPUTES_FILENAME, OWNER_FILENAME, ADDITIONS_FILENAME)),
        *_plan_files(root).values(),
        *(root / SUITE_PREFIX).rglob("*.py"),
    ]
    return {path: hashlib.sha256(path.read_bytes()).digest() for path in paths}


def _apply_review(root: Path) -> int:
    """Применить полный согласованный расчёт одним замещением после сверки входов."""
    path = root / REGISTRY_RELATIVE_PATH
    temporary = None
    try:
        inputs = _review_inputs(root)
        original = load_registry(path)
        records = census(_plan_sources(root))
        candidate = _review_preview(root, records, original)
        _, payload = _seed_review_candidate(records, original, candidate)
        changed = hashlib.sha256(payload).digest() != inputs[path]
        if changed:
            with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            temporary.chmod(path.stat().st_mode & 0o777)
        current = _review_inputs(root)
        if current != inputs:
            different = sorted(
                item.relative_to(root).as_posix()
                for item in inputs.keys() | current.keys() if inputs.get(item) != current.get(item)
            )
            raise CensusError("входы изменились во время --apply-review:\n" + "\n".join(different))
        if temporary is not None:
            if hashlib.sha256(path.read_bytes()).digest() != inputs[path]:
                raise CensusError(f"реестр изменился перед записью: {path.relative_to(root)}")
            os.replace(temporary, path)
    except (OSError, UnicodeError) as error:
        raise CensusError(f"--apply-review: {error}") from error
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    status = "реестр записан" if changed else "реестр не изменился"
    print(f"СВЕРЕНО --apply-review: {status}, строк {len(records)}")
    return 0


GAPS_FILENAME = "23-GAPS.md"
VERIFICATION_FILENAME = "23-VERIFICATION.md"
GAPS_COUNTS = {SEED_DISPOSITION: "Отсутствуют", PARTIALLY_ENFORCED: "Частичные"}
GAPS_LINK = f"[Находки для следующей вехи]({GAPS_FILENAME})"
CENS_HANDOFF_MARKERS = ("<!-- CENS-03-POST-WAVE BEGIN -->", "<!-- CENS-03-POST-WAVE END -->")
CENS_TODO_FILENAME = "classify-420-prohibitions-outside-phase-10.md"
CENS_TODO_BLOB = "618e9761e457c9b066e68f4af3c09bb94962e9c6"

_GAP_ROW = re.compile(
    r"- `([^`]+)` — `([^`]+)` — `([^`]+)` — "
    r"\[Реестр\]\(([^()]+)\) · \[План\]\(([^()]+)\)"
)
_MD_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+([^\n]+)", re.MULTILINE)
_MD_HIDDEN = re.compile(
    r"^ {0,3}(?P<fence>(?P<backtick>`{3,})|~{3,})[^\n]*\n.*?"
    r"(?:^ {0,3}(?P=fence)(?(backtick)`*|~*)[ \t]*$|\Z)"
    r"|<!--.*?(?:-->|\Z)",
    re.MULTILINE | re.DOTALL | re.IGNORECASE,
)
_MD_RAW_HTML = re.compile(r"^ {0,3}<(?:/?[a-z][a-z0-9-]*(?:[ \t/>]|$)|[!?])", re.MULTILINE | re.IGNORECASE)


def _review_file(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise CensusError(f"{path}: {error}") from error


def _markdown_body(text: str) -> str:
    _, lines = _split_frontmatter(text)
    body = _MD_HIDDEN.sub(lambda match: "\n" * match[0].count("\n"), "\n".join(lines))
    if _MD_RAW_HTML.search(body):
        raise CensusError("отчёт использует обычные блоки Markdown без сырого HTML")
    return body


def _review_fields(section: str, expected: Mapping, *, prefix: str = "") -> None:
    """Проверить поля по одному; None требует непустого значения без заданного текста."""
    for label, value in expected.items():
        pattern = rf"^{prefix}- {re.escape(label)}:[ \t]*(.*)$"
        found = [field.strip() for field in re.findall(pattern, section, re.MULTILINE)]
        if len(found) != 1 or not found[0] or (value is not None and found[0] != str(value)):
            expectation = "одно непустое значение" if value is None else f"`{value}`"
            raise CensusError(f"`{label}`: ожидается {expectation}")


def _yaml_child(node: yaml.MappingNode, field: str):
    return next(value for key, value in node.value if key.value == field)


def _review_anchor(
    phase_dir: Path, link: str, path: Path, line: int, root: Path,
) -> None:
    target, _, anchor = link.partition("#")
    relative = Path(target)
    if not target or relative.is_absolute() or anchor != f"L{line}":
        raise CensusError(f"`{link}`: ожидается относительная ссылка на {path.name}#L{line}")
    try:
        resolved = (phase_dir / relative).resolve(strict=True)
        expected = path.resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise CensusError(f"`{link}`: ссылка не разрешается") from error
    if resolved != expected or not resolved.is_relative_to(root.resolve()) or not resolved.is_file():
        raise CensusError(f"`{link}`: ссылка должна вести к {path}#L{line}")


def _review_gap_details(details: str, row: Mapping, evidence: Mapping) -> None:
    if row["disposition"] == SEED_DISPOSITION:
        fields = {"Причина": row[UNRESOLVED_REASON_FIELD], "Поиск": evidence["search"]}
    else:
        fields = {
            "Проверяется": evidence["finding"],
            "Правило": row[RULE_NAME_FIELD],
            "Место": row[RULE_SITE_FIELD],
            "Остаток": row[COVERAGE_NOTE_FIELD],
        }
    _review_fields(details, fields, prefix="  ")


def _review_gaps(
    root: Path, plans: Mapping[str, Path], sources: Mapping[str, str],
    registry: Mapping[ProhibitionIdentity, dict], cards: Mapping[ProhibitionIdentity, dict],
) -> dict[str, int]:
    """Сверить множество находок и доказательства с применённым разбором."""
    phase_dir = _review_phase_dir(root)
    report_path = phase_dir / GAPS_FILENAME
    expected = {
        str(identity): (identity, row) for identity, row in registry.items()
        if row["phase"] != HISTORIC_PHASE and row["class"] == PRODUCT_INVARIANT
        and (
            row["disposition"] == PARTIALLY_ENFORCED
            or (row["disposition"] == SEED_DISPOSITION
                and row.get(UNRESOLVED_REASON_FIELD) == RULE_MISSING_REASON)
        )
    }
    counts = Counter(row["disposition"] for _, row in expected.values())
    try:
        report = _markdown_body(_review_file(report_path))
    except CensusError as error:
        raise CensusError(f"{report_path}: {error}") from error
    registry_path = root / REGISTRY_RELATIVE_PATH
    registry_tree = yaml.compose(_review_file(registry_path), Loader=yaml.SafeLoader)
    coordinates = {
        str(identity): node.start_mark.line + 1
        for identity, node in zip(registry, _yaml_child(registry_tree, "rows").value, strict=True)
    }
    plan_coordinates = {}
    seen = set()
    intro, *groups = re.split(r"^##[ \t]+", report, flags=re.MULTILINE)
    try:
        if re.search(r"^- `", intro, re.MULTILINE):
            raise CensusError("маркированная строка вне раздела поведения")
        for group in groups:
            title, _, body = group.partition("\n")
            if not title.strip().strip("#").strip():
                raise CensusError("раздел без названия поведения")
            explanation, *entries = re.split(r"(?=^- `)", body, flags=re.MULTILINE)
            _review_fields(explanation, dict.fromkeys(("Серьёзность", "Последствия", "Обоснование")))
            if not entries:
                raise CensusError(f"{title}: раздел без находок")
            for entry in entries:
                heading, _, details = entry.partition("\n")
                match = _GAP_ROW.fullmatch(heading)
                if not match:
                    raise CensusError(f"неверная форма строки находки: {heading}")
                key, disposition, digest, registry_link, plan_link = match.groups()
                if key not in expected or key in seen:
                    raise CensusError(f"{key}: лишняя или повторная находка")
                identity, row = expected[key]
                try:
                    if disposition != row["disposition"] or digest != row["statement_digest"]:
                        raise CensusError("диспозиция или digest расходится с реестром")
                    _review_anchor(phase_dir, registry_link, registry_path, coordinates[key], root)
                    plan = identity.plan_path
                    if plan not in plan_coordinates:
                        frontmatter, _ = _split_frontmatter(sources[plan])
                        tree = yaml.compose("\n".join(frontmatter[1:-1]), Loader=yaml.SafeLoader)
                        nodes = _yaml_child(_yaml_child(tree, MUST_HAVES), PROHIBITIONS_BLOCK)
                        plan_coordinates[plan] = [node.start_mark.line + 2 for node in nodes.value]
                    _review_anchor(
                        phase_dir, plan_link, plans[plan], plan_coordinates[plan][identity.index], root,
                    )
                    _review_gap_details(details, row, cards[identity]["evidence"])
                except CensusError as error:
                    raise CensusError(f"{key}: {error}") from error
                seen.add(key)
        if missing := sorted(expected.keys() - seen):
            raise CensusError("отсутствуют находки:\n" + "\n".join(missing))
        fields = {label: counts[disposition] for disposition, label in GAPS_COUNTS.items()}
        _review_fields(intro, fields)
        return fields
    except CensusError as error:
        raise CensusError(f"{report_path}: {error}") from error


def _review_handoff(path: Path) -> bytes:
    try:
        contents = path.read_bytes()
    except OSError as error:
        raise CensusError(f"{path}: {error}") from error
    begin, end = (marker.encode() for marker in CENS_HANDOFF_MARKERS)
    if contents.count(begin) != 1 or contents.count(end) != 1:
        raise CensusError(f"{path}: ожидается один блок CENS-03-POST-WAVE")
    pattern = rb"^" + re.escape(begin) + rb"\r?\n(.+?)\r?\n" + re.escape(end) + rb"\r?$"
    block = re.search(pattern, contents, re.MULTILINE | re.DOTALL)
    if block is None or not block[1].strip():
        raise CensusError(f"{path}: неверные границы блока CENS-03-POST-WAVE")
    return block[0].removesuffix(b"\r")


def _review_final(root: Path, counts: Mapping[str, int]) -> None:
    phase_dir = _review_phase_dir(root)
    verification = phase_dir / VERIFICATION_FILENAME
    try:
        body = _markdown_body(_review_file(verification))
        headings = list(_MD_HEADING.finditer(body))
        sections = [heading for heading in headings if re.match(r"CENS-03(?:$|[ \t:—])", heading[2])]
        if len(sections) != 1:
            raise CensusError("ожидается один раздел CENS-03")
        [heading] = sections
        end = next((
            item.start() for item in headings
            if item.start() > heading.start() and len(item[1]) <= len(heading[1])
        ), len(body))
        section = body[heading.end():end]
        link = re.escape(GAPS_LINK)
        pattern = rf"(?:^ {{0,3}}- {link}[ \t]*$|(?:\A|\n[ \t]*\n) {{0,3}}{link}[ \t]*(?=\Z|\n[ \t]*(?:\n|\Z)))"
        # Принимаем ссылку в самом разделе, до вложенных заголовков и примеров.
        main_section = _MD_HEADING.split(section, maxsplit=1)[0]
        if len(re.findall(pattern, main_section, re.MULTILINE)) != 1:
            raise CensusError(f"CENS-03: требуется рабочая ссылка {GAPS_LINK}")
        report = phase_dir / GAPS_FILENAME
        if report.resolve(strict=True) != report.absolute() or not report.is_file():
            raise CensusError(f"CENS-03: {GAPS_LINK} должна вести к файлу фазы")
        _review_fields(main_section, counts)
    except (CensusError, OSError, RuntimeError) as error:
        raise CensusError(f"{verification}, CENS-03: {error}") from error
    summary = phase_dir / "23-17-SUMMARY.md"
    if _review_handoff(summary) != _review_handoff(phase_dir / "23-17-PLAN.md"):
        raise CensusError(f"{summary}: блок CENS-03-POST-WAVE расходится с 23-17-PLAN.md")

    todo = root / ".planning/todos"
    pending = todo / "pending" / CENS_TODO_FILENAME
    completed = todo / "completed" / CENS_TODO_FILENAME
    if pending.exists() or pending.is_symlink() or completed.is_symlink():
        raise CensusError(f"{completed}: ожидается единственная архивная копия без ссылки")
    try:
        contents = completed.read_bytes()
    except OSError as error:
        raise CensusError(f"{completed}: {error}") from error
    blob = b"blob " + str(len(contents)).encode() + b"\0" + contents
    if hashlib.sha1(blob).hexdigest() != CENS_TODO_BLOB:  # noqa: S324 — формат Git blob
        raise CensusError(f"{completed}: Git blob отличается от исходного todo")


def _review(root: Path, batch_id: str, *, require_evidence: bool = False) -> int:
    plans = _plan_files(root)
    sources = {identity: _review_file(path) for identity, path in plans.items()}
    records = census(sources)
    document = load_registry(root / REGISTRY_RELATIVE_PATH)
    if batch_id in {"preview", "applied", "gaps", "final"}:
        candidate, owner, cards = _review_preview_with_cards(root, records, document)
        if dump_registry(candidate) != dump_registry(_review_preview(root, records, document)):
            raise CensusError("повторный расчёт preview дал другой документ")
        if batch_id != "preview":
            candidate, payload = _seed_review_candidate(records, document, candidate)
            if (root / REGISTRY_RELATIVE_PATH).read_bytes() != payload:
                raise CensusError("--review applied: реестр на диске расходится с расчётом")
        if batch_id in {"gaps", "final"}:
            counts = _review_gaps(root, plans, sources, _registry_rows(candidate), cards)
            if batch_id == "final":
                _review_final(root, counts)
            totals = ", ".join(f"{label}: {count}" for label, count in counts.items())
            print(f"СВЕРЕНО {batch_id}: {totals}")
            return 0
        _print_review_preview(candidate, len(owner["snapshot"]), batch_id)
        return 0
    registry = _registry_rows(document)
    if problems := _agreement_problems(records, document, registry):
        raise CensusError("расхождение переписи с реестром:\n" + "\n".join(problems))
    owner_path = _review_phase_dir(root) / OWNER_FILENAME
    owner = _read_review_yaml(owner_path) if owner_path.is_file() else None
    if batch_id == "additions":
        if owner is None:
            raise CensusError(f"{OWNER_FILENAME}: отсутствует исходный ответ")
        original, _, decisions = _review_approved(root, records, registry, owner)
        additions, _ = _review_additions(root, records, registry, owner, original, decisions)
        print(
            f"СВЕРЕНО --review additions: снимок {owner['version']} — {len(original)}, "
            f"вне Фазы 10 сейчас {len(original) + len(additions)}, дополнений {len(additions)}"
        )
        return 0
    if owner is not None:
        records = _review_snapshot(records, owner)
    if batch_id in {"all", "cases", "resolved", "offer", "approved"}:
        cards = _review_union(root, records, registry)
        disputed = sum("candidates" in card for card in cards.values())
        if batch_id == "all":
            classes = {identity: card["class"] for identity, card in cards.items() if "class" in card}
        else:
            disputes = _read_review_yaml(_review_phase_dir(root) / DISPUTES_FILENAME)
            classes = _review_cases(root, cards, disputes, resolved=batch_id != "cases")
        if batch_id in {"offer", "approved"}:
            if owner is None:
                owner = _read_review_yaml(owner_path)
            table = _review_owner(root, cards, classes, owner, approved=batch_id == "approved", registry=registry)
            print(f"СВЕРЕНО --review {batch_id}: записей {len(cards)}, классов {len(table)}")
            return 0
        print(f"СВЕРЕНО --review {batch_id}: записей {len(cards)}, спорных {disputed}")
        if batch_id == "all":
            for phase, count in phase_breakdown(
                record for record in records if record.identity in cards
            ).items():
                print(f"  фаза {phase}: {count}")
            for identity, card in sorted(cards.items()):
                if "candidates" in card:
                    print(f"  {identity}: candidates={', '.join(card['candidates'])}")
        if batch_id in {"all", "resolved"}:
            counts = Counter(classes.values())
            for name in sorted(PROHIBITION_CLASSES):
                print(f"  {name}: {counts[name]}")
                if batch_id == "resolved":
                    for identity, klass in sorted(classes.items()):
                        if klass == name:
                            print(f"    {identity}")
        return 0
    cards = _review_batch(root, batch_id, records, registry, require_evidence=require_evidence)
    counts = Counter(card["class"] for card in cards.values() if "class" in card)
    disputed = len(cards) - sum(counts.values())
    measured = sum("evidence" in card for card in cards.values())
    mode = f"--review {batch_id}" + (" --evidence" if require_evidence else "")
    print(f"СВЕРЕНО {mode}: записей {len(cards)}, спорных {disputed}, с evidence {measured}")
    for name, count in sorted(counts.items()):
        print(f"  {name}: {count}")
    return 0


def _list(root: Path, phase: str | None, klass: str | None = None) -> int:
    registry = _registry_rows(load_registry(root / REGISTRY_RELATIVE_PATH))
    for record in census(_plan_sources(root)):
        if phase is not None and record.phase != phase:
            continue
        row = registry.get(record.identity, {})
        if klass is not None and row.get("class") != klass:
            continue
        verification = verification_label(record)
        statement = " ".join(record.statement.split())[:100]
        print(
            f"{record.identity}  фаза {record.phase}  verification={verification}  "
            f"class={row.get('class', '?')}  disposition={row.get('disposition', '?')}  "
            f"{statement}"
        )
    return 0


def _branch_by_class(document: Mapping, *, phase: str = HISTORIC_PHASE) -> dict[str, str]:
    """Ветви классов только в области указанной фазы."""
    phase_to_scope, table = _scoped_decisions(document, allow_seeded=True)
    return _scope_branches(table, phase_to_scope.get(phase))


def _scope_branches(
    table: Mapping[tuple[str, str], dict], scope: str | None,
) -> dict[str, str]:
    return {
        name: decision.get("permit_branch", decision.get(DECISION_BRANCH_FIELD))
        for (area, name), decision in table.items() if area == scope
    }


def _breakdown(root: Path) -> int:
    records = census(_plan_sources(root))
    document = load_registry(root / REGISTRY_RELATIVE_PATH)
    registry = _registry_rows(document)
    phase_to_scope, table = _scoped_decisions(document, allow_seeded=True)
    branches = _scope_branches(table, HISTORIC_PHASE)
    print("по фазам:")
    for phase, count in phase_breakdown(records).items():
        print(f"  фаза {phase}: {count}")
    print("по значениям `verification` (— ключа нет):")
    values = Counter(verification_label(record) for record in records)
    for value, count in sorted(values.items()):
        print(f"  {value}: {count}")
    print("по диспозициям реестра (? — строки нет):")
    dispositions = Counter(
        str(registry.get(record.identity, {}).get("disposition", "?")) for record in records
    )
    for value, count in sorted(dispositions.items()):
        print(f"  {value}: {count}")

    def class_of(record: ProhibitionRecord) -> str:
        return str(registry.get(record.identity, {}).get("class", "?"))

    print("по классам реестра, вся веха (? — строки нет):")
    for value, count in sorted(Counter(class_of(record) for record in records).items()):
        print(f"  {value}: {count}")
    scope = _decision_scope(records)
    print(
        f"по классам области решений (фаза {DECISION_SCOPE_PHASE}): запретов / из них с "
        f"`verification: {DECLARED_RULE_VERIFICATION}` — ветвь ответа владельца "
        f"(`{CLASS_DECISIONS_KEY}`; «—» — ответа нет)"
    )
    by_class = Counter(class_of(record) for record in scope)
    tested = Counter(
        class_of(record) for record in scope if record.verification == DECLARED_RULE_VERIFICATION
    )
    for value in sorted(by_class):
        branch = branches.get(value, "—")
        print(f"  {value}: {by_class[value]} / {tested[value]} — {branch}")
    print(
        f"  сумма по классам области решений: {sum(by_class.values())} "
        f"(классов {len(by_class)})"
    )
    current_counts = Counter(
        (phase_to_scope.get(record.phase), class_of(record)) for record in records
    )
    for area in sorted(set(phase_to_scope.values()) - {HISTORIC_PHASE}):
        phases = sorted(phase for phase, scope_id in phase_to_scope.items() if scope_id == area)
        print(f"по классам области решений {area} (фазы {', '.join(phases)}):")
        for name, branch in sorted(_scope_branches(table, area).items()):
            print(f"  {name}: {current_counts[area, name]} — {branch}")

    def row_of(record: ProhibitionRecord) -> Mapping:
        return registry.get(record.identity, {})

    # Диспозиции ОБЛАСТИ РЕШЕНИЙ (план 15-13) — для глаз человека: сумма обязана быть числом
    # области, а распределение ПЕЧАТАЕТСЯ, а не судится (судит его модуль теста принадлежностью).
    print(f"по диспозициям области решений (фаза {DECISION_SCOPE_PHASE}):")
    scope_dispositions = Counter(str(row_of(record).get("disposition", "?")) for record in scope)
    for value, count in sorted(scope_dispositions.items()):
        print(f"  {value}: {count}")
    print(f"  сумма по диспозициям области решений: {sum(scope_dispositions.values())}")
    reasons = Counter(
        str(row_of(record).get("unresolved_reason", "— (причины нет)"))
        for record in scope
        if row_of(record).get("disposition") == SEED_DISPOSITION
    )
    print(f"причины «{SEED_DISPOSITION}» в области решений:")
    for value, count in sorted(reasons.items()):
        print(f"  {value}: {count}")
    print(
        f"по диспозициям области решений и классам (класс: диспозиция — число; "
        f"`verification: {DECLARED_RULE_VERIFICATION}` — в скобках):"
    )
    for value in sorted(by_class):
        members = [record for record in scope if class_of(record) == value]
        cells = Counter(str(row_of(record).get("disposition", "?")) for record in members)
        tested_cells = Counter(
            str(row_of(record).get("disposition", "?"))
            for record in members
            if record.verification == DECLARED_RULE_VERIFICATION
        )
        listed = ", ".join(
            f"{name} {count} ({tested_cells[name]})" for name, count in sorted(cells.items())
        )
        print(f"  {value}: {listed}")
    tested_scope = [
        record for record in scope if record.verification == DECLARED_RULE_VERIFICATION
    ]
    print(
        f"мера покрытия запретов с `verification: {DECLARED_RULE_VERIFICATION}` "
        f"(D-05, {len(tested_scope)}):"
    )
    for value, count in sorted(
        Counter(str(row_of(record).get("disposition", "?")) for record in tested_scope).items()
    ):
        print(f"  {value}: {count}")
    # Разрешение непокрытой части (план 15-22, задача 2) — ПЕЧАТАЕТСЯ, а не судится: форму поля
    # судит модуль теста принадлежностью.
    partial_scope = [
        record
        for record in scope
        if row_of(record).get("disposition") == PARTIALLY_ENFORCED
    ]
    carrying = [
        record for record in partial_scope if PERMIT_SCOPE_UNCOVERED_FIELD in row_of(record)
    ]
    print(
        f"частичных строк области решений с `{PERMIT_SCOPE_UNCOVERED_FIELD}`: {len(carrying)}; "
        f"без поля: {len(partial_scope) - len(carrying)}"
    )
    for value, count in sorted(
        Counter(
            f"{class_of(record)} — "
            f"{'с полем' if PERMIT_SCOPE_UNCOVERED_FIELD in row_of(record) else 'без поля'} "
            f"(ветвь {branches.get(class_of(record), '—')})"
            for record in partial_scope
        ).items()
    ):
        print(f"  {value}: {count}")
    # Ответ владельца по строкам (план 15-32) — ПЕЧАТАЕТСЯ, а не судится: строки, принуждённые
    # правилом преемника, и строки с разрешением строки (целиком или остатка).
    successors = [record for record in scope if SUPERSEDED_BY_FIELD in row_of(record)]
    permits = _row_permits(document)
    permitted_rows = [
        record
        for record in scope
        if str(record.identity) in permits
        and str(record.identity)
        in (row_of(record).get(PERMIT_SCOPE_FIELD), row_of(record).get(PERMIT_SCOPE_UNCOVERED_FIELD))
    ]
    print(
        f"строк области решений с `{SUPERSEDED_BY_FIELD}` (принуждение преемника): "
        f"{len(successors)}; с разрешением строки (`{ROW_DECISIONS_KEY}`): {len(permitted_rows)}"
    )
    print(f"итого элементов блока must_haves.prohibitions: {len(records)}")
    return 0


def _draft(root: Path) -> int:
    records = _decision_scope(census(_plan_sources(root)))
    registry = _registry_rows(load_registry(root / REGISTRY_RELATIVE_PATH))
    widths: Counter = Counter()
    recorded_among = 0
    for record in records:
        candidates = _draft_class_candidates(record)
        widths[len(candidates)] += 1
        recorded = str(registry.get(record.identity, {}).get("class", "?"))
        mark = "∈" if recorded in candidates else "∉"
        recorded_among += recorded in candidates
        listed = ", ".join(candidates) if candidates else "—"
        print(f"{record.identity}  записан={recorded} {mark} кандидаты[{len(candidates)}]: {listed}")
    print(f"ЧЕРНОВАЯ РАЗБИВКА: область решений (фаза {DECISION_SCOPE_PHASE}) — {len(records)}")
    for width in sorted(widths):
        print(f"  кандидатов {width}: {widths[width]}")
    print(f"  многозначных (кандидатов ≥ 2): {sum(c for w, c in widths.items() if w >= 2)}")
    print(f"  беспризорных (кандидатов 0): {widths[0]}")
    print(f"  записанный класс среди кандидатов черновика: {recorded_among} из {len(records)}")
    return 0


def _reconcile(root: Path) -> int:
    for line in reconcile_lines(_plan_sources(root)):
        print(line)
    return 0


def _lock_registry_write(root: Path, writer, *args) -> int:
    """Сериализовать CLI-писателей по стабильному каталогу, который переживает os.replace."""
    directory = (root / REGISTRY_RELATIVE_PATH).parent.resolve()
    try:
        fd = os.open(directory, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            return writer(root, *args)
        finally:
            os.close(fd)
    except BrokenPipeError:
        raise
    except OSError as error:
        raise CensusError(f"запись реестра: {error}") from error


def _seed(root: Path) -> int:
    path = root / REGISTRY_RELATIVE_PATH
    existing = load_registry(path) if path.exists() else None
    document = seed_registry(census(_plan_sources(root)), existing, date.today().isoformat())
    text = dump_registry(document)
    if path.exists() and path.read_text(encoding="utf-8") == text:
        print(f"реестр не изменился: {document['rows_declared']} строк")
        return 0
    path.write_text(text, encoding="utf-8")
    print(f"реестр записан: {document['rows_declared']} строк → {path.relative_to(root)}")
    return 0


def _record(root: Path, arguments: argparse.Namespace) -> int:
    """Режим `--record`: одна запись меры покрытия и реестр, записанный `dump_registry`.

    Формат строки прежний — одна строка YAML на запрет; отказ `record_coverage` поднимается до
    записи файла, и файл тогда не меняется ни на символ.
    """
    path = root / REGISTRY_RELATIVE_PATH
    document = load_registry(path)
    sources = _plan_sources(root)
    if arguments.disposition == PERMITTED:
        # Разрешение строки (план 15-32): флаги меры покрытия при нём ложны — отказ по имени.
        stray = [
            flag
            for flag, value in (
                ("--rule", arguments.rule),
                ("--coverage-note", arguments.coverage_note),
                ("--permit-uncovered", arguments.permit_uncovered),
                ("--superseded-by", arguments.superseded_by),
            )
            if value
        ]
        if stray:
            raise CensusError(
                f"`--disposition {PERMITTED}` пишет разрешение строки, а не меру покрытия: "
                f"флаги {', '.join(stray)} при нём не принимаются"
            )
        row = record_row_permission(document, census(sources), arguments.record)
        path.write_text(dump_registry(document), encoding="utf-8")
        print(
            f"записано: {row['plan']}#{row['index']} — {row['disposition']}; "
            f"{PERMIT_SCOPE_FIELD}: {row[PERMIT_SCOPE_FIELD]}"
        )
        return 0
    row = record_coverage(
        document,
        census(sources),
        arguments.record,
        arguments.disposition,
        arguments.rule or [],
        arguments.coverage_note,
        arguments.permit_uncovered,
        root / SUITE_PREFIX.rstrip("/"),
        superseded_by=arguments.superseded_by or [],
        known_plans=plan_numbers(sources),
    )
    path.write_text(dump_registry(document), encoding="utf-8")
    successors = row.get(SUPERSEDED_BY_FIELD)
    print(
        f"записано: {row['plan']}#{row['index']} — {row['disposition']}; "
        f"{RULE_NAME_FIELD}: {row[RULE_NAME_FIELD]}; {RULE_SITE_FIELD}: {row[RULE_SITE_FIELD]}"
        + (f"; {SUPERSEDED_BY_FIELD}: {successors}" if successors else "")
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    """Вход прибора. Каждый вид порчи ввода проходит путём `ОТКАЗ:`.

    Порча шапки плана, ключ без значения, испорченный документ реестра, его строка или решение
    по классу — `CensusError`, и она печатается строкой `ОТКАЗ: …` в поток ошибок с кодом 1,
    а не трассой мимо этого пути (IN-01, IN-02, план 15-20).
    """
    parser = argparse.ArgumentParser(
        description="Перепись запретов планов вехи.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Новый план:\n"
            "  1. Добавьте план и выполните --seed-registry. После засева --check отклоняет\n"
            "     новые строки до разбора.\n"
            "  2. Прочтите запрет в контексте плана, получите решение владельца для своей области\n"
            "     и запишите класс и диспозицию. D-03 действует для однозначных дополнений к\n"
            "     согласованной области Фазы 23.\n"
            "  3. Запишите scope_id, scope_phases и scope_digest в class_decisions,\n"
            "     укажите счётчики классов, владельца, дату и основание. Вычислите отпечаток\n"
            "     через _decision_digest(rows) по plan, index, statement_digest и class\n"
            "     всех строк области.\n"
            "  4. Перед приёмкой выполните --check и\n"
            "     uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q"
        ),
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="биекция и решения во всех фазах")
    mode.add_argument("--list", action="store_true", help="перечень записей")
    mode.add_argument("--breakdown", action="store_true", help="разбивка по фазам и полям")
    mode.add_argument("--reconcile", action="store_true", help="сличение с сетями по строке")
    mode.add_argument("--seed-registry", action="store_true", help="засев скелета реестра")
    mode.add_argument("--apply-review", action="store_true", help="применить подтверждённый разбор Фазы 23")
    mode.add_argument(
        "--review", metavar="РЕЖИМ",
        help="сверка партии 01…11, all, cases, resolved, offer, approved, additions, preview, applied, gaps или final",
    )
    mode.add_argument(
        "--draft-classes", action="store_true", help="черновая разбивка: ВСЕ кандидаты"
    )
    mode.add_argument(
        "--record",
        metavar="ТОЖДЕСТВО",
        help="запись меры покрытия строки области решений (путь#N либо уникальный хвост)",
    )
    parser.add_argument("--phase", help="только эта фаза (с --list), например 10")
    parser.add_argument("--class", dest="klass", help="только этот класс (с --list)")
    parser.add_argument(
        "--evidence", action="store_true", help="обязательная сверка доказательств (с --review)",
    )
    parser.add_argument(
        "--disposition",
        choices=(*COVERAGE_DISPOSITIONS, PERMITTED),
        help="мера покрытия либо разрешение строки `permitted` (с --record)",
    )
    parser.add_argument(
        "--superseded-by",
        action="append",
        metavar="ТОЖДЕСТВО|ФАЗА-ПЛАН",
        help="преемник формулировки (с --record, план 15-32); повторяется",
    )
    parser.add_argument(
        "--rule",
        action="append",
        metavar="tests/…py::имя",
        help="правило меры покрытия (с --record); повторяется для нескольких правил",
    )
    parser.add_argument(
        "--coverage-note", help="непокрытая часть предмета у частичной (с --record)"
    )
    parser.add_argument(
        "--permit-uncovered",
        action="store_true",
        help="непокрытая часть частичной строки разрешена разрешением её класса (с --record)",
    )
    arguments = parser.parse_args(argv)
    if arguments.phase is not None and not arguments.list:
        parser.error("--phase применим только с --list")
    if arguments.klass is not None and not arguments.list:
        parser.error("--class применим только с --list")
    if arguments.evidence and arguments.review is None:
        parser.error("--evidence применим только с --review")
    record_flags = (
        arguments.disposition is not None
        or arguments.rule is not None
        or arguments.coverage_note is not None
        or arguments.permit_uncovered
        or arguments.superseded_by is not None
    )
    if record_flags and arguments.record is None:
        parser.error(
            "--disposition, --rule, --coverage-note, --permit-uncovered и --superseded-by — "
            "только с --record"
        )
    if arguments.record is not None and arguments.disposition is None:
        parser.error("--record требует --disposition")
    try:
        if arguments.record is not None:
            return _lock_registry_write(TREE_ROOT, _record, arguments)
        if arguments.check:
            return _check(TREE_ROOT)
        if arguments.apply_review:
            return _lock_registry_write(TREE_ROOT, _apply_review)
        if arguments.review is not None:
            return _review(TREE_ROOT, arguments.review, require_evidence=arguments.evidence)
        if arguments.list:
            return _list(TREE_ROOT, arguments.phase, arguments.klass)
        if arguments.breakdown:
            return _breakdown(TREE_ROOT)
        if arguments.reconcile:
            return _reconcile(TREE_ROOT)
        if arguments.draft_classes:
            return _draft(TREE_ROOT)
        return _lock_registry_write(TREE_ROOT, _seed)
    except CensusError as error:
        print(f"ОТКАЗ: {error}", file=sys.stderr)
        return 1
    except BrokenPipeError:
        # Читатель закрыл канал (`--list | head`): перечень ему больше не нужен, и это не
        # отказ прибора. Поток вывода переводится в пустоту, чтобы интерпретатор не упал при
        # его закрытии на выходе.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0


if __name__ == "__main__":
    sys.exit(main())
