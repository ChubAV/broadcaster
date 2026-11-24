---
id: send-code-status-reveals-account
created: 2026-10-07
source: 14-VERIFICATION.md WR-03 / W-R2-02 / Q4; 14-REVIEW.md WR-03; решение владельца `chubav` 2026-10-07 (перепринятие R-14-02)
area: auth / безопасность
severity: medium
addressee: отложенная работа по перечислению адресов (`14-CONTEXT.md` §Deferred Ideas)
audit_acknowledged:
  milestone: v2.1
  at: 2026-10-08
---

> **СТАТУС 2026-11-24: отработано quick-задачей 261124-ei9.** Оба шага отправки кода (`/register/send-code`, `/forgot-password/send-code`), оба шага повтора и оба шага подтверждения больше не различают адреса по трём признакам: статус/текст/экран — оба исхода 200 и один экран кода с общей нейтральной строкой; минута между кодами — на каждый не-минутный запрос заводится запись кода, холостая для занятого и неизвестного адреса; время ответа — письма уходят `BackgroundTasks` после ответа. Решения владельца: занятому адресу регистрации уходит новое письмо о попытке регистрации (без кода), неизвестному адресу восстановления — ни одного письма; подтверждение не принимает даже точный код холостой записи. Свидетели — `tests/test_pages/test_send_code_parity.py` и четыре переписанных правила: `test_an_unknown_email_lands_on_the_code_screen_like_a_known_one_on_both_transports`, `test_a_taken_email_lands_on_the_code_screen_like_a_free_one_on_both_transports` (`test_auth_transport.py`), `test_send_code_unknown_email` (`test_password_reset.py`), `test_send_code_for_an_existing_email_looks_like_a_free_one` (`test_registration.py`). Коммиты `fix(261124-ei9)`: `1f3bf689` (восстановление), `8dce31d1` (регистрация).

# Код ответа шагов отправки кода раскрывает существование учётки

Фаза 14 перевела отказы форм авторизации на 422 (решение D-03). На двух шагах отправки кода это
сделало исход различимым по одной строке статуса — однобитовый оракул перечисления адресов:

| Маршрут | Адрес занят / известен | Адрес свободен / неизвестен |
|---|---|---|
| `POST /forgot-password/send-code` | 200 (`respond_screen`, `app/pages/auth.py:841`) | 422 (`respond_field_error`, `:818`) |
| `POST /register/send-code` | 422 (`respond_field_error`, `:311`) | 200 (`respond_screen`) |

До фазы оба исхода отвечали 200 (`git show fd69a26a:app/pages/auth.py` — ноль `status_code=422`).
Тексты («Пользователь с таким email не найден», «Этот email уже зарегистрирован») раскрывали то же
и раньше — это давний долг `14-CONTEXT.md` §Deferred Ideas «Перечисление адресов»; новое здесь —
машиночитаемость без разбора тела. Пока нет сверки источника запроса (CR-01, R-14-01), оракул
достижим и со стороннего сайта.

Риск принят владельцем с исправленным основанием (`14-SECURITY.md`, R-14-02, 2026-10-07); этот
todo — адресат починки.

**Что сделать:** чинить вместе с перечислением адресов целиком — уравнять ОБА признака (текст и
код) у обоих исходов каждого шага, например общим ответом «если адрес подходит, код отправлен».
Только код уравнивать бессмысленно: текст раскрывает то же.

**Ловушка:** правило
`tests/test_pages/test_auth_transport.py::test_an_unknown_email_keeps_the_address_and_answers_422_on_both_transports`
закрепляет 422 на неизвестном адресе, а `tests/test_pages/test_registration.py::test_send_code_rejects_existing_email`
— 422 на занятом (`assert response.status_code == 422`). Починка их покраснит — это ожидаемо:
правила переписываются вместе с поведением, а не возвращают 422 ради зелени.
