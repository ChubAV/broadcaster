---
id: session-cookie-without-secure-flag
created: 2026-08-21
source: 05.1-REVIEW.md (CR-03)
area: auth / транспорт
severity: critical
audit_acknowledged:
  milestone: v2.0
  at: 2026-08-25
---

> **СТАТУС 2026-11-24: отработано Фазой 6 (v2.0); запись тогда не перенесли в `completed/`.** Коммиты `11db89ae` и `db5b4139` (план 06-02): признак `secure` берётся из настройки `cookie_secure` (`app/pages/auth.py:101`), на бою `COOKIE_SECURE: ${COOKIE_SECURE:-true}` (`docker-compose.prod.yml:43`) с объявленным аварийным выключателем, HSTS — `nginx/nginx.conf.template:57`. `06-VERIFICATION.md` — «CR-03 (долг 05.1) — ✓ SATISFIED». Свидетели `tests/test_pages/test_auth_transport.py` зелены при перепрогоне 2026-11-24. ⚠️ Значение `COOKIE_SECURE` в боевом `.env` этой записью НЕ проверено: умолчание кода — `False`, умолчание compose — `true`; явное `COOKIE_SECURE=false` в `.env` выключило бы флаг. ✓ Сверено 2026-11-24: в боевом `.env` строки `COOKIE_SECURE` нет, `docker exec web-broadcaster printenv COOKIE_SECURE` → `true`, nginx — «SSL certificate found, starting with HTTPS».

# Cookie сессии выставляется без флага `secure`

## Где

`app/pages/auth.py:56`, `:341`.

## Цена

nginx делает 301 с :80 на :443, но cookie уходит в ответе ДО редиректа — то есть
открытым текстом по незашифрованному соединению. HSTS в шаблонах nginx нет, так
что первый запрос браузера по http ничем не предотвращён.

## Что чинить

`secure=True` на обе установки cookie — И проверить, что HTTPS жив на всех
входах, иначе вход сломается целиком (cookie просто не сохранится). Добавить
HSTS в шаблон nginx.

⚠️ Правка трогает боевой вход. Порядок: сперва убедиться в HTTPS, потом флаг.
