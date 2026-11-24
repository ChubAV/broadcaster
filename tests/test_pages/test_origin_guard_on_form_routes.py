"""Гард происхождения на изменяющих ФОРМАХ — третий гейт полноты (Фаза 21, D-06).

ЗАЧЕМ ЭТОТ ФАЙЛ СУЩЕСТВУЕТ. Первый гейт полноты стережёт все изменяющие маршруты
административного модуля (`test_admin_panel.py`), второй — POST-маршруты с путём
на `/delete` вне админки (`test_origin_guard_on_destructive_routes.py`). Изменяющие
формы — создание, правка и тумблер расписания (долг `WR-06` Фазы 10), экраны
авторизации (долг `CR-01` Фазы 14) — не лежали во вселенной НИ ОДНОГО из них, и
снятая со сверки строка не покраснила бы ничего, кроме общего числа мест вызова,
без имени маршрута. Вселенная расписаний заведена планом 21-02; вселенная
авторизации — все десять POST `app/pages/auth.py`, включая возврат из имперсонации
(`stop_impersonation`), — внесена планом 21-04 (CR-01 Фазы 14, критерий 2 роадмапа).

ПОЧЕМУ ОТДЕЛЬНЫЙ МОДУЛЬ, А НЕ РАСШИРЕНИЕ СОСЕДНЕГО (разведка Фазы 21, Q2).
(1) Вселенная соседнего гейта — «POST и путь на `/delete`», с числами в обе
стороны. (2) Единственный механизм его расширения — изъятие по владению — ломается
на втором изъятии: распаковка `(ADMIN_MODULE,)` уронила бы ввоз двух модулей.
(3) `schedules_delete` уже живёт там, поэтому вселенная расписаний ЭТОГО гейта —
три маршрута БЕЗ `/delete`. (4) Реестр вселенных форм стоит в СТАРОМ файле (рядом
с `ADMIN_MODULE`), а правила — здесь: объединение границы вселенных обязано видеть
третью вселенную без цикла ввоза.

ПРАВИЛО ЧИТАЕТ ДЕРЕВО, А НЕ ТЕКСТ: поиск строки считал бы вхождение в докстринге.
ВСЕЛЕННАЯ НАЗВАНА ЧИСЛОМ И РЕЕСТРОМ ИМЁН В ОБЕ СТОРОНУ (`WR-05` Фазы 10), чтобы
«полнота» нельзя было прочитать как закрытую поверхность. МЕСТО СВЕРКИ принуждается
тоже: канон `ORIGIN_CHECK_BOUNDARY` (`app/pages/common.py`) прежде не принуждался
ничем (D-03).

ЧЕГО МОДУЛЬ НЕ ДОКАЗЫВАЕТ: он не утверждает, что гард ЗАЩИЩАЕТ (граница
`is_same_origin` объявлена его докстрингом и здесь не пересматривается), — только
что вызов СТОИТ, стоит ГДЕ ПОЛОЖЕНО и что пятая форма не появится без решения.
"""
import ast
import re

from tests.test_pages.test_origin_guard_on_destructive_routes import (
    FORM_ROUTE_UNIVERSES,
    FORM_UNIVERSE_ALL_POST,
    FORM_UNIVERSE_POST_WITHOUT_DELETE,
    ORIGIN_GUARD,
    _calls_the_origin_guard,
    _handlers_with_method,
    _pages_sources,
    form_route_handlers,
)

# Вселенная имён по модулям — СОБРАНА ЧТЕНИЕМ ДЕРЕВА, а не выведена из разбора
# теста: правило сличает её с найденным в обе стороны.
FORM_ROUTE_HANDLERS: dict[str, frozenset[str]] = {
    "schedules.py": frozenset(
        {"schedules_create", "schedules_update", "schedules_toggle"}
    ),
    # Все десять POST модуля авторизации (CR-01 Фазы 14, план 21-04), включая
    # `stop_impersonation`: изъятий по имени нет (D-06).
    "auth.py": frozenset(
        {
            "login_submit",
            "register_send_code",
            "register_verify",
            "register_resend_code",
            "register_complete",
            "stop_impersonation",
            "forgot_password_send_code",
            "forgot_password_verify",
            "forgot_password_resend_code",
            "forgot_password_reset",
        }
    ),
}

# ЛЕТОПИСЬ ЧИСЛА ИЗМЕНЯЮЩИХ ФОРМ ВО ВСЕЛЕННОЙ ГЕЙТА:
#   0 → 3, Фаза 21, план 21-02: заведена вселенная расписаний — создание, правка и
#   тумблер (`/schedules/new`, `/schedules/{id}/edit`, `/schedules/{id}/toggle`).
#   Молча выросшее число означает форму, о сверке которой никто не думал; молча
#   похудевшее — гейт, тихо сузивший предмет.
#   3 → 13, Фаза 21, план 21-04, задача 3: вошла вселенная авторизации — ВСЕ десять
#   POST `app/pages/auth.py` (вход, четыре шага регистрации, возврат из
#   имперсонации, четыре шага восстановления). ПОСТАВЛЕНО ПРОГОНОМ покрасневшего
#   правила, дословно: `ЧИСЛО ИЗМЕНЯЮЩИХ ФОРМ РАЗОШЛОСЬ С ДЕРЕВОМ: найдено 13,
#   объявлено 3` — вместе с `НАЙДЕНО, НО НЕ ОБЪЯВЛЕНО в auth.py` (десять имён) и
#   `КЛЮЧИ ТРЁХ РЕЕСТРОВ РАЗОШЛИСЬ`, пока реестры имён и размещения не знали модуля.
FORM_ROUTES_DECLARED = 13

# Две формы размещения сверки, которые знает правило. Расписания — вторая (канон
# `ORIGIN_CHECK_BOUNDARY`: после прав, до чтения целевой строки); авторизации —
# первая (до любого обращения к базе; зарегистрирована планом 21-04).
PLACEMENT_FIRST_STATEMENT = "первая инструкция тела после докстринга"
PLACEMENT_AFTER_THE_RIGHTS_CHECK = "инструкция сразу после блока if not user:"

FORM_ROUTE_GUARD_PLACEMENT: dict[str, str] = {
    "schedules.py": PLACEMENT_AFTER_THE_RIGHTS_CHECK,
    "auth.py": PLACEMENT_FIRST_STATEMENT,
}

# Блок гарда целиком — условие вместе с комментариями между ним и отказом. Вырезать
# одну строку условия оставило бы висящий `return` и уронило РАЗБОР, а не гейт.
GUARD_BLOCK = re.compile(
    r"[ \t]*if not " + ORIGIN_GUARD + r"\(request\):\n"
    r"(?:[ \t]*#.*\n)*"
    r"[ \t]*return Response\(status_code=403\)\n"
)

_POST = frozenset({"post"})


# =============================================================================
# Разборщики
# =============================================================================


def form_routes_without_the_origin_guard(
    module_name: str,
    source: str,
    universes: dict[str, str] = FORM_ROUTE_UNIVERSES,
) -> set[str]:
    """Изменяющие формы вселенной модуля, НЕ зовущие гард — по ВЫЗОВУ в дереве."""
    return {
        name
        for name, handler in form_route_handlers(module_name, source, universes).items()
        if not _calls_the_origin_guard(handler)
    }


def _is_the_guard_block(statement: ast.stmt) -> bool:
    """`if not is_same_origin(request): ...` — условие, а не просто вызов где-то."""
    if not isinstance(statement, ast.If):
        return False
    test = statement.test
    if not (isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not)):
        return False
    call = test.operand
    return (
        isinstance(call, ast.Call)
        and isinstance(call.func, ast.Name)
        and call.func.id == ORIGIN_GUARD
        and len(call.args) == 1
        and isinstance(call.args[0], ast.Name)
        and call.args[0].id == "request"
    )


def _is_the_rights_block(statement: ast.stmt) -> bool:
    """`if not user: ...` — блок прав."""
    return (
        isinstance(statement, ast.If)
        and isinstance(statement.test, ast.UnaryOp)
        and isinstance(statement.test.op, ast.Not)
        and isinstance(statement.test.operand, ast.Name)
        and statement.test.operand.id == "user"
    )


def _assigns_user(statement: ast.stmt) -> bool:
    return (
        isinstance(statement, ast.Assign)
        and len(statement.targets) == 1
        and isinstance(statement.targets[0], ast.Name)
        and statement.targets[0].id == "user"
    )


def _body_without_docstring(handler: ast.AST) -> list[ast.stmt]:
    body = list(handler.body)  # type: ignore[attr-defined]
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        body = body[1:]
    return body


def guard_placement_complaints(
    module_name: str,
    source: str,
    placement: str,
    universes: dict[str, str] = FORM_ROUTE_UNIVERSES,
) -> list[str]:
    """Обработчики вселенной, у которых сверка стоит НЕ там, где её место.

    Узнаётся сверка как `ast.If`, чьё условие — `not` над вызовом имени гарда с
    единственным аргументом `request`. Ведущий докстринг пропускается.
    """
    complaints: list[str] = []
    for name, handler in form_route_handlers(module_name, source, universes).items():
        body = _body_without_docstring(handler)
        where = f"{module_name}::{name}"

        if placement == PLACEMENT_FIRST_STATEMENT:
            if not body or not _is_the_guard_block(body[0]):
                complaints.append(
                    f"{where}: сверка источника не первая инструкция тела "
                    f"(ожидалось: {placement})"
                )
        elif placement == PLACEMENT_AFTER_THE_RIGHTS_CHECK:
            rights_at = next(
                (i for i, stmt in enumerate(body) if _is_the_rights_block(stmt)),
                None,
            )
            before_is_clean = rights_at is not None and all(
                _assigns_user(stmt) for stmt in body[:rights_at]
            )
            guard_follows = (
                rights_at is not None
                and rights_at + 1 < len(body)
                and _is_the_guard_block(body[rights_at + 1])
            )
            if not (before_is_clean and guard_follows):
                complaints.append(
                    f"{where}: сверка источника не стоит сразу после блока прав "
                    f"(ожидалось: {placement}) — до неё читается что-то кроме "
                    "присваивания `user`, либо блока прав нет, либо сверки нет"
                )
        else:
            raise ValueError(f"неизвестная форма размещения сверки: {placement!r}")
    return complaints


def form_route_universe_complaints(sources: dict[str, str]) -> list[str]:
    """Чем найденная разбором вселенная форм разошлась с объявленной."""
    if not sources:
        return [
            "АНТИВАКУУМ: на разбор не подано НИ ОДНОГО модуля страничного слоя — "
            "правило вселенной форм зеленело бы пустым множеством"
        ]

    complaints: list[str] = []
    if not (
        set(FORM_ROUTE_UNIVERSES)
        == set(FORM_ROUTE_HANDLERS)
        == set(FORM_ROUTE_GUARD_PLACEMENT)
    ):
        complaints.append(
            "КЛЮЧИ ТРЁХ РЕЕСТРОВ РАЗОШЛИСЬ: вселенные "
            f"{sorted(FORM_ROUTE_UNIVERSES)}, имена {sorted(FORM_ROUTE_HANDLERS)}, "
            f"размещение {sorted(FORM_ROUTE_GUARD_PLACEMENT)}"
        )

    registered_posts = {
        module: _handlers_with_method(sources[module], _POST)
        for module in FORM_ROUTE_UNIVERSES
        if module in sources
    }
    if not any(registered_posts.values()):
        return complaints + [
            "АНТИВАКУУМ: в зарегистрированных модулях не найдено НИ ОДНОГО "
            "POST-маршрута — разбор декораторов перестал их узнавать"
        ]

    found_total = 0
    for module in FORM_ROUTE_UNIVERSES:
        if module not in sources:
            complaints.append(f"зарегистрированный модуль {module} не подан на разбор")
            continue
        found = set(form_route_handlers(module, sources[module]))
        declared = set(FORM_ROUTE_HANDLERS.get(module, frozenset()))
        found_total += len(found)
        if found - declared:
            complaints.append(
                f"НАЙДЕНО, НО НЕ ОБЪЯВЛЕНО в {module}: {sorted(found - declared)}"
            )
        if declared - found:
            complaints.append(
                f"ОБЪЯВЛЕНО, НО НЕ НАЙДЕНО в {module}: {sorted(declared - found)}"
            )

    if found_total != FORM_ROUTES_DECLARED:
        complaints.append(
            f"ЧИСЛО ИЗМЕНЯЮЩИХ ФОРМ РАЗОШЛОСЬ С ДЕРЕВОМ: найдено {found_total}, "
            f"объявлено {FORM_ROUTES_DECLARED}"
        )
    return complaints


# =============================================================================
# Правила
# =============================================================================


def test_the_form_route_universe_is_declared_by_name_and_number():
    """Вселенная форм названа ИМЕНАМИ в обе стороны и ЧИСЛОМ."""
    complaints = form_route_universe_complaints(_pages_sources())

    assert complaints == [], "\n".join(complaints)


def test_every_form_route_checks_the_origin():
    """Каждая изменяющая форма вселенной зовёт гард происхождения."""
    sources = _pages_sources()

    missing = {
        f"{module}::{name}"
        for module in FORM_ROUTE_UNIVERSES
        for name in form_routes_without_the_origin_guard(module, sources[module])
    }

    assert not missing, (
        "изменяющая форма не сверяет источник запроса: "
        + ", ".join(sorted(missing))
        + ". Аутентификация проекта идёт cookie — браузер приложит её к "
        "межсайтовой форме сам, и запрос со стороннего сайта неотличим от своего"
    )


def test_the_origin_guard_stands_where_its_module_puts_it():
    """Сверка стоит там, где положено модулю (канон `ORIGIN_CHECK_BOUNDARY`, D-03)."""
    sources = _pages_sources()

    complaints = [
        complaint
        for module, placement in FORM_ROUTE_GUARD_PLACEMENT.items()
        for complaint in guard_placement_complaints(module, sources[module], placement)
    ]

    assert complaints == [], "\n".join(complaints)


# =============================================================================
# Отрицательные контроли
# =============================================================================

_SYNTHETIC_FORM_ROUTES = '''
from fastapi import APIRouter, Request, Response

router = APIRouter()


@router.post("/widgets/new")
async def widgets_create(request: Request):
    if not is_same_origin(request):
        return Response(status_code=403)
    return Response(status_code=204)


@router.post("/widgets/rename")
async def widgets_rename(request: Request):
    return Response(status_code=204)


@router.post("/widgets/{widget_id}/delete")
async def widgets_delete(request: Request):
    return Response(status_code=204)
'''


def test_control_a_synthetic_form_route_without_the_guard_is_named():
    """Критерий 2 роадмапа в общей форме: подложенная форма без сверки краснеет."""
    parsed = set(_handlers_with_method(_SYNTHETIC_FORM_ROUTES, _POST))
    assert parsed == {"widgets_create", "widgets_rename", "widgets_delete"}, (
        f"разбор синтетики нашёл {sorted(parsed)} — антивакуум разбора"
    )

    on_all_post = form_routes_without_the_origin_guard(
        "widgets.py",
        _SYNTHETIC_FORM_ROUTES,
        {"widgets.py": FORM_UNIVERSE_ALL_POST},
    )
    assert on_all_post == {"widgets_rename", "widgets_delete"}

    without_delete = form_routes_without_the_origin_guard(
        "widgets.py",
        _SYNTHETIC_FORM_ROUTES,
        {"widgets.py": FORM_UNIVERSE_POST_WITHOUT_DELETE},
    )
    assert without_delete == {"widgets_rename"}


def test_control_stripping_the_guard_from_a_live_module_names_its_whole_universe():
    """Вырезание блоков сверки из боевого модуля: правило называет ВСЮ вселенную."""
    sources = _pages_sources()

    for module in FORM_ROUTE_UNIVERSES:
        original = sources[module]
        guarded_posts = [
            name
            for name, handler in _handlers_with_method(original, _POST).items()
            if _calls_the_origin_guard(handler)
        ]

        stripped, removed = GUARD_BLOCK.subn("", original)

        assert removed == len(guarded_posts), (
            f"подмена сняла {removed} блоков сверки из {len(guarded_posts)} в "
            f"{module} — контроль проверял бы дерево, в котором сверка местами "
            "осталась"
        )
        assert ORIGIN_GUARD in stripped, (
            "из подменённого исходника исчез и ввоз гарда: контроль перестал "
            "доказывать, что правило смотрит на ВЫЗОВ, а не на текст"
        )

        named = form_routes_without_the_origin_guard(module, stripped)

        assert named == set(FORM_ROUTE_HANDLERS[module]), (
            f"ПРАВИЛО НЕ ЗАМЕТИЛО СНЯТУЮ СВЕРКУ в {module}: названо "
            f"{sorted(named)} из {sorted(FORM_ROUTE_HANDLERS[module])}"
        )


_UNGUARDED_AUTH_HANDLER = '''


@router.post("/login/second-factor")
async def login_second_factor(request: Request):
    return Response(status_code=204)
'''


def test_control_an_unguarded_handler_appended_to_the_live_auth_module_is_named():
    """Критерий 2 роадмапа на БОЕВОМ исходнике: дописанный к `auth.py` POST без сверки краснеет.

    Сильнее синтетики в вакууме: подмена — настоящий текст модуля плюс один
    обработчик, не зовущий гард. Правило обязано назвать именно его, а число
    вселенной и реестр имён — разойтись с деревом.
    """
    sources = _pages_sources()
    live = sources["auth.py"]
    appended = live + _UNGUARDED_AUTH_HANDLER

    assert len(form_route_handlers("auth.py", live)) == 10, (
        "боевой `auth.py` перестал давать десять POST — контроль подложил бы "
        "обработчик в неизвестную вселенную"
    )
    found = form_route_handlers("auth.py", appended)
    assert len(found) == 11 and "login_second_factor" in found, sorted(found)

    assert form_routes_without_the_origin_guard("auth.py", appended) == {
        "login_second_factor"
    }
    placement = guard_placement_complaints(
        "auth.py", appended, PLACEMENT_FIRST_STATEMENT
    )
    assert len(placement) == 1 and "auth.py::login_second_factor" in placement[0], (
        placement
    )

    complaints = form_route_universe_complaints({**sources, "auth.py": appended})
    assert any(
        "НАЙДЕНО, НО НЕ ОБЪЯВЛЕНО в auth.py" in c and "login_second_factor" in c
        for c in complaints
    ), complaints
    assert any(
        f"найдено {FORM_ROUTES_DECLARED + 1}, объявлено {FORM_ROUTES_DECLARED}" in c
        for c in complaints
    ), complaints


_SYNTHETIC_PLACEMENT_FIRST = '''
from fastapi import APIRouter, Request, Response

router = APIRouter()


@router.post("/widgets/late")
async def widgets_late(request: Request, db):
    """Докстринг пропускается."""
    await db.execute("select 1")
    if not is_same_origin(request):
        return Response(status_code=403)
    return Response(status_code=204)


@router.post("/widgets/early")
async def widgets_early(request: Request, db):
    """Докстринг пропускается."""
    if not is_same_origin(request):
        return Response(status_code=403)
    await db.execute("select 1")
    return Response(status_code=204)
'''

_SYNTHETIC_PLACEMENT_AFTER_RIGHTS = '''
from fastapi import APIRouter, Request, Response

router = APIRouter()


@router.post("/widgets/late")
async def widgets_late(request: Request, db):
    user = await get_user(request, db)
    if not user:
        return Response(status_code=401)
    row = await db.get(Widget, 1)
    if not is_same_origin(request):
        return Response(status_code=403)
    return Response(status_code=204)


@router.post("/widgets/right")
async def widgets_right(request: Request, db):
    user = await get_user(request, db)
    if not user:
        return Response(status_code=401)
    if not is_same_origin(request):
        return Response(status_code=403)
    row = await db.get(Widget, 1)
    return Response(status_code=204)
'''


def test_control_a_guard_below_another_statement_breaks_the_placement_rule():
    """Сверка, сдвинутая ниже другой инструкции, краснеет — по обеим формам."""
    universe = {"widgets.py": FORM_UNIVERSE_ALL_POST}

    first = guard_placement_complaints(
        "widgets.py", _SYNTHETIC_PLACEMENT_FIRST, PLACEMENT_FIRST_STATEMENT, universe
    )
    assert len(first) == 1 and "widgets.py::widgets_late" in first[0], first

    after_rights = guard_placement_complaints(
        "widgets.py",
        _SYNTHETIC_PLACEMENT_AFTER_RIGHTS,
        PLACEMENT_AFTER_THE_RIGHTS_CHECK,
        universe,
    )
    assert len(after_rights) == 1 and "widgets.py::widgets_late" in after_rights[0], (
        after_rights
    )


def test_control_the_form_route_rules_redden_on_an_empty_measure():
    """Правило вселенной краснеет и на ПУСТОМ наборе исходников (антивакуум)."""
    on_nothing = form_route_universe_complaints({})
    assert on_nothing and "АНТИВАКУУМ" in on_nothing[0], on_nothing

    on_no_routes = form_route_universe_complaints({"schedules.py": "x = 1\n"})
    assert any("АНТИВАКУУМ" in complaint for complaint in on_no_routes), on_no_routes
