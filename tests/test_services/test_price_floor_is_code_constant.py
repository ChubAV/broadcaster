"""D-02 и запреты Фазы 5 (PAY-04, Фаза 22): порог цены — константа кода и ничего больше.

Предмет — три закрепления, которые продукт обязан сохранять и после этой фазы:
порог неправдоподобной цены есть константа КОДА, а не настройка (D-02, владелец
отверг оба варианта «настройкой» и «из истории оплат»); приложение не судит цену
при старте (Фаза 5, `05-28-PLAN.md`, `05-34-PLAN.md`); вебхук не судит цену
вовсе (D-29 Фазы 5: списанные деньги обязаны дать месяц).

Почему по дереву `ast`, а не поиском по тексту: имена внутри строк и комментариев
не считаются — а в этих файлах комментарии нарочно называют и порог, и проверку.
"""

import ast
from decimal import Decimal
from pathlib import Path

from app.config import Settings
from app.services.payment_service import MIN_PLAUSIBLE_PRICE

REPO = Path(__file__).resolve().parents[2]
PAYMENT_SERVICE_PY = REPO / "app" / "services" / "payment_service.py"
CONFIG_PY = REPO / "app" / "config.py"
CHECK_NAME = "subscription_price_is_plausible"
FLOOR_NAMES = {CHECK_NAME, "MIN_PLAUSIBLE_PRICE", "ImplausiblePriceError"}


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _names_in(node: ast.AST) -> set[str]:
    """Все имена, на которые ссылается узел: переменные, атрибуты, ввозимые имена."""
    found: set[str] = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Name):
            found.add(child.id)
        elif isinstance(child, ast.Attribute):
            found.add(child.attr)
        elif isinstance(child, ast.alias):
            found.add(child.name)
    return found


def _module_functions(tree: ast.Module) -> dict[str, ast.AST]:
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def _reachable_from(entry: str, functions: dict[str, ast.AST]) -> set[str]:
    """Функции модуля, достижимые из `entry` по именам внутри тел."""
    seen = {entry}
    queue = [entry]
    while queue:
        for name in _names_in(functions[queue.pop()]):
            if name in functions and name not in seen:
                seen.add(name)
                queue.append(name)
    return seen


def test_the_floor_is_a_code_constant_of_one_hundred_roubles():
    """Порог равен 100.00, а над объявлением стоит ссылка на решение D-02."""
    assert MIN_PLAUSIBLE_PRICE == Decimal("100.00")

    lines = PAYMENT_SERVICE_PY.read_text(encoding="utf-8").splitlines()
    declaration = next(
        index
        for index, line in enumerate(lines)
        if line.startswith("MIN_PLAUSIBLE_PRICE = ")
    )
    above = "\n".join(lines[max(0, declaration - 15) : declaration])
    assert "D-02" in above, "над константой порога нет ссылки на решение D-02"


def test_the_floor_is_not_a_setting():
    """В `Settings` нет поля порога; единственное поле цены — `subscription_price`."""
    fields = list(Settings.model_fields)
    banned = ("floor", "plausib", "min_price", "price_threshold")
    offenders = [name for name in fields if any(part in name for part in banned)]
    assert offenders == [], f"порог заведён настройкой: {offenders}"
    price_fields = [name for name in fields if "price" in name]
    assert price_fields == ["subscription_price"], price_fields


def test_the_config_still_declares_a_single_price_number():
    """Комментарий «единственное число цены» и значение по умолчанию на месте."""
    text = CONFIG_PY.read_text(encoding="utf-8")
    assert "ЕДИНСТВЕННОЕ ЧИСЛО ЦЕНЫ В КОНФИГЕ" in text
    assert 'subscription_price: str = "3000.00"' in text


def test_the_webhook_never_asks_the_price_floor():
    """Ни вебхук, ни достижимые из него функции модуля не ссылаются на порог цены."""
    functions = _module_functions(_tree(PAYMENT_SERVICE_PY))
    reachable = _reachable_from("handle_webhook", functions)
    assert {"handle_webhook", "_claim_payment", "_apply_extension"} <= reachable, (
        f"разбор потерял путь вебхука: {sorted(reachable)}"
    )
    for name in sorted(reachable):
        hits = _names_in(functions[name]) & FLOOR_NAMES
        assert not hits, f"путь вебхука `{name}` судит цену: {sorted(hits)}"


def test_the_plausibility_check_lives_only_in_create_payment():
    """Проверка зовётся ровно из `create_payment`; конфиг, запуск и страница её не знают."""
    functions = _module_functions(_tree(PAYMENT_SERVICE_PY))
    callers = sorted(
        name
        for name, node in functions.items()
        if any(
            isinstance(child, ast.Call)
            and isinstance(child.func, ast.Name)
            and child.func.id == CHECK_NAME
            for child in ast.walk(node)
        )
    )
    assert callers == ["create_payment"], callers

    for relative in ("app/config.py", "app/main.py", "app/pages/billing.py"):
        names = _names_in(_tree(REPO / relative))
        assert CHECK_NAME not in names, f"{relative} знает проверку цены"
