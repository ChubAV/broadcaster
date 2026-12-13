# Проверки поведения для следующей вехи

Всего 170 тождеств класса product-invariant вне Фазы 10. Источник чисел —
итоговый реестр и карточки исходных партий. Для каждого тождества указана отдельная строка реестра,
исходный запрет и прилегающий контекст плана. Ссылки «Тесты» ведут к имеющимся правилам.

- Отсутствуют: 6
- Частичные: 164
- Дополнения к ответу 23-14-v1: 0. На момент ответа и при передаче сверено 756 ключей вне Фазы 10.

Группы идут от риска утраты контроля над хостом и аккаунтом к нарушению приватности,
денежных обязательств и целостности данных, затем к восстанавливаемым сбоям и ошибкам
отображения. В пределах одной отметки серьёзности группы делят приоритет. Обоснование
в каждом разделе связывает место в порядке с последствиями исходного сценария.

## Доступ веб-процесса к управлению контейнерами

- Серьёзность: Критическая
- Последствия: Появление полномочий управления контейнерами у веб-процесса затрагивает весь хост и пользователей, которых он обслуживает.
- Обоснование: Наивысший приоритет из-за масштаба доступа. Планы 22-03 и 22-05 отдельно удерживают узкий вход через очередь и снятие доступа в развёртывании.

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-03-PLAN.md#0` — `partially-enforced` — `ae12aafd60d2` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1278) · [План](../22-nadezhnost-oplaty-i-servera/22-03-PLAN.md#L69)
  - Поведение: Задачи Celery со стороны web не принимают произвольные параметры контейнера, запуск WA и MAX ограничен целым идентификатором.
  - Проверяется: Существующие задачи на двух каналах отвергают пять нецелых входов до менеджера и с целым 7 вызывают только start_container своего менеджера с этим аргументом. Имена обеих задач сравниваются с картой шва.
  - Правило: test_start_tasks_refuse_a_non_integer_account_id; test_start_wa_worker_starts_only_its_own_container; test_start_max_worker_starts_only_its_own_container; test_the_start_task_names_match_the_registered_tasks
  - Место: tests/test_worker_tasks.py:235; tests/test_worker_tasks.py:219; tests/test_worker_tasks.py:224; tests/test_pages/test_connect_workers_via_celery.py:389
  - Остаток: Набор не проверяет неизвестные именованные параметры двух задач, и в нём нет обхода реестра Celery, запрещающего появление отдельной универсальной задачи.
  - Тесты: [test_start_tasks_refuse_a_non_integer_account_id](../../../tests/test_worker_tasks.py#L235), [test_start_wa_worker_starts_only_its_own_container](../../../tests/test_worker_tasks.py#L219), [test_start_max_worker_starts_only_its_own_container](../../../tests/test_worker_tasks.py#L224), [test_the_start_task_names_match_the_registered_tasks](../../../tests/test_pages/test_connect_workers_via_celery.py#L389)
  - [Контекст исходного плана](../22-nadezhnost-oplaty-i-servera/22-03-PLAN.md#L377-L427)

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-03-PLAN.md#2` — `partially-enforced` — `4aead16feaa1` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1280) · [План](../22-nadezhnost-oplaty-i-servera/22-03-PLAN.md#L73)
  - Поведение: worker_control и импортируемый страничный слой web не загружают Docker SDK и контейнерные менеджеры.
  - Проверяется: AST worker_control проверяет Import и ImportFrom, включая менеджеров и app.worker.tasks. Свежий подпроцесс импортирует app.main, admin, accounts и шов и требует пустой список загруженных модулей Docker и менеджеров. Отдельный контроль подтверждает чувствительность пробы.
  - Правило: test_the_worker_control_module_never_imports_the_docker_sdk; test_the_web_app_does_not_import_the_docker_sdk; test_control_the_probe_sees_the_docker_sdk_when_a_manager_is_imported
  - Место: tests/test_pages/test_connect_workers_via_celery.py:397; tests/test_infra/test_web_has_no_docker_access.py:119; tests/test_infra/test_web_has_no_docker_access.py:125
  - Остаток: Подпроцесс проверяет реальный граф при начальном импорте. Условные импорты в других модулях при позднем выполнении кода во всех возможных ветвях не закреплены.
  - Тесты: [test_the_worker_control_module_never_imports_the_docker_sdk](../../../tests/test_pages/test_connect_workers_via_celery.py#L397), [test_the_web_app_does_not_import_the_docker_sdk](../../../tests/test_infra/test_web_has_no_docker_access.py#L119), [test_control_the_probe_sees_the_docker_sdk_when_a_manager_is_imported](../../../tests/test_infra/test_web_has_no_docker_access.py#L125)
  - [Контекст исходного плана](../22-nadezhnost-oplaty-i-servera/22-03-PLAN.md#L377-L427)

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-05-PLAN.md#1` — `partially-enforced` — `d669af02fdef` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1288) · [План](../22-nadezhnost-oplaty-i-servera/22-05-PLAN.md#L56)
  - Поведение: Развёртывание web не возвращает доступ к Docker через сокет, посредник, DOCKER_HOST или иной путь к демону.
  - Проверяется: Тест по обоим Compose разбирает тома, наследуемые тома, DOCKER_HOST, privileged, режимы хоста, capabilities и devices. Контроли на копии YAML показывают отказ для поддержанных вариантов и сохраняют область именно web.
  - Правило: test_web_has_no_root_equivalent_docker_access; test_control_every_root_equivalent_spelling_reddens_the_rule
  - Место: tests/test_infra/test_web_has_no_docker_access.py:227; tests/test_infra/test_web_has_no_docker_access.py:274
  - Остаток: Проверки не охватывают env_file, именованные тома с driver_opts, другие файлы Compose, ручной запуск или посредник, достижимый по конфигурации вне проверяемых ключей.
  - Тесты: [test_web_has_no_root_equivalent_docker_access](../../../tests/test_infra/test_web_has_no_docker_access.py#L227), [test_control_every_root_equivalent_spelling_reddens_the_rule](../../../tests/test_infra/test_web_has_no_docker_access.py#L274)
  - [Контекст исходного плана](../22-nadezhnost-oplaty-i-servera/22-05-PLAN.md#L182-L270)

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-05-PLAN.md#2` — `partially-enforced` — `3852e7eb605d` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1289) · [План](../22-nadezhnost-oplaty-i-servera/22-05-PLAN.md#L58)
  - Поведение: Celery сохраняет сокет в обоих Compose, а команда web, значение --forwarded-allow-ips=*, expose и healthcheck не меняются.
  - Проверяется: Контроль обнаруживает монтирование сокета у celery-worker-default в обоих Compose. Тесты боевого web отдельно утверждают один процесс, наличие и пригодность флага для прокси и привязку к скрипту старта с миграциями.
  - Правило: test_control_the_socket_owner_keeps_its_socket; test_the_web_service_runs_a_single_process; test_prod_uvicorn_is_told_to_trust_the_proxy; test_the_deploy_artifact_pins_the_header_name; test_the_service_that_terminates_the_money_paths_starts_through_the_script
  - Место: tests/test_infra/test_web_has_no_docker_access.py:233; tests/test_infra/test_web_service_is_single_process.py:241; tests/test_pages/test_https_asset_scheme.py:141; tests/test_routes/test_billing_webhook_proxy_headers.py:280; tests/test_migrations/test_deploy_applies_migrations_before_serving.py:105
  - Остаток: Пригодность прокси не требует именно значения *. Ни один найденный тест не сравнивает всю команду, expose и healthcheck web с требуемыми значениями.
  - Тесты: [test_control_the_socket_owner_keeps_its_socket](../../../tests/test_infra/test_web_has_no_docker_access.py#L233), [test_the_web_service_runs_a_single_process](../../../tests/test_infra/test_web_service_is_single_process.py#L241), [test_prod_uvicorn_is_told_to_trust_the_proxy](../../../tests/test_pages/test_https_asset_scheme.py#L141), [test_the_deploy_artifact_pins_the_header_name](../../../tests/test_routes/test_billing_webhook_proxy_headers.py#L280), [test_the_service_that_terminates_the_money_paths_starts_through_the_script](../../../tests/test_migrations/test_deploy_applies_migrations_before_serving.py#L105)
  - [Контекст исходного плана](../22-nadezhnost-oplaty-i-servera/22-05-PLAN.md#L182-L228)

## Секреты входа, QR и восстановления

- Серьёзность: Критическая
- Последствия: Раскрытый пароль, подписанный токен или идентификатор QR-сеанса может дать доступ к пользовательской учётной записи или процессу её подключения.
- Обоснование: Сопоставимо с утратой контроля над аккаунтом. Сценарии 13-01/02 и 14-01…05 прослеживают данные через формы, историю браузера, журналы и заголовки.

- `.planning/phases/13-master-podklyucheniya-telegram-po-qr-na-fragmentah/13-01-PLAN.md#0` — `partially-enforced` — `9f60ecc8912d` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L855) · [План](../../milestones/v2.1-phases/13-master-podklyucheniya-telegram-po-qr-na-fragmentah/13-01-PLAN.md#L53)
  - Поведение: Идентификатор QR-сессии передаётся только скрытым полем POST и не записывается в URL, сценарий или хранилища браузера.
  - Проверяется: Проверка старта извлекает скрытое поле и шлёт его телом следующего POST. Проверка формы утверждает точный адрес опросчика и отсутствие параметра session_id в странице и фрагменте ожидания. Проверка стартовой страницы измеряет отсутствие сценария.
  - Правило: test_the_waiting_fragment_polls_into_the_persistent_anchor; test_the_wizard_walks_from_start_to_connected; test_the_wizard_page_carries_no_client_script
  - Место: tests/test_routes/test_tg_user_auth.py:683; tests/test_routes/test_tg_user_auth.py:394; tests/test_routes/test_tg_user_auth.py:712
  - Остаток: Нет проверки хранилищ браузера и всех ответов на шаги мастера. Нулевая опись fetch не доказывает отсутствие присвоения идентификатора переменной.
  - Тесты: [test_the_waiting_fragment_polls_into_the_persistent_anchor](../../../tests/test_routes/test_tg_user_auth.py#L683), [test_the_wizard_walks_from_start_to_connected](../../../tests/test_routes/test_tg_user_auth.py#L394), [test_the_wizard_page_carries_no_client_script](../../../tests/test_routes/test_tg_user_auth.py#L712)
  - [Контекст исходного плана](../../milestones/v2.1-phases/13-master-podklyucheniya-telegram-po-qr-na-fragmentah/13-01-PLAN.md#L64-L73)

- `.planning/phases/13-master-podklyucheniya-telegram-po-qr-na-fragmentah/13-02-PLAN.md#0` — `partially-enforced` — `3353a14e1cd2` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L858) · [План](../../milestones/v2.1-phases/13-master-podklyucheniya-telegram-po-qr-na-fragmentah/13-02-PLAN.md#L43)
  - Поведение: Пароль 2FA не выдаётся в HTML или атрибутах, не сохраняется браузером и не пишется в журнал.
  - Проверяется: Неверный пароль проверяется на обоих транспортах с пустым полем и без эха. Для успешного и аварийного htmx-ответа тесты исключают секрет из тела. На неожиданной ошибке журнал перехвачен и не содержит значения.
  - Правило: test_a_wrong_password_answers_422_at_the_field_without_echo; test_a_right_password_saves_one_account_from_complete_auth; test_a_telethon_failure_on_the_password_step_is_a_fragment
  - Место: tests/test_routes/test_tg_user_auth.py:1106; tests/test_routes/test_tg_user_auth.py:1176; tests/test_routes/test_tg_user_auth.py:1205
  - Остаток: Не проверено браузерное хранилище, а логирование измерено только на ветке неожиданного исключения. Нет полной матрицы всех исходов на обоих транспортах.
  - Тесты: [test_a_wrong_password_answers_422_at_the_field_without_echo](../../../tests/test_routes/test_tg_user_auth.py#L1106), [test_a_right_password_saves_one_account_from_complete_auth](../../../tests/test_routes/test_tg_user_auth.py#L1176), [test_a_telethon_failure_on_the_password_step_is_a_fragment](../../../tests/test_routes/test_tg_user_auth.py#L1205)
  - [Контекст исходного плана](../../milestones/v2.1-phases/13-master-podklyucheniya-telegram-po-qr-na-fragmentah/13-02-PLAN.md#L140-L217)

- `.planning/phases/14-avtorizatsiya-na-htmx/14-01-PLAN.md#0` — `partially-enforced` — `631736c48fb9` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L863) · [План](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-01-PLAN.md#L59)
  - Поведение: Пароль входа не виден в теле, HTML-атрибуте, контексте шаблона или журнале.
  - Проверяется: Неверный пароль отсутствует в обоих телах 422. Прямой вызов сборщика экрана с полем password отклоняется без раскрытия значения в исключении.
  - Правило: test_a_wrong_password_redraws_the_login_screen_on_both_transports; test_the_screen_builders_refuse_a_password_in_the_context
  - Место: tests/test_pages/test_auth_transport.py:164; tests/test_pages/test_auth_transport.py:393
  - Остаток: Тесты не измеряют все журналы входа и не проверяют эхо по всем остальным ветвям, включая блокировку с верным паролем.
  - Тесты: [test_a_wrong_password_redraws_the_login_screen_on_both_transports](../../../tests/test_pages/test_auth_transport.py#L164), [test_the_screen_builders_refuse_a_password_in_the_context](../../../tests/test_pages/test_auth_transport.py#L393)
  - [Контекст исходного плана](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-01-PLAN.md#L276-L356)

- `.planning/phases/14-avtorizatsiya-na-htmx/14-02-PLAN.md#0` — `partially-enforced` — `1710ea6ad7e8` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L868) · [План](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-02-PLAN.md#L49)
  - Поведение: Подписанный токен шага регистрации остаётся в скрытых полях и вне URL, истории и заголовков.
  - Проверяется: Ответ первичной выдачи htmx не содержит навигационных заголовков. Повтор кода на обоих транспортах отдаёт две формы с одним непустым скрытым токеном.
  - Правило: test_the_registration_email_step_answers_the_code_screen_on_both_transports; test_resending_the_code_redraws_both_forms_with_one_token
  - Место: tests/test_pages/test_auth_transport.py:497; tests/test_pages/test_auth_transport.py:570
  - Остаток: Проверка повтора не сравнивает заголовки и все URL-атрибуты. История браузера не наблюдается.
  - Тесты: [test_the_registration_email_step_answers_the_code_screen_on_both_transports](../../../tests/test_pages/test_auth_transport.py#L497), [test_resending_the_code_redraws_both_forms_with_one_token](../../../tests/test_pages/test_auth_transport.py#L570)
  - [Контекст исходного плана](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-02-PLAN.md#L195-L250)

- `.planning/phases/14-avtorizatsiya-na-htmx/14-03-PLAN.md#0` — `partially-enforced` — `96deff254507` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L871) · [План](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-03-PLAN.md#L46)
  - Поведение: Шаг завершения регистрации не возвращает пароль и не допускает его в контекст шаблона.
  - Проверяется: Короткий пароль не появляется в ответах 422 на двух транспортах. Общий сборщик экранов отклоняет точный ключ password и не включает его значение в ошибку.
  - Правило: test_a_short_password_keeps_the_name_and_answers_422_without_the_password; test_the_screen_builders_refuse_a_password_in_the_context
  - Место: tests/test_pages/test_auth_transport.py:939; tests/test_pages/test_auth_transport.py:393
  - Остаток: Правило сборщика не утверждает отсутствие секрета под другим ключом. Другие ветви завершения не проверяют отсутствие пароля в возвращённом тексте явно.
  - Тесты: [test_a_short_password_keeps_the_name_and_answers_422_without_the_password](../../../tests/test_pages/test_auth_transport.py#L939), [test_the_screen_builders_refuse_a_password_in_the_context](../../../tests/test_pages/test_auth_transport.py#L393)
  - [Контекст исходного плана](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-03-PLAN.md#L163-L196)

- `.planning/phases/14-avtorizatsiya-na-htmx/14-04-PLAN.md#1` — `partially-enforced` — `90e5c5db8d92` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L875) · [План](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-04-PLAN.md#L48)
  - Поведение: Токен восстановления остаётся в скрытых полях, вне адресов, истории и заголовков перехода.
  - Проверяется: Первый htmx-ответ имеет формы с локальными POST, скрытое поле и ни одного заголовка перехода. Повтор кода отдаёт две формы с одним непустым токеном на обоих транспортах.
  - Правило: test_the_recovery_email_step_answers_the_code_screen_on_both_transports; test_resending_the_recovery_code_redraws_both_forms_with_one_token
  - Место: tests/test_pages/test_auth_transport.py:1200; tests/test_pages/test_auth_transport.py:1290
  - Остаток: Ответ повтора не проверяется на навигационные заголовки и все URL-атрибуты. История браузера не наблюдается.
  - Тесты: [test_the_recovery_email_step_answers_the_code_screen_on_both_transports](../../../tests/test_pages/test_auth_transport.py#L1200), [test_resending_the_recovery_code_redraws_both_forms_with_one_token](../../../tests/test_pages/test_auth_transport.py#L1290)
  - [Контекст исходного плана](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-04-PLAN.md#L148-L204)

- `.planning/phases/14-avtorizatsiya-na-htmx/14-05-PLAN.md#0` — `partially-enforced` — `7392051140f7` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L877) · [План](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-05-PLAN.md#L47)
  - Поведение: Новый пароль не появляется в ответе ни при одном результате финального POST восстановления.
  - Проверяется: Пароль явно исключён из тела при коротком пароле, просроченной ссылке и исчезнувшей записи на обоих транспортах. Успешный htmx отдаёт пустое тело и фиксированный адрес в HX-Redirect.
  - Правило: test_a_short_new_password_answers_422_without_echo_on_both_transports; test_stale_recovery_links_return_to_the_start_with_200; test_a_vanished_user_returns_to_the_start_of_recovery_with_200; test_a_new_password_leaves_for_the_login_by_a_full_load_with_the_notice
  - Место: tests/test_pages/test_auth_transport.py:1539; tests/test_pages/test_auth_transport.py:1708; tests/test_pages/test_auth_transport.py:1739; tests/test_pages/test_auth_transport.py:1769
  - Остаток: Успешная обычная отправка проверяет статус, адрес и отсутствие cookie, а не тело. В обычной ветви отказа имперсонации и дополнительных ветвях отказа проверки токена нет полного утверждения об отсутствии эха.
  - Тесты: [test_a_short_new_password_answers_422_without_echo_on_both_transports](../../../tests/test_pages/test_auth_transport.py#L1539), [test_stale_recovery_links_return_to_the_start_with_200](../../../tests/test_pages/test_auth_transport.py#L1708), [test_a_vanished_user_returns_to_the_start_of_recovery_with_200](../../../tests/test_pages/test_auth_transport.py#L1739), [test_a_new_password_leaves_for_the_login_by_a_full_load_with_the_notice](../../../tests/test_pages/test_auth_transport.py#L1769)
  - [Контекст исходного плана](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-05-PLAN.md#L150-L187)

- `.planning/phases/21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-01-PLAN.md#0` — `partially-enforced` — `5dec9b25e1d0` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1255) · [План](../21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-01-PLAN.md#L66)
  - Поведение: В читаемый JWT восстановления не попадает хеш пароля или его фрагмент, отпечаток вычисляется только через HMAC с секретом.
  - Проверяется: Сервисный тест выпускает JWT, декодирует без ключа, требует 32 hex-знака и исключает все восьмисимвольные отрезки одного хеша из значений claims. Соседний тест меняет соль и секрет независимо и требует смены отпечатка.
  - Правило: test_the_fingerprint_hides_the_password_hash; test_the_fingerprint_moves_with_a_new_salt_and_with_the_secret
  - Место: tests/test_services/test_auth_service.py:107; tests/test_services/test_auth_service.py:130
  - Остаток: Длины короче восьми символов, точная HMAC-схема и содержимое JWT, реально возвращённого обработчиком подтверждения, отдельно не проверяются.
  - Тесты: [test_the_fingerprint_hides_the_password_hash](../../../tests/test_services/test_auth_service.py#L107), [test_the_fingerprint_moves_with_a_new_salt_and_with_the_secret](../../../tests/test_services/test_auth_service.py#L130)
  - [Контекст исходного плана](../21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-01-PLAN.md#L401-L442)

## Идентичность и граница запросов входа

- Серьёзность: Критическая
- Последствия: Ошибочное снятие имперсонации, восстановление из чужого контекста либо неверный переход при выдаче сессии обходят ограничения на действия от имени пользователя.
- Обоснование: Равный приоритет с утечкой секрета, поскольку оба вида сбоев меняют контроль над аккаунтом. Основные последствия определяют 14-04, 14-06 и 21-03.

- `.planning/phases/14-avtorizatsiya-na-htmx/14-03-PLAN.md#1` — `partially-enforced` — `b16ffe1b42b2` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L872) · [План](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-03-PLAN.md#L49)
  - Поведение: Пользователь и пробная подписка создаются до выдачи сессии, а тексты двух обработчиков сохраняются.
  - Проверяется: На успешном POST проверены cookie обоих транспортов и подписка к моменту следующего GET. Тесты ошибок проверяют текст о неверном коде и коротком пароле.
  - Правило: test_completing_registration_leaves_by_a_full_load_with_the_cookie_and_the_trial; test_a_wrong_code_keeps_the_typed_code_and_answers_422_on_both_transports; test_a_short_password_keeps_the_name_and_answers_422_without_the_password
  - Место: tests/test_pages/test_auth_transport.py:1022; tests/test_pages/test_auth_transport.py:744; tests/test_pages/test_auth_transport.py:939
  - Остаток: Проверки не устанавливают порядок создания внутри запроса и отсутствие выдачи cookie при сбое создания пробного срока. Полное сравнение всех прежних текстов отсутствует.
  - Тесты: [test_completing_registration_leaves_by_a_full_load_with_the_cookie_and_the_trial](../../../tests/test_pages/test_auth_transport.py#L1022), [test_a_wrong_code_keeps_the_typed_code_and_answers_422_on_both_transports](../../../tests/test_pages/test_auth_transport.py#L744), [test_a_short_password_keeps_the_name_and_answers_422_without_the_password](../../../tests/test_pages/test_auth_transport.py#L939)
  - [Контекст исходного плана](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-03-PLAN.md#L163-L180)

- `.planning/phases/14-avtorizatsiya-na-htmx/14-04-PLAN.md#0` — `partially-enforced` — `c3f3bda57ad2` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L874) · [План](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-04-PLAN.md#L45)
  - Поведение: При действующей имперсонации все четыре шага восстановления отказывают до создания кода, отправки письма и смены пароля.
  - Проверяется: Две пары тестов с годными данными покрывают четыре маршрута на обоих транспортах. Проверены статус, назначение HX-Location, пустое тело htmx, число строк кода и сохранённый хеш.
  - Правило: test_the_first_recovery_steps_are_refused_under_another_identity_on_both_transports; test_the_last_recovery_steps_are_refused_under_another_identity_on_both_transports
  - Место: tests/test_pages/test_auth_transport.py:1390; tests/test_pages/test_auth_transport.py:1874
  - Остаток: Отсутствие отправки письма не утверждается отдельным перехватом вызова почтового сервиса. В ранних шагах измерено только число строк кода.
  - Тесты: [test_the_first_recovery_steps_are_refused_under_another_identity_on_both_transports](../../../tests/test_pages/test_auth_transport.py#L1390), [test_the_last_recovery_steps_are_refused_under_another_identity_on_both_transports](../../../tests/test_pages/test_auth_transport.py#L1874)
  - [Контекст исходного плана](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-04-PLAN.md#L123-L222)

- `.planning/phases/14-avtorizatsiya-na-htmx/14-06-PLAN.md#0` — `partially-enforced` — `3b18336e833f` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L880) · [План](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-06-PLAN.md#L45)
  - Поведение: Возврат не выдаёт токен при отсутствии действующего лица, для заблокированного лица или при исчезнувшей учётной записи.
  - Проверяется: Для сессии без действующего лица проверены оба транспорта без новой cookie. Для заблокированного лица оба транспорта снимают cookie и не открывают админку. Исчезнувшая запись проверена через htmx со снятием cookie.
  - Правило: test_the_return_without_an_actor_goes_to_the_dashboard_on_both_transports; test_a_closed_actor_is_logged_out_by_the_return_on_both_transports
  - Место: tests/test_pages/test_impersonation.py:1830; tests/test_pages/test_impersonation.py:1876
  - Остаток: Ветка исчезнувшей записи на обычном POST не измерена. Проверка снятия сравнивает набор атрибутов и признаки истечения, а не траекторию реального браузера.
  - Тесты: [test_the_return_without_an_actor_goes_to_the_dashboard_on_both_transports](../../../tests/test_pages/test_impersonation.py#L1830), [test_a_closed_actor_is_logged_out_by_the_return_on_both_transports](../../../tests/test_pages/test_impersonation.py#L1876)
  - [Контекст исходного плана](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-06-PLAN.md#L140-L171)

- `.planning/phases/14-avtorizatsiya-na-htmx/14-06-PLAN.md#1` — `partially-enforced` — `2e38a90c7b26` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L881) · [План](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-06-PLAN.md#L48)
  - Поведение: Отказ по источнику при возврате остаётся голым 403 и не уводит в слой переходов или уведомлений.
  - Проверяется: После входа в имперсонацию тест подаёт чужой источник на обоих транспортах, утверждает 403, пустое тело, отсутствие новой сессионной cookie и любых HX-заголовков. Реестр собственных выходов дополнительно учитывает конкретный отказ.
  - Правило: test_a_cross_origin_return_is_refused_with_a_bare_403_on_both_transports
  - Место: tests/test_pages/test_impersonation.py:2010
  - Остаток: В тесте нет отдельного отрицательного утверждения обычного Location или произвольного Set-Cookie. Доказательство формы охватывает голый статус, тело и каналы htmx.
  - Тесты: [test_a_cross_origin_return_is_refused_with_a_bare_403_on_both_transports](../../../tests/test_pages/test_impersonation.py#L2010)
  - [Контекст исходного плана](../../milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-06-PLAN.md#L140-L171)

- `.planning/phases/21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-03-PLAN.md#2` — `partially-enforced` — `0fb26e71a0d1` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1265) · [План](../21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-03-PLAN.md#L58)
  - Поведение: Запрос без двух заголовков проходит вход и регистрацию, сохраняя ответы, порядок проверок, хеширование и атрибуты cookie.
  - Проверяется: Матрицы подтверждают вход и все шаги регистрации без заголовков, выпуск cookie, а вход с неверным паролем даёт 422. Транспортные правила проверяют отдельные тексты отказа. Правила cookie сверяют HttpOnly, SameSite, режим Secure и равенство наборов при входе и регистрации. Проверка сервиса различает верный и неверный пароль после хеширования.
  - Правило: test_the_own_page_and_a_headerless_client_still_log_in; test_the_own_page_and_a_headerless_client_still_pass_every_registration_step; test_a_wrong_password_redraws_the_login_screen_on_both_transports; test_a_wrong_code_keeps_the_typed_code_and_answers_422_on_both_transports; test_secure_flag_present_when_setting_enabled; test_httponly_and_samesite_do_not_depend_on_setting; test_both_set_points_emit_the_same_attribute_set; test_hash_and_verify_password
  - Место: tests/test_pages/test_origin_guard_auth_behaviour.py:155; tests/test_pages/test_origin_guard_auth_behaviour.py:366; tests/test_pages/test_auth_transport.py:164; tests/test_pages/test_auth_transport.py:744; tests/test_pages/test_cookie_flags.py:106; tests/test_pages/test_cookie_flags.py:145; tests/test_pages/test_cookie_flags.py:164; tests/test_services/test_auth_service.py:20
  - Остаток: Полный набор сообщений и вся очерёдность прежних проверок не закреплены. Правило хеширования проверяет свойства сервиса, без утверждения алгоритма и неизменности его вызовов в цепочке входа и регистрации.
  - Тесты: [test_the_own_page_and_a_headerless_client_still_log_in](../../../tests/test_pages/test_origin_guard_auth_behaviour.py#L155), [test_the_own_page_and_a_headerless_client_still_pass_every_registration_step](../../../tests/test_pages/test_origin_guard_auth_behaviour.py#L366), [test_a_wrong_password_redraws_the_login_screen_on_both_transports](../../../tests/test_pages/test_auth_transport.py#L164), [test_a_wrong_code_keeps_the_typed_code_and_answers_422_on_both_transports](../../../tests/test_pages/test_auth_transport.py#L744), [test_secure_flag_present_when_setting_enabled](../../../tests/test_pages/test_cookie_flags.py#L106), [test_httponly_and_samesite_do_not_depend_on_setting](../../../tests/test_pages/test_cookie_flags.py#L145), [test_both_set_points_emit_the_same_attribute_set](../../../tests/test_pages/test_cookie_flags.py#L164), [test_hash_and_verify_password](../../../tests/test_services/test_auth_service.py#L20)
  - [Контекст исходного плана](../21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-03-PLAN.md#L234-L347)

## Следы чувствительных страниц после выхода

- Серьёзность: Высокая
- Последствия: Пользователь общего браузера может увидеть сохранённую страницу предыдущего сеанса. После выхода скрытие актуальной страницы не стирает ранее сохранённый снимок.
- Обоснование: Данные выходят за границу сеанса без повторного входа. Ущерб обычно ограничен профилем браузера, поэтому эта группа следует за риском захвата аккаунта.

- `.planning/phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-01-PLAN.md#0` — `partially-enforced` — `49e7a84b226b` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L236) · [План](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-01-PLAN.md#L65)
  - Поведение: При выходе в профиле браузера со старыми снимками ключ htmx-history-cache в localStorage должен исчезнуть.
  - Проверяется: GET /login должен содержать ключ ровно один раз. Гейт не нажимает выход и не исполняет удаление. Проверка размера кеша относится к конфигурации нового рантайма.
  - Правило: test_auth_shell_purges_the_legacy_history_cache_once
  - Место: tests/test_pages/test_shell.py:1618
  - Остаток: Профиль с уже накопленными страницами, переход выхода и фактическое состояние localStorage после него не проверяются.
  - Тесты: [test_auth_shell_purges_the_legacy_history_cache_once](../../../tests/test_pages/test_shell.py#L1618)
  - [Контекст исходного плана](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-01-PLAN.md#L450-L489)

- `.planning/phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-04-PLAN.md#0` — `partially-enforced` — `1cdc3238448e` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L245) · [План](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-04-PLAN.md#L73)
  - Поведение: Очистка достаётся пользователю, открывшему любой шелл со старым localStorage, и убирает уже накопленные чувствительные снимки.
  - Проверяется: Оба HTTP-ответа содержат имя ключа однократно, а после вырезания комментариев единственным его владельцем является общий include. Докстринги ограничивают результат доставкой.
  - Правило: test_auth_shell_purges_the_legacy_history_cache_once; test_main_shell_purges_the_legacy_history_cache_once; test_legacy_history_cache_purge_has_single_source
  - Место: tests/test_pages/test_shell.py:1618; tests/test_pages/test_shell.py:1644; tests/test_pages/test_shell.py:1680
  - Остаток: На вызове JS не проверены очистка localStorage на обоих путях, профиль с прежними данными и отсутствие остатков после выхода.
  - Тесты: [test_auth_shell_purges_the_legacy_history_cache_once](../../../tests/test_pages/test_shell.py#L1618), [test_main_shell_purges_the_legacy_history_cache_once](../../../tests/test_pages/test_shell.py#L1644), [test_legacy_history_cache_purge_has_single_source](../../../tests/test_pages/test_shell.py#L1680)
  - [Контекст исходного плана](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-04-PLAN.md#L305-L339)

- `.planning/phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-04-PLAN.md#2` — `partially-enforced` — `037e789097dc` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L247) · [План](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-04-PLAN.md#L77)
  - Поведение: Миграционная строка очищает localStorage от остатка htmx 1.9.10, сохраняя различие с sessionStorage htmx 2.x.
  - Проверяется: Каждый рендер требует одно имя ключа, но одинаковое имя используется в обоих хранилищах. Гейт источника также ищет имя ключа и пропустил бы замену объекта хранилища.
  - Правило: test_auth_shell_purges_the_legacy_history_cache_once; test_main_shell_purges_the_legacy_history_cache_once
  - Место: tests/test_pages/test_shell.py:1618; tests/test_pages/test_shell.py:1644
  - Остаток: Верный объект localStorage и успешное удаление ключа с предварительно сохранёнными данными машинно не утверждаются.
  - Тесты: [test_auth_shell_purges_the_legacy_history_cache_once](../../../tests/test_pages/test_shell.py#L1618), [test_main_shell_purges_the_legacy_history_cache_once](../../../tests/test_pages/test_shell.py#L1644)
  - [Контекст исходного плана](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-04-PLAN.md#L348-L396)

## Сессии и источники номера при дозаполнении

- Серьёзность: Высокая
- Последствия: Использование сохранённых сессий или файлов вместо разрешённого источника расширяет доступ к секретам и способно записать в аккаунт устаревший или чужой номер.
- Обоснование: Следом за браузерными снимками идут долговременные копии сессий. В 20-02…04 прямо оговорены прямой опрос, допустимые источники и режим Telegram без обратной записи.

- `.planning/phases/17-pokaz-nomera-na-vseh-ekranah/17-03-PLAN.md#0` — `partially-enforced` — `fbcdc471ec7c` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1175) · [План](../../milestones/v2.2-phases/17-pokaz-nomera-na-vseh-ekranah/17-03-PLAN.md#L49)
  - Поведение: Заголовки и title экрана групп получают номер из phone без раскрытия данных сессии из credentials.
  - Проверяется: На странице групп Telegram проверено отсутствие значения credentials во всём ответе. Отдельные сквозные правила проверяют точный номер из колонки в обоих заголовках и title. Локальный запрос карты явно исключает credentials и session_data.
  - Правило: test_header_never_renders_the_account_credentials; test_the_groups_header_shows_the_number_at_both_addresses; test_the_page_title_carries_the_plain_label; test_the_statement_reads_only_four_columns
  - Место: tests/test_pages/test_account_groups.py:1857; tests/test_pages/test_account_label_groups.py:50; tests/test_pages/test_account_label_groups.py:69; tests/test_application/test_account_label_rows.py:95
  - Остаток: Прямой отрицательный тест с заметным значением credentials использует Telegram. Отдельного сквозного примера с WhatsApp-идентификатором сессии в этой ветви экрана групп не найдено.
  - Тесты: [test_header_never_renders_the_account_credentials](../../../tests/test_pages/test_account_groups.py#L1857), [test_the_groups_header_shows_the_number_at_both_addresses](../../../tests/test_pages/test_account_label_groups.py#L50), [test_the_page_title_carries_the_plain_label](../../../tests/test_pages/test_account_label_groups.py#L69), [test_the_statement_reads_only_four_columns](../../../tests/test_application/test_account_label_rows.py#L95)
  - [Контекст исходного плана](../../milestones/v2.2-phases/17-pokaz-nomera-na-vseh-ekranah/17-03-PLAN.md#L184-L210)

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-02-PLAN.md#0` — `partially-enforced` — `884a0592cc57` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1233) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-02-PLAN.md#L47)
  - Поведение: Номер WA/MAX опрашивается напрямую без адаптеров и связанных с ними путей подъёма.
  - Проверяется: Две проверки на источниках WA/MAX наблюдают запросы к работающим контейнерам и ноль вызовов start_container и ensure_* при просмотре и записи без флага. Тест сборки убеждается, что для этих типов созданы WorkerStatusSource.
  - Правило: test_never_wakes_through_adapters; test_build_sources_wires_the_real_sources
  - Место: tests/test_scripts/test_backfill_account_phones.py:925; tests/test_scripts/test_backfill_account_phones.py:2343
  - Остаток: Непосредственные обращения к фабрике, конструкторам либо методу get_own_phone с уже заданным адресом не перехватываются всеми проверками. Гарантия проверена на путях без подъёма, а не всех путях вызываемых помощников.
  - Тесты: [test_never_wakes_through_adapters](../../../tests/test_scripts/test_backfill_account_phones.py#L925), [test_build_sources_wires_the_real_sources](../../../tests/test_scripts/test_backfill_account_phones.py#L2343)
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-02-PLAN.md#L228-L237)

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-02-PLAN.md#2` — `partially-enforced` — `e10ec0e30afe` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1235) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-02-PLAN.md#L51)
  - Поведение: Источники WA/MAX не подставляют данные из phone.txt, смонтированной сессии или credentials.
  - Проверяется: На обоих типах старый /status без поля, null, пустой или непригодный номер дают пустую колонку, а положительное значение из /status записывается. Двойники закрепляют один HTTP-запрос, самостоятельного контроля файловых обращений нет.
  - Правило: test_classify_status_table
  - Место: tests/test_scripts/test_backfill_account_phones.py:745
  - Остаток: Нет набора с валидным альтернативным номером в credentials, phone.txt или томе и перехвата доступа к файлу или монтирования. Гарантия отсутствия офлайн-чтения не доказана.
  - Тесты: [test_classify_status_table](../../../tests/test_scripts/test_backfill_account_phones.py#L745)
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-02-PLAN.md#L228-L237)

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-03-PLAN.md#3` — `unresolved` — `334990be8123` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1240) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-03-PLAN.md#L53)
  - Поведение: На ветке подъёма нет офлайн-запаса номера через файлы или тома сессий.
  - Причина: правила нет
  - Поиск: По прямой ссылке просмотрены _wake_doubles, wake_conditions_matrix, wake_max_polls и test_classify_status_table. Поиск rg -n 'creds\.json|phone\.txt|mount|open\(|Path\(|wake_.*(file|volume)' tests/test_scripts/test_backfill_account_phones.py tests/test_worker/test_max_worker.py tests/test_worker/test_wa_worker_own_phone.py.
  - Результат поиска: Существующие правила ветки подъёма проверяют HTTP, очерёдность и остановку на двойниках. Таблица отсутствия номера срабатывает на уже работающем воркере. Найденные Path относятся к подготовке тестов и файлам других функций. Правила, обнаруживающего офлайн-чтение при подъёме без сообщённого номера, нет.
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-03-PLAN.md#L233-L242)

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-04-PLAN.md#0` — `partially-enforced` — `b21a7aa6a551` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1241) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-04-PLAN.md#L48)
  - Поведение: Подключать Telegram последовательно, без интерактивного входа, обновлений и записи обратно сессии или нового ключа.
  - Проверяется: Трасер явно утверждает receive_updates=False, точную последовательность вызовов и отсутствие start. Три аккаунта держат максимум одного подключённого клиента. Снимок просмотра включает credentials и не меняется.
  - Правило: test_tracer_telegram_number_reaches_the_writer_without_updates; test_telegram_sequential_one_client_at_a_time; test_telegram_dry_run_polls_but_writes_nothing
  - Место: tests/test_scripts/test_backfill_account_phones.py:1595; tests/test_scripts/test_backfill_account_phones.py:1829; tests/test_scripts/test_backfill_account_phones.py:1845
  - Остаток: Снимок в просмотре не доказывает неизменность credentials и session_data после штатного прогона записи TG. Вызовы другой формы интерактивного входа за пределами двойника не измерены.
  - Тесты: [test_tracer_telegram_number_reaches_the_writer_without_updates](../../../tests/test_scripts/test_backfill_account_phones.py#L1595), [test_telegram_sequential_one_client_at_a_time](../../../tests/test_scripts/test_backfill_account_phones.py#L1829), [test_telegram_dry_run_polls_but_writes_nothing](../../../tests/test_scripts/test_backfill_account_phones.py#L1845)
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-04-PLAN.md#L229-L236)

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-04-PLAN.md#3` — `partially-enforced` — `0cb884167fb9` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1244) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-04-PLAN.md#L54)
  - Поведение: Не строить TG-клиента на пустой строке и не выдавать строку сессии, User и текст исключения.
  - Проверяется: Пустая, пробельная и негодная строка не доходит ни до проверки busy, ни до фабрики. С валидной сессией и OSError выход не содержит строки сессии, контрольного текста ошибки и цифр, но содержит класс.
  - Правило: test_telegram_bad_session_string_never_connects; test_telegram_output_carries_no_session_or_exception_text
  - Место: tests/test_scripts/test_backfill_account_phones.py:1708; tests/test_scripts/test_backfill_account_phones.py:1758
  - Остаток: При исключении connect не появляется User, поэтому этот тест не ловит печать User на успешном чтении. Остальные причины отказа проверяют исход, а не отсутствие любого текста исключения.
  - Тесты: [test_telegram_bad_session_string_never_connects](../../../tests/test_scripts/test_backfill_account_phones.py#L1708), [test_telegram_output_carries_no_session_or_exception_text](../../../tests/test_scripts/test_backfill_account_phones.py#L1758)
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-04-PLAN.md#L229-L236)

## Создание платежа, отмена и повторная попытка

- Серьёзность: Высокая
- Последствия: Пользователь может заплатить без зачисления или получить историю с неверно связанными попытками. Дополнительный сетевой вызов после таймаута повышает риск задержки и расхождения с провайдером.
- Обоснование: Ранний приоритет среди денежных сценариев из-за уже возможного внешнего списания. Случаи с одинаковым денежным итогом и разными границами проверки собраны вместе. В 22-02 таймаут рассматривается при недоставленной ссылке оплаты.

- `.planning/phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-03-PLAN.md#0` — `partially-enforced` — `edb95ea7e3ab` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L271) · [План](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-03-PLAN.md#L60)
  - Поведение: После перевода старого намерения в expired миграцией действующая ссылка может привести к зачислению.
  - Проверяется: На временной базе старые строки становятся expired и не удаляются. Отдельный тест вручную создаёт expired с известным id, передаёт событие succeeded в handle_webhook и требует выдачи подписки.
  - Правило: test_backfill_keeps_the_newest_open_intent; test_backfill_expires_rather_than_deletes; test_a_claim_is_won_on_an_expired_intent
  - Место: tests/test_migrations/test_0021_payments_open_intent_index.py:296; tests/test_migrations/test_0021_payments_open_intent_index.py:345; tests/test_services/test_payment_intent_cap.py:746
  - Остаток: Нет связанного прогона «реальная миграция сеяной старой строки → подтверждение её id → подписка», а миграционные проверки выполняются на SQLite.
  - Тесты: [test_backfill_keeps_the_newest_open_intent](../../../tests/test_migrations/test_0021_payments_open_intent_index.py#L296), [test_backfill_expires_rather_than_deletes](../../../tests/test_migrations/test_0021_payments_open_intent_index.py#L345), [test_a_claim_is_won_on_an_expired_intent](../../../tests/test_services/test_payment_intent_cap.py#L746)
  - [Контекст исходного плана](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-03-PLAN.md#L237-L329)

- `.planning/phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-03-PLAN.md#1` — `partially-enforced` — `00437a6c9433` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L272) · [План](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-03-PLAN.md#L65)
  - Поведение: При зачистке выживает самое новое намерение, при равном created_at — большее id. Проигравшие сохраняются, а правило прямо объяснено в миграции.
  - Проверяется: Засев нескольких pending на SQLite проверяет id выжившего и expired у остальных. Отдельный засев равных времён проверяет наибольший id, а подсчёт строк запрещает их удаление.
  - Правило: test_backfill_keeps_the_newest_open_intent; test_backfill_breaks_an_exact_tie_by_highest_id; test_backfill_expires_rather_than_deletes
  - Место: tests/test_migrations/test_0021_payments_open_intent_index.py:296; tests/test_migrations/test_0021_payments_open_intent_index.py:320; tests/test_migrations/test_0021_payments_open_intent_index.py:345
  - Остаток: Нет теста на обязательное объяснение правила в докстринге и сквозной проверки оплаченного срока после миграции в PostgreSQL.
  - Тесты: [test_backfill_keeps_the_newest_open_intent](../../../tests/test_migrations/test_0021_payments_open_intent_index.py#L296), [test_backfill_breaks_an_exact_tie_by_highest_id](../../../tests/test_migrations/test_0021_payments_open_intent_index.py#L320), [test_backfill_expires_rather_than_deletes](../../../tests/test_migrations/test_0021_payments_open_intent_index.py#L345)
  - [Контекст исходного плана](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-03-PLAN.md#L237-L329)

- `.planning/phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-05-PLAN.md#0` — `partially-enforced` — `3db867c8cf04` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L275) · [План](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-05-PLAN.md#L70)
  - Поведение: Каждый живой платёж у провайдера имеет локальное намерение с известным id, принимаемое при подтверждении.
  - Проверяется: Успешный SDK оставляет единственную строку с id. Потолок отклоняет вторую строку до SDK. При отказе SDK остаётся expired без id, уборка сохраняет id старой записи, а событие для известного expired выдаёт подписку.
  - Правило: test_a_reserve_becomes_the_only_row_of_the_payment; test_a_second_open_intent_is_refused_by_the_schema; test_a_failed_sdk_call_expires_its_own_reserve; test_a_stale_intent_is_swept_at_the_start_of_a_payment; test_a_claim_is_won_on_an_expired_intent
  - Место: tests/test_services/test_payment_intent_cap.py:212; tests/test_services/test_payment_intent_cap.py:236; tests/test_services/test_payment_intent_cap.py:644; tests/test_services/test_payment_intent_cap.py:449; tests/test_services/test_payment_intent_cap.py:746
  - Остаток: Подставной SDK не создаёт платёж перед собственной ошибкой или таймаутом. Нет проверки удалённого успеха без полученного id, отказа локальной дозаписи после успеха и зачисления во всех таких состояниях.
  - Тесты: [test_a_reserve_becomes_the_only_row_of_the_payment](../../../tests/test_services/test_payment_intent_cap.py#L212), [test_a_second_open_intent_is_refused_by_the_schema](../../../tests/test_services/test_payment_intent_cap.py#L236), [test_a_failed_sdk_call_expires_its_own_reserve](../../../tests/test_services/test_payment_intent_cap.py#L644), [test_a_stale_intent_is_swept_at_the_start_of_a_payment](../../../tests/test_services/test_payment_intent_cap.py#L449), [test_a_claim_is_won_on_an_expired_intent](../../../tests/test_services/test_payment_intent_cap.py#L746)
  - [Контекст исходного плана](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-05-PLAN.md#L292-L572)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-15-PLAN.md#3` — `partially-enforced` — `ba53848673f9` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L810) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-15-PLAN.md#L58)
  - Поведение: Оформление сохраняет потолок незакрытых намерений и не объявляет очередь запросов формы.
  - Проверяется: Два последовательных обычных POST оставляют одну строку платежа и именованный отказ. Гейт разбирает формы маршрутов периметра и находит очередь статически. Случай htmx в модуле пар проверяет приземление на код ожидания.
  - Правило: test_a_second_subscription_intent_from_the_form_is_refused_with_words; test_no_perimeter_route_carries_a_queued_request_sync
  - Место: tests/test_pages/test_billing_payment_errors.py:966; tests/test_pages/test_money_perimeter_gate.py:779
  - Остаток: Маршрутная проверка числа строк последовательная. Модуль пар не доказывает сохранение потолка при двух одновременно начавшихся пользовательских POST.
  - Тесты: [test_a_second_subscription_intent_from_the_form_is_refused_with_words](../../../tests/test_pages/test_billing_payment_errors.py#L966), [test_no_perimeter_route_carries_a_queued_request_sync](../../../tests/test_pages/test_money_perimeter_gate.py#L779)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-15-PLAN.md#L219-L312)

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-02-PLAN.md#0` — `unresolved` — `0fec6ced1eff` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1274) · [План](../22-nadezhnost-oplaty-i-servera/22-02-PLAN.md#L60)
  - Поведение: Ключ идемпотентности не хранится в БД, не выводится из резерва и не используется для следующей попытки.
  - Причина: правила нет
  - Поиск: Прямые ссылки задач 1–3. `rg -n 'idempotency_key|Idempotence-Key|fresh.key|next_attempt|late_success' tests` с просмотром test_payment_create_timeout, test_billing_pay_timeout, test_yookassa_http_timeout, test_payment_intent_cap и test_payment_service.
  - Результат поиска: Ключ одной попытки сравнивается только между аргументом поддельного SDK и журналом. При повторе проверяются состояния строк и новый идентификатор от второго мока, без сравнения ключей. Проверки HTTP-повторов судят политику адаптера. Ни один просмотренный тест не утверждает несохранение, недетерминированность или свежесть ключа.
  - [Контекст исходного плана](../22-nadezhnost-oplaty-i-servera/22-02-PLAN.md#L288-L337)

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-02-PLAN.md#1` — `unresolved` — `de4e2c2ab288` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1275) · [План](../22-nadezhnost-oplaty-i-servera/22-02-PLAN.md#L62)
  - Поведение: После таймаута или отмены денежный путь не делает второй сетевой вызов к ЮKassa для GET платежа либо его отмены.
  - Причина: правила нет
  - Поиск: Прямые ссылки 22-02. `rg -n 'YooPayment\.(find_one|cancel)|Payment\.(find_one|cancel)|late_success|cancellation_during_timeout|cancelled_call|ApiClient' tests` с просмотром test_payment_create_timeout, test_billing_pay_timeout и test_yookassa_http_timeout.
  - Результат поиска: Контроли отмены и запоздалого успеха проверяют expired без идентификатора и отсутствие зачисления у вебхука неизвестного платежа. Подмена отслеживает create, а транспортные тесты измеряют таймаут и повторы адаптера. Нет утверждения нулевых GET и отмен либо запрета вызовов в соответствующих ветках.
  - [Контекст исходного плана](../22-nadezhnost-oplaty-i-servera/22-02-PLAN.md#L288-L337)

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-02-PLAN.md#3` — `partially-enforced` — `12b78638f785` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1277) · [План](../22-nadezhnost-oplaty-i-servera/22-02-PLAN.md#L66)
  - Поведение: Вызов ЮKassa использует выделенный пул. Классификация таймаута относится к сроку приложения, без вывода по типу исключения SDK или requests.
  - Проверяется: Мок create фиксирует имя потока с префиксом yookassa, исключая MainThread и asyncio_. Зависший вызов при заданном малом сроке даёт PaymentCreationTimeout и отдельную запись журнала. Задание, ещё стоящее в очереди полностью занятого пула, не вызывает SDK.
  - Правило: test_the_sdk_call_runs_in_the_dedicated_pool; test_the_timeout_has_its_own_journal_event; test_a_queued_call_is_dropped_by_the_timeout
  - Место: tests/test_services/test_payment_create_timeout.py:238; tests/test_services/test_payment_create_timeout.py:207; tests/test_services/test_payment_create_timeout.py:256
  - Остаток: Нет сопоставления транспортного исключения SDK или requests при ещё действующем сроке с таймаутом ожидания. Добавленная классификация по типу могла бы пережить эти сценарии.
  - Тесты: [test_the_sdk_call_runs_in_the_dedicated_pool](../../../tests/test_services/test_payment_create_timeout.py#L238), [test_the_timeout_has_its_own_journal_event](../../../tests/test_services/test_payment_create_timeout.py#L207), [test_a_queued_call_is_dropped_by_the_timeout](../../../tests/test_services/test_payment_create_timeout.py#L256)
  - [Контекст исходного плана](../22-nadezhnost-oplaty-i-servera/22-02-PLAN.md#L288-L386)

## Цена новой покупки и зачисление списанного платежа

- Серьёзность: Высокая
- Последствия: Ошибочная цена способна исказить оплаченный период, а перенос проверки цены на вебхук способен оставить уже списанную оплату без доступа к тарифу.
- Обоснование: Сопоставимо с ошибками корреляции платежа. Планы 22-01 и 08-05 отделяют покупку от уже принятого платежа и требуют понятного отказа без служебных данных.

- `.planning/phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-05-PLAN.md#1` — `partially-enforced` — `df4046727ba2` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L276) · [План](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-05-PLAN.md#L75)
  - Поведение: При отказе потолка пользователю показывают понятное сообщение без имени индекса, текста драйвера и счётчика.
  - Проверяется: Сервисное исключение имеет точный публичный текст без имени или цифр, IntegrityError остаётся причиной. Повторный POST ведёт на код payment_pending, целевой GET рисует ожидаемые слова.
  - Правило: test_the_refusal_says_nothing_of_the_database; test_a_second_subscription_intent_from_the_form_is_refused_with_words; test_the_pending_reason_prints_its_own_words
  - Место: tests/test_services/test_payment_intent_cap.py:262; tests/test_pages/test_billing_payment_errors.py:966; tests/test_pages/test_billing_payment_errors.py:425
  - Остаток: HTTP-проверки не исключают отдельно добавленную утечку в другом месте всего тела или заголовков и не покрывают текст каждого варианта неожиданной ошибки БД.
  - Тесты: [test_the_refusal_says_nothing_of_the_database](../../../tests/test_services/test_payment_intent_cap.py#L262), [test_a_second_subscription_intent_from_the_form_is_refused_with_words](../../../tests/test_pages/test_billing_payment_errors.py#L966), [test_the_pending_reason_prints_its_own_words](../../../tests/test_pages/test_billing_payment_errors.py#L425)
  - [Контекст исходного плана](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-05-PLAN.md#L340-L547)

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-01-PLAN.md#0` — `partially-enforced` — `f72e019631de` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1270) · [План](../22-nadezhnost-oplaty-i-servera/22-01-PLAN.md#L59)
  - Поведение: Неправдоподобная цена не мешает старту через Settings, create_app или обработчик запуска.
  - Проверяется: С 0.05, abc и -5 создаются Settings и ASGI-приложение, GET /health отвечает 200. AST ограничивает вызов именованной проверки цены функцией create_payment и исключает это имя из конфига, старта и страницы оплаты.
  - Правило: test_the_app_starts_with_an_implausible_price; test_the_plausibility_check_lives_only_in_create_payment
  - Место: tests/test_config.py:53; tests/test_services/test_price_floor_is_code_constant.py:107
  - Остаток: ASGITransport не запускает lifespan. Самостоятельная ценовая проверка, введённая в обработчике запуска без ссылки на текущую функцию, осталась бы вне этих утверждений.
  - Тесты: [test_the_app_starts_with_an_implausible_price](../../../tests/test_config.py#L53), [test_the_plausibility_check_lives_only_in_create_payment](../../../tests/test_services/test_price_floor_is_code_constant.py#L107)
  - [Контекст исходного плана](../22-nadezhnost-oplaty-i-servera/22-01-PLAN.md#L378-L426)

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-01-PLAN.md#1` — `partially-enforced` — `41e4d164fdb2` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1271) · [План](../22-nadezhnost-oplaty-i-servera/22-01-PLAN.md#L61)
  - Поведение: Уже списанный подписочный платёж зачисляет месяц независимо от цены. Вебхук и путь продления не применяют проверку новой покупки.
  - Проверяется: Подписочная строка на 0.05 и событие succeeded дают True и ровно одну подписку со сроком около add_one_month. AST требует достижимость _claim_payment и _apply_extension из handle_webhook и отсутствие названных имён проверки цены в достижимых функциях модуля.
  - Правило: test_the_webhook_never_asks_the_price_floor; test_a_webhook_for_an_implausible_amount_still_credits_the_month
  - Место: tests/test_services/test_price_floor_is_code_constant.py:95; tests/test_services/test_payment_service.py:602
  - Остаток: Поведенческий контроль использует одну неправдоподобную сумму. Проверка другого значения собственной функцией вне модуля или без названных имён не исключена.
  - Тесты: [test_the_webhook_never_asks_the_price_floor](../../../tests/test_services/test_price_floor_is_code_constant.py#L95), [test_a_webhook_for_an_implausible_amount_still_credits_the_month](../../../tests/test_services/test_payment_service.py#L602)
  - [Контекст исходного плана](../22-nadezhnost-oplaty-i-servera/22-01-PLAN.md#L378-L426)

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-01-PLAN.md#2` — `partially-enforced` — `0d74d52fe672` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1272) · [План](../22-nadezhnost-oplaty-i-servera/22-01-PLAN.md#L63)
  - Поведение: Порог цены задаётся одной константой кода, без второй цены, конфигурирования порога и расчёта по истории оплат.
  - Проверяется: Константа при импорте равна Decimal(100.00). Среди полей Settings отсекаются характерные имена порога, а поле с price ровно одно. Граничный тест покупки проверяет запуск SDK для 100 и реальной цены. Слова об отказе от истории в шапке теста не являются её функциональной проверкой.
  - Правило: test_the_floor_is_a_code_constant_of_one_hundred_roubles; test_the_floor_is_not_a_setting; test_the_config_still_declares_a_single_price_number; test_the_floor_and_a_real_price_still_take_money
  - Место: tests/test_services/test_price_floor_is_code_constant.py:64; tests/test_services/test_price_floor_is_code_constant.py:78; tests/test_services/test_price_floor_is_code_constant.py:88; tests/test_pages/test_billing_price_floor.py:171
  - Остаток: Не проверяется изменение выборки исторических оплат при фиксированной цене. Прямое чтение окружения мимо Settings и настройка со скрывающим другое значение именем также не исключены.
  - Тесты: [test_the_floor_is_a_code_constant_of_one_hundred_roubles](../../../tests/test_services/test_price_floor_is_code_constant.py#L64), [test_the_floor_is_not_a_setting](../../../tests/test_services/test_price_floor_is_code_constant.py#L78), [test_the_config_still_declares_a_single_price_number](../../../tests/test_services/test_price_floor_is_code_constant.py#L88), [test_the_floor_and_a_real_price_still_take_money](../../../tests/test_pages/test_billing_price_floor.py#L171)
  - [Контекст исходного плана](../22-nadezhnost-oplaty-i-servera/22-01-PLAN.md#L378-L426)

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-01-PLAN.md#3` — `partially-enforced` — `3e3cf85f4890` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1273) · [План](../22-nadezhnost-oplaty-i-servera/22-01-PLAN.md#L65)
  - Поведение: Плохая цена отдаёт только существующий PAYMENT_DISABLED, без цены, порога и подробностей исключения для пользователя.
  - Проверяется: Проверены точный адрес редиректа с payment_disabled, наличие канонических слов при следовании редиректу и неизменный текст исключения без цены и порога для трёх значений. Контроль множества кодов ограничивает распознанные вызовы обработчиков выставленным набором.
  - Правило: test_tracer_an_implausible_price_takes_no_money; test_the_refusal_is_its_own_type_and_names_the_admin; test_the_refusal_message_carries_neither_the_price_nor_the_floor; test_the_reason_codes_of_the_handlers_are_exactly_the_known_set
  - Место: tests/test_pages/test_billing_price_floor.py:85; tests/test_pages/test_billing_price_floor.py:218; tests/test_pages/test_billing_price_floor.py:231; tests/test_pages/test_billing_payment_errors.py:468
  - Остаток: Проверка итоговой страницы ищет канонический текст по включению. Дополнительный вывод цены, порога или текста исключения в другом месте страницы либо в HTMX-ответе этим набором не исключён.
  - Тесты: [test_tracer_an_implausible_price_takes_no_money](../../../tests/test_pages/test_billing_price_floor.py#L85), [test_the_refusal_is_its_own_type_and_names_the_admin](../../../tests/test_pages/test_billing_price_floor.py#L218), [test_the_refusal_message_carries_neither_the_price_nor_the_floor](../../../tests/test_pages/test_billing_price_floor.py#L231), [test_the_reason_codes_of_the_handlers_are_exactly_the_known_set](../../../tests/test_pages/test_billing_payment_errors.py#L468)
  - [Контекст исходного плана](../22-nadezhnost-oplaty-i-servera/22-01-PLAN.md#L283-L301)

## Изоляция чужих групп, расписаний и карты пользователей

- Серьёзность: Высокая
- Последствия: Наблюдаемые различия ответа выдают существование чужой группы или сеанса. Несвоевременная проверка запроса допускает касание чужих данных или состояния расписания.
- Обоснование: Приоритет после прямой потери контроля и денег сохраняет внимание к нарушениям границ между пользователями. На одном уровне находятся утечки факта существования и лишние чтения в пределах этих сценариев.

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-06-PLAN.md#1` — `partially-enforced` — `ff86a7333de9` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L320) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-06-PLAN.md#L38)
  - Поведение: Чужая и отсутствующая группа неразличимы по статусу, адресу и телу после удаления, включая активный поиск.
  - Проверяется: При активном поиске тест достигает непустого 200, сравнивает заголовок и нормализованное тело, а чужая строка переживает запрос. Та же сверка выполняется без поиска и оба транспорта проверены отдельно без фильтра.
  - Правило: test_the_delete_branch_does_not_reveal_a_foreign_group_under_search; test_the_delete_response_is_indistinguishable_for_a_foreign_and_a_missing_group; test_delete_out_of_column_is_indistinguishable_from_missing_and_foreign
  - Место: tests/test_pages/test_account_groups.py:3410; tests/test_pages/test_account_groups.py:3167; tests/test_pages/test_account_groups.py:7042
  - Остаток: Нет отдельного сравнения чужого и отсутствующего id с фильтром, который уже ничего не находит, на обеих ветках перехода.
  - Тесты: [test_the_delete_branch_does_not_reveal_a_foreign_group_under_search](../../../tests/test_pages/test_account_groups.py#L3410), [test_the_delete_response_is_indistinguishable_for_a_foreign_and_a_missing_group](../../../tests/test_pages/test_account_groups.py#L3167), [test_delete_out_of_column_is_indistinguishable_from_missing_and_foreign](../../../tests/test_pages/test_account_groups.py#L7042)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-06-PLAN.md#L156-L212)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-11-PLAN.md#2` — `partially-enforced` — `27b912138484` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L348) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-11-PLAN.md#L49)
  - Поведение: При прежнем контракте четвёртый OOB-узел зависит только от наличия вычисленного смещения. Структура ответа не выдаёт факт фактического удаления.
  - Проверяется: Преемник проверки сентинела подаёт пустое тело и прежнее поле и требует три OOB-узла без курсора. Для непустой выдачи правило повторов сравнивает фрагменты первого и повторных удалений. Правило чужой и отсутствующей группы сверяет 200, `HX-Location` и тело с нормализацией двух идентификаторов из пути. Тесты держат наблюдаемую неотличимость на выбранных фрагментных запросах.
  - Правило: test_the_delete_response_never_carries_a_scroll_cursor; test_repeated_delete_is_harmless_over_htmx; test_the_delete_response_is_indistinguishable_for_a_foreign_and_a_missing_group
  - Место: tests/test_pages/test_account_groups.py:2911; tests/test_pages/test_account_groups.py:1359; tests/test_pages/test_account_groups.py:3167
  - Остаток: Ветка отправки четвёртого узла при наличии смещения снята в 09-13. Положительная половина исторического условия и отсутствие самой ветки в шаблоне текущими правилами не проверяются.
  - Тесты: [test_the_delete_response_never_carries_a_scroll_cursor](../../../tests/test_pages/test_account_groups.py#L2911), [test_repeated_delete_is_harmless_over_htmx](../../../tests/test_pages/test_account_groups.py#L1359), [test_the_delete_response_is_indistinguishable_for_a_foreign_and_a_missing_group](../../../tests/test_pages/test_account_groups.py#L3167)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-11-PLAN.md#L478-L492)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-13-PLAN.md#4` — `partially-enforced` — `9c99337e837b` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L366) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-13-PLAN.md#L80)
  - Поведение: Наличие OOB-узла во фрагменте ответа не раскрывает, действительно ли удалена группа.
  - Проверяется: При достижении 200 и непустой выдаче тест повторного удаления проверяет равенство тел, статусов и `HX-Location` первого и повторных запросов. Тест чужой и отсутствующей группы сравнивает те же наблюдаемые величины после нормализации двух якорей из пути. Тест холостого удаления дополнительно фиксирует три OOB-узла; структурный счёт в шапке лишь сверяет документацию с тегами.
  - Правило: test_repeated_delete_is_harmless_over_htmx; test_the_delete_response_is_indistinguishable_for_a_foreign_and_a_missing_group; test_a_no_op_delete_does_not_double_a_row
  - Место: tests/test_pages/test_account_groups.py:1359; tests/test_pages/test_account_groups.py:3167; tests/test_pages/test_account_groups.py:2808
  - Остаток: Нет правила на отсутствие самого условия по результату удаления в шаблоне. Сравнения фрагментов охватывают названные посевы и не утверждают один набор узлов для всех режимов выдачи.
  - Тесты: [test_repeated_delete_is_harmless_over_htmx](../../../tests/test_pages/test_account_groups.py#L1359), [test_the_delete_response_is_indistinguishable_for_a_foreign_and_a_missing_group](../../../tests/test_pages/test_account_groups.py#L3167), [test_a_no_op_delete_does_not_double_a_row](../../../tests/test_pages/test_account_groups.py#L2808)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-13-PLAN.md#L616-L632)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-14-PLAN.md#0` — `partially-enforced` — `7f82b553295d` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L372) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-14-PLAN.md#L51)
  - Поведение: Фрагмент удаления привозит оба узла снятия, строки и панели, также на холостом пути. Снижение шума консоли не должно делать результат действия наблюдаемым по этим узлам.
  - Проверяется: Тест с чужой группой требует настоящий фрагмент 200 и равенство множества целей, отсутствующих в текущем документе, записям для удаления группы, то есть обоим узлам снятия. На успешном удалении правило о курсоре проверяет наличие обоих ID. Цепочка сравнений пар чужая/отсутствующая и первая/повторная отправка контролирует тела в этих условиях. Проверки видят серверный HTML, а не строки консоли htmx.
  - Правило: test_the_idle_delete_path_really_ships_the_recorded_nodes; test_the_delete_response_never_carries_a_scroll_cursor; test_repeated_delete_is_harmless_over_htmx; test_the_delete_response_is_indistinguishable_for_a_foreign_and_a_missing_group
  - Место: tests/test_pages/test_account_groups.py:5247; tests/test_pages/test_account_groups.py:2911; tests/test_pages/test_account_groups.py:1359; tests/test_pages/test_account_groups.py:3167
  - Остаток: Нет статической проверки безусловности двух узлов во всех ветвях шаблона. Набор условий для фрагмента ограничен проверенными посевами.
  - Тесты: [test_the_idle_delete_path_really_ships_the_recorded_nodes](../../../tests/test_pages/test_account_groups.py#L5247), [test_the_delete_response_never_carries_a_scroll_cursor](../../../tests/test_pages/test_account_groups.py#L2911), [test_repeated_delete_is_harmless_over_htmx](../../../tests/test_pages/test_account_groups.py#L1359), [test_the_delete_response_is_indistinguishable_for_a_foreign_and_a_missing_group](../../../tests/test_pages/test_account_groups.py#L3167)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-14-PLAN.md#L334-L384)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-15-PLAN.md#0` — `partially-enforced` — `0a71e8a51008` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L381) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-15-PLAN.md#L59)
  - Поведение: Повторный запрос изменения состояния безопасен, двойное нажатие сдерживает `this:drop`, а обе мутации ограничены группой в указанном аккаунте её владельца.
  - Проверяется: Два одинаковых POST тумблера оставляют то же состояние и количество записей. Удаление подтверждает равные фрагменты на повторе и отсутствие удалённой группы в базе. Отдельные тесты защищают группу другого владельца и группу соседнего аккаунта для обеих мутаций. Отрицательный контроль селектора требует исходную строку `disabled_elt='', sync='this:drop'` ровно один раз для подстановки, чем косвенно держит маркер в вызове.
  - Правило: test_the_toggle_is_idempotent_on_a_repeated_post; test_repeated_delete_is_harmless_over_htmx; test_toggle_does_not_trust_the_account_id_from_the_url; test_delete_does_not_trust_the_account_id_from_the_url; test_toggle_leaves_a_foreign_group_alone; test_delete_leaves_a_foreign_group_alone; test_control_negative_a_submit_target_behind_a_self_removing_wrapper_reddens_the_gate
  - Место: tests/test_pages/test_account_groups.py:5730; tests/test_pages/test_account_groups.py:1359; tests/test_pages/test_account_groups.py:391; tests/test_pages/test_account_groups.py:1294; tests/test_pages/test_account_groups.py:370; tests/test_pages/test_account_groups.py:1314; tests/test_templates/test_htmx_markup_gates.py:7514
  - Остаток: Нет автоматического наблюдения двух быстрых событий в браузере и числа отправленных запросов. Изоляция подтверждена поведением, формы SQL-предикатов в обоих обработчиках тесты побуквенно не сверяют.
  - Тесты: [test_the_toggle_is_idempotent_on_a_repeated_post](../../../tests/test_pages/test_account_groups.py#L5730), [test_repeated_delete_is_harmless_over_htmx](../../../tests/test_pages/test_account_groups.py#L1359), [test_toggle_does_not_trust_the_account_id_from_the_url](../../../tests/test_pages/test_account_groups.py#L391), [test_delete_does_not_trust_the_account_id_from_the_url](../../../tests/test_pages/test_account_groups.py#L1294), [test_toggle_leaves_a_foreign_group_alone](../../../tests/test_pages/test_account_groups.py#L370), [test_delete_leaves_a_foreign_group_alone](../../../tests/test_pages/test_account_groups.py#L1314), [test_control_negative_a_submit_target_behind_a_self_removing_wrapper_reddens_the_gate](../../../tests/test_templates/test_htmx_markup_gates.py#L7514)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-15-PLAN.md#L257-L306)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-18-PLAN.md#0` — `partially-enforced` — `34f7d2535677` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L413) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-18-PLAN.md#L62)
  - Поведение: Тумблер и удаление группы идемпотентны, тумблер сохраняет drop-синхронизацию, пустую цель и границы текущего аккаунта.
  - Проверяется: Повтор одного тела тумблера проверяет то же значение и число строк. Тройное удаление проверяет фрагментный исход и побайтовое равенство двух повторов. Чужой аккаунт в пути прикрыт отдельными тестами двух обработчиков. Гейт формы проверяет достижимость цели, поэтому пустое значение документировано, но тест не требует именно его во всех рендерах.
  - Правило: test_the_toggle_is_idempotent_on_a_repeated_post; test_repeated_delete_is_harmless_over_htmx; test_toggle_does_not_trust_the_account_id_from_the_url_over_htmx; test_delete_does_not_trust_the_account_id_from_the_url_over_htmx; test_no_caller_declares_a_blocking_target_its_form_cannot_have
  - Место: tests/test_pages/test_account_groups.py:5730; tests/test_pages/test_account_groups.py:1359; tests/test_pages/test_account_groups.py:667; tests/test_pages/test_account_groups.py:1604; tests/test_templates/test_htmx_markup_gates.py:5260
  - Остаток: Нет исполнения двойного клика с живым htmx, проверки точного значения sync и пустой цели во всех рендерах и структурного сравнения тройного WHERE обоих обработчиков.
  - Тесты: [test_the_toggle_is_idempotent_on_a_repeated_post](../../../tests/test_pages/test_account_groups.py#L5730), [test_repeated_delete_is_harmless_over_htmx](../../../tests/test_pages/test_account_groups.py#L1359), [test_toggle_does_not_trust_the_account_id_from_the_url_over_htmx](../../../tests/test_pages/test_account_groups.py#L667), [test_delete_does_not_trust_the_account_id_from_the_url_over_htmx](../../../tests/test_pages/test_account_groups.py#L1604), [test_no_caller_declares_a_blocking_target_its_form_cannot_have](../../../tests/test_templates/test_htmx_markup_gates.py#L5260)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-18-PLAN.md#L438-L483)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-18-PLAN.md#3` — `partially-enforced` — `796fc8a12564` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L416) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-18-PLAN.md#L71)
  - Поведение: Тумблер отдаёт одинаковые адрес и состав ответа для чужой и несуществующей группы, в том числе при фильтре.
  - Проверяется: С поиском «Альфа» базовый POST сравнивает статус и Location с найденной, чужой и отсутствующей группами. Проверка вне колонки сравнивает 302 и 204, адрес и форму результата на обоих транспортах без поля поиска и подтверждает неизменность чужой строки. Тест удаления не доказывает тумблер.
  - Правило: test_the_toggle_landing_address_carries_the_search_filter; test_toggle_out_of_column_is_indistinguishable_from_missing_and_foreign
  - Место: tests/test_pages/test_account_groups.py:6367; tests/test_pages/test_account_groups.py:6964
  - Остаток: Нет парного сравнения состава и адреса при одновременных HX-Request и непустом поиске. Базовая проверка с поиском сравнивает только коды и адреса.
  - Тесты: [test_the_toggle_landing_address_carries_the_search_filter](../../../tests/test_pages/test_account_groups.py#L6367), [test_toggle_out_of_column_is_indistinguishable_from_missing_and_foreign](../../../tests/test_pages/test_account_groups.py#L6964)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-18-PLAN.md#L420-L429)

- `.planning/phases/13-master-podklyucheniya-telegram-po-qr-na-fragmentah/13-04-PLAN.md#0` — `partially-enforced` — `2d14db9e61f2` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L860) · [План](../../milestones/v2.1-phases/13-master-podklyucheniya-telegram-po-qr-na-fragmentah/13-04-PLAN.md#L42)
  - Поведение: Чужая и неизвестная QR-сессия дают одинаковые статус, текст и разметку на опросе, обновлении и 2FA.
  - Проверяется: Три маршрутных теста сравнивают статус и побайтовое тело пар чужого и неизвестного идентификаторов. Подготовка сохраняет реальную свою сессию для проверки и подтверждает отсутствие мутации.
  - Правило: test_a_foreign_poll_is_answered_as_unknown_and_leaves_no_trace; test_a_foreign_refresh_is_answered_as_unknown_and_leaves_no_trace; test_a_foreign_password_is_answered_as_unknown_and_leaves_no_trace
  - Место: tests/test_routes/test_tg_user_auth.py:1316; tests/test_routes/test_tg_user_auth.py:1403; tests/test_routes/test_tg_user_auth.py:1440
  - Остаток: Пары сравниваются в режиме htmx. Для обычной отправки эквивалентность именно чужого и неизвестного входов не измерена.
  - Тесты: [test_a_foreign_poll_is_answered_as_unknown_and_leaves_no_trace](../../../tests/test_routes/test_tg_user_auth.py#L1316), [test_a_foreign_refresh_is_answered_as_unknown_and_leaves_no_trace](../../../tests/test_routes/test_tg_user_auth.py#L1403), [test_a_foreign_password_is_answered_as_unknown_and_leaves_no_trace](../../../tests/test_routes/test_tg_user_auth.py#L1440)
  - [Контекст исходного плана](../../milestones/v2.1-phases/13-master-podklyucheniya-telegram-po-qr-na-fragmentah/13-04-PLAN.md#L120-L290)

- `.planning/phases/17-pokaz-nomera-na-vseh-ekranah/17-07-PLAN.md#0` — `partially-enforced` — `792729d43bd8` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1183) · [План](../../milestones/v2.2-phases/17-pokaz-nomera-na-vseh-ekranah/17-07-PLAN.md#L54)
  - Поведение: Админская порция строит карту только по пользователю из адреса и не читает остальные аккаунты.
  - Проверяется: Интеграционный тест с разными номерами админа и просматриваемого требует его подпись и отсутствие админской подписи, идентификатора и номера. Прямая проверка загрузчика возвращает разные множества владельцев одним запросом.
  - Правило: test_the_admin_batch_reads_only_the_viewed_users_accounts; test_rows_never_carry_another_users_account; test_rows_cover_every_account_of_the_user_in_one_statement
  - Место: tests/test_pages/test_account_label_admin_history.py:158; tests/test_application/test_account_label_rows.py:82; tests/test_application/test_account_label_rows.py:65
  - Остаток: Тест маршрута смотрит HTML, не перехватывая запрос карты. Чтение чужих строк с последующей фильтрацией на этом маршруте тем же утверждением не исключено.
  - Тесты: [test_the_admin_batch_reads_only_the_viewed_users_accounts](../../../tests/test_pages/test_account_label_admin_history.py#L158), [test_rows_never_carry_another_users_account](../../../tests/test_application/test_account_label_rows.py#L82), [test_rows_cover_every_account_of_the_user_in_one_statement](../../../tests/test_application/test_account_label_rows.py#L65)
  - [Контекст исходного плана](../../milestones/v2.2-phases/17-pokaz-nomera-na-vseh-ekranah/17-07-PLAN.md#L216-L260)

- `.planning/phases/21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-01-PLAN.md#2` — `partially-enforced` — `a8096342c03d` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1257) · [План](../21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-01-PLAN.md#L70)
  - Поведение: Известный и неизвестный адрес неразличимы по тексту, коду ответа и числу запросов к БД на шагах восстановления.
  - Проверяется: На отправке и повторе сравниваются коды и нормализованный текст, в том числе при cooldown. На подтверждении сопоставлены 422 для холостой записи и для известного адреса с неверным кодом, включая счёт попыток холостой записи.
  - Правило: test_recovery_email_step_answers_known_and_unknown_addresses_alike; test_recovery_cooldown_answers_known_and_unknown_addresses_alike; test_recovery_verify_never_accepts_a_code_for_an_unknown_address; test_recovery_resend_answers_known_and_unknown_addresses_alike; test_recovery_resend_cooldown_answers_alike
  - Место: tests/test_pages/test_send_code_parity.py:146; tests/test_pages/test_send_code_parity.py:189; tests/test_pages/test_send_code_parity.py:362; tests/test_pages/test_send_code_parity.py:403; tests/test_pages/test_send_code_parity.py:433
  - Остаток: Утверждения читают записи и счёт попыток, без сравнения количества выполненных запросов БД. Проверки завершения сброса не сопоставляют известный и неизвестный адрес на одинаковом входе.
  - Тесты: [test_recovery_email_step_answers_known_and_unknown_addresses_alike](../../../tests/test_pages/test_send_code_parity.py#L146), [test_recovery_cooldown_answers_known_and_unknown_addresses_alike](../../../tests/test_pages/test_send_code_parity.py#L189), [test_recovery_verify_never_accepts_a_code_for_an_unknown_address](../../../tests/test_pages/test_send_code_parity.py#L362), [test_recovery_resend_answers_known_and_unknown_addresses_alike](../../../tests/test_pages/test_send_code_parity.py#L403), [test_recovery_resend_cooldown_answers_alike](../../../tests/test_pages/test_send_code_parity.py#L433)
  - [Контекст исходного плана](../21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-01-PLAN.md#L281-L351)

- `.planning/phases/21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-02-PLAN.md#0` — `partially-enforced` — `6ce85975f6f6` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1260) · [План](../21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-02-PLAN.md#L65)
  - Поведение: После прав и до чтения объявления, аккаунта, целевого расписания или формы выполняется сверка источника на трёх изменяющих POST.
  - Проверяется: AST требует сверку следующей инструкцией после if not user и допускает перед блоком только присваивания user. Сценарий create, update и toggle с явно чужим заголовком проверяет пустой 403, снимок строки и число записей.
  - Правило: test_the_form_route_universe_is_declared_by_name_and_number; test_the_origin_guard_stands_where_its_module_puts_it; test_a_cross_origin_schedule_change_is_refused_and_changes_nothing
  - Место: tests/test_pages/test_origin_guard_on_form_routes.py:280; tests/test_pages/test_origin_guard_on_form_routes.py:305; tests/test_pages/test_origin_guard_schedule_behaviour.py:177
  - Остаток: AST не ограничивает правую часть присваивания user или содержимое блока прав. Тест ответа и снимка состояния не наблюдает ранние чтения или разбор формы без изменений.
  - Тесты: [test_the_form_route_universe_is_declared_by_name_and_number](../../../tests/test_pages/test_origin_guard_on_form_routes.py#L280), [test_the_origin_guard_stands_where_its_module_puts_it](../../../tests/test_pages/test_origin_guard_on_form_routes.py#L305), [test_a_cross_origin_schedule_change_is_refused_and_changes_nothing](../../../tests/test_pages/test_origin_guard_schedule_behaviour.py#L177)
  - [Контекст исходного плана](../21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-02-PLAN.md#L330-L433)

- `.planning/phases/21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-02-PLAN.md#1` — `partially-enforced` — `c6a6baa5d696` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1261) · [План](../21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-02-PLAN.md#L67)
  - Поведение: Расписания принимают клиента без Origin и Sec-Fetch-Site, а предикат происхождения сохраняет границы D-01.
  - Проверяется: Три маршрута изменяют состояние без двух заголовков. Юнит-сценарии предиката утверждают пропуск при отсутствии заголовков, сравнение хоста, отказ Origin без хоста и приоритет Fetch Metadata над Origin. Гейт запрещает повторную проверку заголовков на местах вызова.
  - Правило: test_a_schedule_change_without_origin_headers_still_passes; test_control_a_request_with_neither_header_still_passes; test_a_hostless_origin_is_not_the_same_origin_as_a_hostless_request; test_control_a_matching_origin_host_is_the_same_origin; test_control_a_foreign_origin_host_is_refused; test_control_the_fetch_site_branch_outranks_the_origin_branch; test_no_origin_guard_site_re_examines_the_headerless_boundary
  - Место: tests/test_pages/test_origin_guard_schedule_behaviour.py:227; tests/test_pages/test_origin_guard_on_destructive_routes.py:634; tests/test_pages/test_origin_guard_on_destructive_routes.py:574; tests/test_pages/test_origin_guard_on_destructive_routes.py:605; tests/test_pages/test_origin_guard_on_destructive_routes.py:622; tests/test_pages/test_origin_guard_on_destructive_routes.py:648; tests/test_pages/test_write_path_invariants.py:581
  - Остаток: Не закреплена неизменность всего предиката, включая прочие значения Sec-Fetch-Site, например same-site или none, и все варианты одиночных заголовков.
  - Тесты: [test_a_schedule_change_without_origin_headers_still_passes](../../../tests/test_pages/test_origin_guard_schedule_behaviour.py#L227), [test_control_a_request_with_neither_header_still_passes](../../../tests/test_pages/test_origin_guard_on_destructive_routes.py#L634), [test_a_hostless_origin_is_not_the_same_origin_as_a_hostless_request](../../../tests/test_pages/test_origin_guard_on_destructive_routes.py#L574), [test_control_a_matching_origin_host_is_the_same_origin](../../../tests/test_pages/test_origin_guard_on_destructive_routes.py#L605), [test_control_a_foreign_origin_host_is_refused](../../../tests/test_pages/test_origin_guard_on_destructive_routes.py#L622), [test_control_the_fetch_site_branch_outranks_the_origin_branch](../../../tests/test_pages/test_origin_guard_on_destructive_routes.py#L648), [test_no_origin_guard_site_re_examines_the_headerless_boundary](../../../tests/test_pages/test_write_path_invariants.py#L581)
  - [Контекст исходного плана](../21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-02-PLAN.md#L379-L433)

## Граница адресов перехода и текста уведомлений

- Серьёзность: Высокая
- Последствия: Недопустимый адрес выхода переводит клиента за ожидаемую границу сайта, а произвольный текст из параметра может выглядеть как сообщение приложения.
- Обоснование: Эти сценарии идут после нарушений доступа. Планы 11-15 и 08-02 ограничивают разные источники подстановки в пользовательский ответ.

- `.planning/phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-02-PLAN.md#1` — `partially-enforced` — `158576d8b936` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L270) · [План](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-02-PLAN.md#L49)
  - Поведение: Параметр notice выбирает только полный известный код и не отражает сторонний текст в HTML.
  - Проверяется: Неизвестный, пустой и отсутствующий код возвращают None. Подставленное значение в адресе /profile и /history не оставляет ни рамки в общей области, ни присланного текста в документе.
  - Правило: test_an_unknown_value_draws_nothing_at_all; test_an_unknown_code_draws_nothing_and_never_reaches_the_document; test_an_unknown_notice_code_prints_nothing_at_all
  - Место: tests/test_pages/test_notices_registry.py:224; tests/test_pages/test_shell.py:1965; tests/test_pages/test_notices_channel.py:591
  - Остаток: Отрицательный рендер неизвестного параметра в шелле авторизации и проверка отсутствия эха по всем прочим путям ответа напрямую не упражняются.
  - Тесты: [test_an_unknown_value_draws_nothing_at_all](../../../tests/test_pages/test_notices_registry.py#L224), [test_an_unknown_code_draws_nothing_and_never_reaches_the_document](../../../tests/test_pages/test_shell.py#L1965), [test_an_unknown_notice_code_prints_nothing_at_all](../../../tests/test_pages/test_notices_channel.py#L591)
  - [Контекст исходного плана](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-02-PLAN.md#L124-L188)

- `.planning/phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-04-PLAN.md#1` — `partially-enforced` — `a8c770236027` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L274) · [План](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-04-PLAN.md#L70)
  - Поведение: Без кода или при неизвестном коде общие области сохраняются, но не рисуют рамку и не выводят сырое значение.
  - Проверяется: На /profile без кода обе области существуют и не содержат класса alert. С неизвестным кодом нет alert, отражённого текста и дополнительных узлов script. Пара на /login подтверждает области и положительный рендер.
  - Правило: test_without_a_code_neither_region_draws_a_banner; test_an_unknown_code_draws_nothing_and_never_reaches_the_document
  - Место: tests/test_pages/test_shell.py:1885; tests/test_pages/test_shell.py:1965
  - Остаток: На auth-шелле самостоятельно не посланы пустой и неизвестный коды с утверждением отсутствия рамки и сырого значения.
  - Тесты: [test_without_a_code_neither_region_draws_a_banner](../../../tests/test_pages/test_shell.py#L1885), [test_an_unknown_code_draws_nothing_and_never_reaches_the_document](../../../tests/test_pages/test_shell.py#L1965)
  - [Контекст исходного плана](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-04-PLAN.md#L139-L205)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-15-PLAN.md#1` — `partially-enforced` — `fd1a358405da` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L808) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-15-PLAN.md#L52)
  - Поведение: Проверка использует закрытый перечень хостов, независимый от настроек окружения.
  - Проверяется: Параметризованный вызов внешнего выхода отвергает адреса вне допустимых хостов и выдаёт локальный исход ошибки. Обоснование SAFE_BY_NAME описывает константу, но само по себе её происхождение не проверяет.
  - Правило: test_a_confirmation_address_off_the_closed_host_set_never_reaches_the_header
  - Место: tests/test_pages/test_htmx_response_layer.py:720
  - Остаток: Нет активного утверждения о независимости множества от окружения или настроек. 302 без htmx исключён самим исходным планом.
  - Тесты: [test_a_confirmation_address_off_the_closed_host_set_never_reaches_the_header](../../../tests/test_pages/test_htmx_response_layer.py#L720)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-15-PLAN.md#L145-L213)

## Телефоны и данные мессенджеров в журнале и ответе

- Серьёзность: Высокая
- Последствия: Телефон, credentials или тело ответа мессенджера могут остаться в длительно хранящихся логах или попасть в HTML и stdout. Ошибка маскирования способна одновременно повредить диагностику.
- Обоснование: Общий приоритет определяется устойчивостью копий и охватом операторских процессов. Группа включает ответы маршрутов и разные процессы журналирования, где каждый источник имеет собственную границу проверки.

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-04-PLAN.md#0` — `partially-enforced` — `7e56a3b53d43` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L984) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-04-PLAN.md#L36)
  - Поведение: Журналы приложения и воркеров оставляют account_id и булев phone_set и не выводят номер даже маской.
  - Проверяется: Гейт проверяет ненулевой обход Python и JS и отсутствие найденных выдач номера, синтетика доказывает чувствительность в каждом из четырёх деревьев. Тест формы проверяет account_id, булев phone_set и отсутствие цифр сохранённого номера в событии. Трасер structlog позднего защитного слоя утверждает, что при намеренно поданном номере в JSON приходит маска, то есть абсолютный запрет маски на выходе этой ветви не выполняется.
  - Правило: test_a_planted_number_line_is_found_in_every_gate_tree; test_no_number_reaches_a_python_log_call_in_the_live_trees; test_no_number_reaches_a_js_log_call_in_the_live_tree; test_the_number_reaches_neither_the_address_nor_the_notice_nor_the_log
  - Место: tests/test_phone_privacy_gate.py:5912; tests/test_phone_privacy_gate.py:5336; tests/test_phone_privacy_gate.py:5926; tests/test_pages/test_account_phone_form.py:571
  - Остаток: Нет сквозного утверждения о полном отсутствии номера и маски для любого процесса и любой формы вывода, в частности за пределом статического распознавания. Резервный runtime-слой проверяется на выдачу маски.
  - Тесты: [test_a_planted_number_line_is_found_in_every_gate_tree](../../../tests/test_phone_privacy_gate.py#L5912), [test_no_number_reaches_a_python_log_call_in_the_live_trees](../../../tests/test_phone_privacy_gate.py#L5336), [test_no_number_reaches_a_js_log_call_in_the_live_tree](../../../tests/test_phone_privacy_gate.py#L5926), [test_the_number_reaches_neither_the_address_nor_the_notice_nor_the_log](../../../tests/test_pages/test_account_phone_form.py#L571)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-04-PLAN.md#L177-L307)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-51-PLAN.md#2` — `partially-enforced` — `7bd32ba43856` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1132) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-51-PLAN.md#L54)
  - Поведение: Отказ ORM не раскрывает номер и не мешает законным изменениям других полей.
  - Проверяется: Трасер требует постоянный текст исключения и прежнюю строку при отказе. FOREIGN_WRITES дополнительно проверяет отсутствие цифр и сохранность, а LEGITIMATE_WRITES проверяет создание, изменения status и удаление. Сканер Python охраняет распознанные вызовы журнала.
  - Правило: test_a_planted_backfill_assigning_the_phone_is_refused_and_the_writer_writes; test_a_foreign_write_is_refused; test_a_legitimate_write_passes; test_no_number_reaches_a_python_log_call_in_the_live_trees
  - Место: tests/test_application/test_phone_writer_runtime_guard.py:135; tests/test_application/test_phone_writer_runtime_guard.py:607; tests/test_application/test_phone_writer_runtime_guard.py:837; tests/test_phone_privacy_gate.py:5336
  - Остаток: Записанный журнал конкретной ветви ORM-отказа с номером не перехватывается и не утверждается.
  - Тесты: [test_a_planted_backfill_assigning_the_phone_is_refused_and_the_writer_writes](../../../tests/test_application/test_phone_writer_runtime_guard.py#L135), [test_a_foreign_write_is_refused](../../../tests/test_application/test_phone_writer_runtime_guard.py#L607), [test_a_legitimate_write_passes](../../../tests/test_application/test_phone_writer_runtime_guard.py#L837), [test_no_number_reaches_a_python_log_call_in_the_live_trees](../../../tests/test_phone_privacy_gate.py#L5336)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-51-PLAN.md#L397-L437)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-52-PLAN.md#0` — `partially-enforced` — `fc10760e7311` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1134) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-52-PLAN.md#L49)
  - Поведение: Показывать в диагностике значения, не признанные нормализатором номерами, в частности ID групп и время.
  - Проверяется: Параметры VISIBLE_SUBSTRINGS сравнивают вход и выход для Telegram ID, WhatsApp JID и разных меток времени. JSON-проверка подтверждает неизменный ID группы рядом с замаскированным номером.
  - Правило: test_what_the_normalizer_does_not_read_as_a_number_stays_visible; test_a_number_in_a_structlog_field_is_masked_in_the_rendered_line
  - Место: tests/test_services/test_log_masking.py:147; tests/test_logging_config.py:118
  - Остаток: Таблица не доказывает тождество для всех непризнанных нормализатором цепочек. Позднее правило бюджета отдельно определяет закрытую маску для кандидатов сверх бюджета.
  - Тесты: [test_what_the_normalizer_does_not_read_as_a_number_stays_visible](../../../tests/test_services/test_log_masking.py#L147), [test_a_number_in_a_structlog_field_is_masked_in_the_rendered_line](../../../tests/test_logging_config.py#L118)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-52-PLAN.md#L280-L314)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-52-PLAN.md#1` — `partially-enforced` — `d6b8a3bb5473` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1135) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-52-PLAN.md#L51)
  - Поведение: Сохранить запись и корректную подстановку без утечки через ошибку журнала.
  - Проверяется: Фильтр возвращает True, сохраняет числовой аргумент формата и маскирует номер-целое. Тесты обычного обработчика и корня намеренно дают неверную подстановку и проверяют отчёт без номера. Проверка процессора сверяет значения и сохранность входного события.
  - Правило: test_the_filter_masks_a_stdlib_record_and_keeps_argument_types; test_the_filter_never_raises_and_masks_the_logging_error_report; test_the_processor_masks_every_kind_of_value; test_a_stdlib_record_through_the_root_is_masked
  - Место: tests/test_services/test_log_masking.py:443; tests/test_services/test_log_masking.py:464; tests/test_services/test_log_masking.py:395; tests/test_logging_config.py:176
  - Остаток: Аварийный сценарий с непечатаемым объектом относится к фильтру. Отдельный отказ внутри процессора и прочие форматы ошибок этими примерами не проверяются.
  - Тесты: [test_the_filter_masks_a_stdlib_record_and_keeps_argument_types](../../../tests/test_services/test_log_masking.py#L443), [test_the_filter_never_raises_and_masks_the_logging_error_report](../../../tests/test_services/test_log_masking.py#L464), [test_the_processor_masks_every_kind_of_value](../../../tests/test_services/test_log_masking.py#L395), [test_a_stdlib_record_through_the_root_is_masked](../../../tests/test_logging_config.py#L176)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-52-PLAN.md#L280-L314)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-57-PLAN.md#0` — `partially-enforced` — `780eefa42547` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1149) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-57-PLAN.md#L37)
  - Поведение: Worker, beat и ребёнок пула выводят номер через настроенный конвейер; второй обработчик без маски отсутствует на проверяемом корне.
  - Проверяется: Worker и beat дают записи structlog и stdlib с маской, ребёнок пула даёт проверенную запись stdlib. Worker-state требует один корневой обработчик и подключённую настройку, контроль без получателя отличает штатный режим. Статический обход проверяет перенастройку вне logging_config в app и scripts.
  - Правило: test_a_celery_worker_prints_a_mask_not_a_number; test_celery_beat_prints_a_mask_not_a_number; test_a_prefork_pool_child_keeps_the_mask; test_the_worker_neither_hijacks_the_root_nor_redirects_print; test_control_without_the_receiver_the_worker_prints_the_number; test_no_logging_reconfiguration_outside_the_logging_config
  - Место: tests/test_worker/test_celery_log_mask.py:195; tests/test_worker/test_celery_log_mask.py:200; tests/test_worker/test_celery_log_mask.py:205; tests/test_worker/test_celery_log_mask.py:216; tests/test_worker/test_celery_log_mask.py:236; tests/test_phone_privacy_gate.py:5746
  - Остаток: Число корневых обработчиков прямо проверяется у Worker. Для beat и ребёнка пула правило утверждает наличие защищённого обработчика и безопасный вывод зонда, но не запрещает каждый неиспользованный второй обработчик.
  - Тесты: [test_a_celery_worker_prints_a_mask_not_a_number](../../../tests/test_worker/test_celery_log_mask.py#L195), [test_celery_beat_prints_a_mask_not_a_number](../../../tests/test_worker/test_celery_log_mask.py#L200), [test_a_prefork_pool_child_keeps_the_mask](../../../tests/test_worker/test_celery_log_mask.py#L205), [test_the_worker_neither_hijacks_the_root_nor_redirects_print](../../../tests/test_worker/test_celery_log_mask.py#L216), [test_control_without_the_receiver_the_worker_prints_the_number](../../../tests/test_worker/test_celery_log_mask.py#L236), [test_no_logging_reconfiguration_outside_the_logging_config](../../../tests/test_phone_privacy_gate.py#L5746)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-57-PLAN.md#L282-L319)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-60-PLAN.md#0` — `partially-enforced` — `b777f4a07347` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1157) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-60-PLAN.md#L44)
  - Поведение: Маска сохраняет таблицы О-24 и применяет обе документированные границы к распознаванию номера.
  - Проверяется: Три параметризованные таблицы утверждают видимый исход, точную маску или названную цену. Отдельная серия из 70 кандидатов требует обычную маску до бюджета и замещение цифр после бюджета, с сохранением числа кандидатов.
  - Правило: test_a_number_the_normalizer_recognises_is_masked; test_what_the_normalizer_does_not_read_as_a_number_stays_visible; test_the_named_cost_masks_an_id_the_auto_path_reads_as_a_number; test_beyond_the_budget_a_candidate_is_masked_closed
  - Место: tests/test_services/test_log_masking.py:140; tests/test_services/test_log_masking.py:147; tests/test_services/test_log_masking.py:154; tests/test_services/test_log_masking.py:274
  - Остаток: Полностью проверены строки названных таблиц и закрытый исход на длинной серии. Нет сравнения с нормализатором для произвольных непризнанных цепочек в смешанных полях внутри бюджета.
  - Тесты: [test_a_number_the_normalizer_recognises_is_masked](../../../tests/test_services/test_log_masking.py#L140), [test_what_the_normalizer_does_not_read_as_a_number_stays_visible](../../../tests/test_services/test_log_masking.py#L147), [test_the_named_cost_masks_an_id_the_auto_path_reads_as_a_number](../../../tests/test_services/test_log_masking.py#L154), [test_beyond_the_budget_a_candidate_is_masked_closed](../../../tests/test_services/test_log_masking.py#L274)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-60-PLAN.md#L218-L256)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-60-PLAN.md#1` — `partially-enforced` — `e9e251a7ae4f` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1158) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-60-PLAN.md#L46)
  - Поведение: Длинное поле не отключает маску, а запись и её содержимое переживают обработку и исчерпание бюджета.
  - Проверяется: Ряд из 70 кандидатов проверяет сохранение числа масок и отсутствие цифр после исчерпания бюджета. Интеграционное правило проверяет полный длинный путь запроса без номера. Тесты процессора и фильтра утверждают ключи и значения события, True и безопасный отчёт.
  - Правило: test_beyond_the_budget_a_candidate_is_masked_closed; test_the_processor_masks_every_kind_of_value; test_the_filter_never_raises_and_masks_the_logging_error_report; test_a_long_split_request_path_is_logged_in_bounded_time
  - Место: tests/test_services/test_log_masking.py:274; tests/test_services/test_log_masking.py:395; tests/test_services/test_log_masking.py:464; tests/test_logging_config.py:288
  - Остаток: Нет одного сквозного правила с длинным полем сверх бюджета, соседними полями и обоими конвейерами. Отказ процессора на аварийном входе отдельно не моделируется.
  - Тесты: [test_beyond_the_budget_a_candidate_is_masked_closed](../../../tests/test_services/test_log_masking.py#L274), [test_the_processor_masks_every_kind_of_value](../../../tests/test_services/test_log_masking.py#L395), [test_the_filter_never_raises_and_masks_the_logging_error_report](../../../tests/test_services/test_log_masking.py#L464), [test_a_long_split_request_path_is_logged_in_bounded_time](../../../tests/test_logging_config.py#L288)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-60-PLAN.md#L218-L256)

- `.planning/phases/18-ruchnaya-pravka-nomera/18-02-PLAN.md#1` — `partially-enforced` — `be65618c5f55` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1194) · [План](../../milestones/v2.2-phases/18-ruchnaya-pravka-nomera/18-02-PLAN.md#L102)
  - Поведение: Аргументы журнала и print, путь ответа и уведомление не несут номер или его исходный текст.
  - Проверяется: Успешный POST перехватывается до форматирования в caplog. Проверены account_id, phone_set, отсутствие известных полей с номером, адрес с кодом и текст уведомления. Живой статический обход подтверждает отсутствие распознанных вызовов передачи номера.
  - Правило: test_the_number_reaches_neither_the_address_nor_the_notice_nor_the_log; test_a_valid_number_is_saved_and_the_redirect_carries_only_the_outcome_code; test_no_number_reaches_a_python_log_call_in_the_live_trees
  - Место: tests/test_pages/test_account_phone_form.py:571; tests/test_pages/test_account_phone_form.py:188; tests/test_phone_privacy_gate.py:5336
  - Остаток: Прямой опыт покрывает успешное сохранение без htmx. Нет отдельного перехвата print и проверки всех представлений номера и причин отказа на обоих транспортах.
  - Тесты: [test_the_number_reaches_neither_the_address_nor_the_notice_nor_the_log](../../../tests/test_pages/test_account_phone_form.py#L571), [test_a_valid_number_is_saved_and_the_redirect_carries_only_the_outcome_code](../../../tests/test_pages/test_account_phone_form.py#L188), [test_no_number_reaches_a_python_log_call_in_the_live_trees](../../../tests/test_phone_privacy_gate.py#L5336)
  - [Контекст исходного плана](../../milestones/v2.2-phases/18-ruchnaya-pravka-nomera/18-02-PLAN.md#L364-L455)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-01-PLAN.md#2` — `partially-enforced` — `5df95c6f87c4` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1203) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-01-PLAN.md#L58)
  - Поведение: Номер и объекты результата TG не выходят в журнал, stdout или тело ответа подключения.
  - Проверяется: Лог-тест 2FA проверяет ровно account_id и outcome после вычитания служебных ключей и отсутствие номера. Оба ответа «Подключено» исключают варианты номера, repr двух датаклассов — его цифры. Python-гейт проверяет распознанные вызовы вывода.
  - Правило: test_the_capture_log_carries_no_number; test_a_qr_scan_gives_the_new_account_its_number_without_a_second_connection; test_a_right_password_gives_the_new_account_its_number; test_the_number_stays_out_of_the_state_and_result_repr; test_no_number_reaches_a_python_log_call_in_the_live_trees
  - Место: tests/test_routes/test_tg_user_auth.py:644; tests/test_routes/test_tg_user_auth.py:486; tests/test_routes/test_tg_user_auth.py:580; tests/test_messengers/test_telegram_user.py:755; tests/test_phone_privacy_gate.py:5336
  - Остаток: Прямой запрет передавать сами объекты User и состояния, все виды их преобразования и stdout на всех ветках входа не обеспечен этими утверждениями.
  - Тесты: [test_the_capture_log_carries_no_number](../../../tests/test_routes/test_tg_user_auth.py#L644), [test_a_qr_scan_gives_the_new_account_its_number_without_a_second_connection](../../../tests/test_routes/test_tg_user_auth.py#L486), [test_a_right_password_gives_the_new_account_its_number](../../../tests/test_routes/test_tg_user_auth.py#L580), [test_the_number_stays_out_of_the_state_and_result_repr](../../../tests/test_messengers/test_telegram_user.py#L755), [test_no_number_reaches_a_python_log_call_in_the_live_trees](../../../tests/test_phone_privacy_gate.py#L5336)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-01-PLAN.md#L237-L248)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-02-PLAN.md#1` — `partially-enforced` — `50cf736b1952` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1207) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-02-PLAN.md#L51)
  - Поведение: Приватность данных WA при разборе JID и журналировании воркера, включая уровень Baileys.
  - Проверяется: Node-тест наблюдает ноль вызовов console при разборе PN, LID и мусора. JS-гейт реально обходит wa_worker, распознаёт журнал, консоль и известные JID-носители в вызовах.
  - Правило: test_the_parser_writes_nothing_to_the_console; test_no_number_reaches_a_js_log_call_in_the_live_tree
  - Место: tests/test_worker/test_wa_worker_own_phone.py:168; tests/test_phone_privacy_gate.py:5926
  - Остаток: Нет утверждения о значении BAILEYS_LOG_LEVEL. Покрытие вызовов журнала ограничено распознанными носителями и не гарантирует обнаружение любого алиаса me или внутреннего сообщения зависимости.
  - Тесты: [test_the_parser_writes_nothing_to_the_console](../../../tests/test_worker/test_wa_worker_own_phone.py#L168), [test_no_number_reaches_a_js_log_call_in_the_live_tree](../../../tests/test_phone_privacy_gate.py#L5926)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-02-PLAN.md#L194-L198)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-03-PLAN.md#1` — `partially-enforced` — `3c8b15a1ef54` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1210) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-03-PLAN.md#L43)
  - Поведение: Журнал MAX при захвате номера не выдаёт client.me, contact, номер и текст исключения.
  - Проверяется: Три ветки caplog при сообщённом номере, сбое свойства me и исключении захвата исключают цифры. На исключении проверены символические RuntimeError и идентификатор аккаунта. Статический тест включает max_worker в Python-обход.
  - Правило: test_the_capture_writes_no_number_to_the_log; test_no_number_reaches_a_python_log_call_in_the_live_trees
  - Место: tests/test_worker/test_max_worker.py:399; tests/test_phone_privacy_gate.py:5336
  - Остаток: Тест журнала не сравнивает сообщение целиком и не ловит любой текст исключения без контрольных цифр. Все способы передачи целых объектов client.me и contact отдельно не проверяются.
  - Тесты: [test_the_capture_writes_no_number_to_the_log](../../../tests/test_worker/test_max_worker.py#L399), [test_no_number_reaches_a_python_log_call_in_the_live_trees](../../../tests/test_phone_privacy_gate.py#L5336)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-03-PLAN.md#L238-L266)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-05-PLAN.md#2` — `partially-enforced` — `3bca5a5d6421` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1216) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-05-PLAN.md#L71)
  - Поведение: Захват WA не выдаёт номер, ответ /status или текст исключения в логах.
  - Проверяется: На отказе писателя caplog исключает контрольные цифры и проверяет account_id и RuntimeError. На отказе GET точное утверждение требует единственный warning только с error_type. Статический Python-гейт проверяет распознанные носители номера.
  - Правило: test_a_failing_capture_still_connects_the_account; test_get_own_phone_logs_only_the_error_type_when_the_transport_fails; test_no_number_reaches_a_python_log_call_in_the_live_trees
  - Место: tests/test_pages/test_connect_phone_capture.py:170; tests/test_messengers/test_whatsapp.py:290; tests/test_phone_privacy_gate.py:5336
  - Остаток: Не проверены точный набор полей события успеха, тело статуса как объект и текст исключения захвата без контрольных цифр.
  - Тесты: [test_a_failing_capture_still_connects_the_account](../../../tests/test_pages/test_connect_phone_capture.py#L170), [test_get_own_phone_logs_only_the_error_type_when_the_transport_fails](../../../tests/test_messengers/test_whatsapp.py#L290), [test_no_number_reaches_a_python_log_call_in_the_live_trees](../../../tests/test_phone_privacy_gate.py#L5336)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-05-PLAN.md#L245-L265)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-05-PLAN.md#3` — `partially-enforced` — `2b3089cc4fef` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1217) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-05-PLAN.md#L73)
  - Поведение: Запрос номера WA выполняется один раз при готовности, контракт проверки соединения сохранён, финальный шаг не печатает номер.
  - Проверяется: На успешном опросе два точных обращения /status и отсутствие номера во фрагменте. В ожидании один /status и /qr, задача синхронизации не запущена. Тесты адаптера отдельно удерживают true при подключении, false при отключении и сетевом сбое.
  - Правило: test_a_wa_connection_stores_the_number_the_worker_reported; test_the_number_is_not_asked_before_the_account_connects; test_check_connection_connected; test_check_connection_disconnected; test_check_connection_bridge_down
  - Место: tests/test_pages/test_connect_phone_capture.py:74; tests/test_pages/test_connect_phone_capture.py:235; tests/test_messengers/test_whatsapp.py:186; tests/test_messengers/test_whatsapp.py:203; tests/test_messengers/test_whatsapp.py:218
  - Остаток: Это проверки наблюдаемого поведения WA. Они не запрещают изменения реализации check_connection с тем же результатом или повтор запроса на каждой непроверенной ветке отказа.
  - Тесты: [test_a_wa_connection_stores_the_number_the_worker_reported](../../../tests/test_pages/test_connect_phone_capture.py#L74), [test_the_number_is_not_asked_before_the_account_connects](../../../tests/test_pages/test_connect_phone_capture.py#L235), [test_check_connection_connected](../../../tests/test_messengers/test_whatsapp.py#L186), [test_check_connection_disconnected](../../../tests/test_messengers/test_whatsapp.py#L203), [test_check_connection_bridge_down](../../../tests/test_messengers/test_whatsapp.py#L218)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-05-PLAN.md#L247-L275)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-06-PLAN.md#3` — `partially-enforced` — `8ea2ead5b652` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1222) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-06-PLAN.md#L54)
  - Поведение: Приватность введённого номера и credentials при старте MAX, с сохранением границы учёта 302.
  - Проверяется: Python-гейт обходит приложение и проверяет распознанные вызовы с номером, тест тела 422 проверяет безопасный вывод вне журнала. Счётчик сверяет распознанные утверждения в своей вселенной POST с объявленным количеством.
  - Правило: test_no_number_reaches_a_python_log_call_in_the_live_trees; test_the_number_of_paired_302_assertions_is_the_declared_one
  - Место: tests/test_phone_privacy_gate.py:5336; tests/test_pages/test_htmx_post_pairs.py:3617
  - Остаток: Для старта MAX не найден тест журнала с конкретными значениями ввода и credentials, включая их передачу под общим именем. Счётчик не проверяет все произвольные сравнения 302 вне своей вселенной.
  - Тесты: [test_no_number_reaches_a_python_log_call_in_the_live_trees](../../../tests/test_phone_privacy_gate.py#L5336), [test_the_number_of_paired_302_assertions_is_the_declared_one](../../../tests/test_pages/test_htmx_post_pairs.py#L3617)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-06-PLAN.md#L221-L245)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-07-PLAN.md#2` — `partially-enforced` — `8ea2ead5b652` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1225) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-07-PLAN.md#L58)
  - Поведение: Опрос MAX скрывает номер формы, ответ мессенджера и credentials из лога. Строка также сохраняет границу учёта 302.
  - Проверяется: При отказе писателя проверены поля account_id/error_type и отсутствие цифр обоих номеров, при отказе транспорта MAX мок принимает только error_type. Python-гейт ищет распознанные носители, счётчик 302 держит свою область POST.
  - Правило: test_a_failing_max_capture_still_connects_the_account; test_get_own_phone_logs_only_the_error_type_when_the_transport_fails; test_no_number_reaches_a_python_log_call_in_the_live_trees; test_the_number_of_paired_302_assertions_is_the_declared_one
  - Место: tests/test_pages/test_connect_phone_capture.py:439; tests/test_messengers/test_max.py:201; tests/test_phone_privacy_gate.py:5336; tests/test_pages/test_htmx_post_pairs.py:3617
  - Остаток: Нет независимого наблюдения credentials с идентификатором сессии в логах и состава события успеха. Из счётчика не следует запрет любых утверждений 302 вне его области.
  - Тесты: [test_a_failing_max_capture_still_connects_the_account](../../../tests/test_pages/test_connect_phone_capture.py#L439), [test_get_own_phone_logs_only_the_error_type_when_the_transport_fails](../../../tests/test_messengers/test_max.py#L201), [test_no_number_reaches_a_python_log_call_in_the_live_trees](../../../tests/test_phone_privacy_gate.py#L5336), [test_the_number_of_paired_302_assertions_is_the_declared_one](../../../tests/test_pages/test_htmx_post_pairs.py#L3617)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-07-PLAN.md#L215-L236)

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-01-PLAN.md#2` — `partially-enforced` — `85779adfb035` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1231) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-01-PLAN.md#L55)
  - Поведение: Отчёт дозаполнения держит маску, не печатает секреты и не подключает настройку журнала приложения. Записанные изъятия не расширяются.
  - Проверяется: В записи и просмотре на двух номерах ожидаются маски, длинные цифры, credentials и секрет из исключения отсутствуют. Python-гейт проверяет распознанные носители, конфигурацию журнала и потолок изъятий. Замер без setup_logging проверяет отсутствие распознанных импортов и обращений к этому имени в scripts.
  - Правило: test_output_masks_numbers_and_has_a_filled_line; test_no_number_reaches_a_python_log_call_in_the_live_trees; test_no_logging_reconfiguration_outside_the_logging_config; test_the_exception_registry_stays_under_its_ceiling; test_the_processes_without_setup_logging_are_measured_and_named
  - Место: tests/test_scripts/test_backfill_account_phones.py:539; tests/test_phone_privacy_gate.py:5336; tests/test_phone_privacy_gate.py:5746; tests/test_phone_privacy_gate.py:5944; tests/test_services/test_log_masking.py:666
  - Остаток: Способ безопасной передачи маски непосредственно в print не закреплён для всех форм. Нет отдельного контроля произвольного repr ответа источника, динамического импорта настройки и неизменности самих списков изъятий в пределах потолка.
  - Тесты: [test_output_masks_numbers_and_has_a_filled_line](../../../tests/test_scripts/test_backfill_account_phones.py#L539), [test_no_number_reaches_a_python_log_call_in_the_live_trees](../../../tests/test_phone_privacy_gate.py#L5336), [test_no_logging_reconfiguration_outside_the_logging_config](../../../tests/test_phone_privacy_gate.py#L5746), [test_the_exception_registry_stays_under_its_ceiling](../../../tests/test_phone_privacy_gate.py#L5944), [test_the_processes_without_setup_logging_are_measured_and_named](../../../tests/test_services/test_log_masking.py#L666)
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-01-PLAN.md#L275-L285)

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-02-PLAN.md#3` — `partially-enforced` — `f8f66b95230c` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1236) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-02-PLAN.md#L53)
  - Поведение: Ошибочные ответы /status и сбои транспорта WA/MAX не выводят тело или текст исключения.
  - Проверяется: Для обоих типов тест подставляет секрет в ConnectError, ReadTimeout, тело 503 и неверный JSON. Точная строка исхода ожидает класс, код или безопасную фразу и исключает секрет в stdout.
  - Правило: test_classify_status_transport_failures_are_unreachable
  - Место: tests/test_scripts/test_backfill_account_phones.py:796
  - Остаток: Нет отдельного утверждения об отсутствии repr корректного ответа с дополнительными произвольными полями во всех ветках вывода.
  - Тесты: [test_classify_status_transport_failures_are_unreachable](../../../tests/test_scripts/test_backfill_account_phones.py#L796)
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-02-PLAN.md#L283-L310)

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-07-PLAN.md#2` — `partially-enforced` — `217db90a4263` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1254) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-07-PLAN.md#L48)
  - Поведение: В отчёте записи и просмотра выдаётся маска, сохраняется приватность credentials, текста исключения и repr ответа источника.
  - Проверяется: Тест подставляет два разных номера и исключение с секретом. В обоих режимах проверяет маски и строку отказа с классом, исключает credentials, секрет и длинные цифры. Тест TG также проверяет отсутствие валидной строки сессии.
  - Правило: test_output_masks_numbers_and_has_a_filled_line; test_telegram_output_carries_no_session_or_exception_text; test_no_number_reaches_a_python_log_call_in_the_live_trees
  - Место: tests/test_scripts/test_backfill_account_phones.py:539; tests/test_scripts/test_backfill_account_phones.py:1758; tests/test_phone_privacy_gate.py:5336
  - Остаток: Точный вызов mask_phone прямо в print и отсутствие всякого repr ответа, включая данные вне контрольных шаблонов, не проверены на всех путях.
  - Тесты: [test_output_masks_numbers_and_has_a_filled_line](../../../tests/test_scripts/test_backfill_account_phones.py#L539), [test_telegram_output_carries_no_session_or_exception_text](../../../tests/test_scripts/test_backfill_account_phones.py#L1758), [test_no_number_reaches_a_python_log_call_in_the_live_trees](../../../tests/test_phone_privacy_gate.py#L5336)
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-07-PLAN.md#L218-L230)

## Сохранность выбранных и удалённых вложений

- Серьёзность: Высокая
- Последствия: Пересечение автосохранения, загрузки и удаления может без предупреждения потерять вложение или вернуть уже снятый файл в объявление. Лишнее чтение признанного недопустимым запроса увеличивает нагрузку на загрузку.
- Обоснование: Сопоставимая тяжесть с долгосрочной порчей данных. Планы 12-04…13 фиксируют цепочку от выбора и отказа до фактического следующего сохранения.

- `.planning/phases/12-zagruzka-izobrazheniy-bez-fetch/12-04-PLAN.md#0` — `partially-enforced` — `26f17768e59f` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L838) · [План](../../milestones/v2.1-phases/12-zagruzka-izobrazheniy-bez-fetch/12-04-PLAN.md#L43)
  - Поведение: Предел числа вложений сохраняется от сверки существующих ключей до наполнения свободных мест и следующего сохранения.
  - Проверяется: При двух занятых местах и потолке четыре тест принимает первые два файла и именует остальные. Отдельно проверены отказ сохранению сверх предела и сохранение всех ранее законных ключей при сниженном потолке.
  - Правило: test_ceiling_takes_the_free_slots_and_refuses_the_rest; test_own_keys_over_the_ceiling_are_not_erased_by_a_new_batch; test_attachment_limit_is_a_closed_boundary
  - Место: tests/test_pages/test_ads_image_upload.py:604; tests/test_pages/test_ads_image_upload.py:723; tests/test_pages/test_ads_editor.py:1635
  - Остаток: Примеры утверждают границу продукта, но не единственность реализации расчёта. Поздняя ветвь разбирает ранее прикреплённые ключи через разделение, поэтому буквальное требование одного инструмента не следует из этих тестов.
  - Тесты: [test_ceiling_takes_the_free_slots_and_refuses_the_rest](../../../tests/test_pages/test_ads_image_upload.py#L604), [test_own_keys_over_the_ceiling_are_not_erased_by_a_new_batch](../../../tests/test_pages/test_ads_image_upload.py#L723), [test_attachment_limit_is_a_closed_boundary](../../../tests/test_pages/test_ads_editor.py#L1635)
  - [Контекст исходного плана](../../milestones/v2.1-phases/12-zagruzka-izobrazheniy-bez-fetch/12-04-PLAN.md#L201-L258)

- `.planning/phases/12-zagruzka-izobrazheniy-bez-fetch/12-06-PLAN.md#0` — `partially-enforced` — `036c96ae6df7` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L842) · [План](../../milestones/v2.1-phases/12-zagruzka-izobrazheniy-bez-fetch/12-06-PLAN.md#L45)
  - Поведение: Отказ сверки ключей сохраняет уже прикреплённые вложения в полосе и при следующем сохранении.
  - Проверяется: Смешанная партия возвращает свой ключ, а следующий POST записывает его в Ad.images. При снижении потолка одиннадцать своих ключей остаются в полосе при лимите десять.
  - Правило: test_an_own_key_survives_a_foreign_key_in_the_same_batch; test_the_keys_that_survive_a_refusal_are_the_ones_the_next_save_persists; test_own_keys_over_the_ceiling_are_not_erased_by_a_new_batch
  - Место: tests/test_pages/test_ads_image_upload.py:914; tests/test_pages/test_ads_image_upload.py:1071; tests/test_pages/test_ads_image_upload.py:723
  - Остаток: Сценарий уже сохранённого ключа старого формата назван в плане остатком. Сохранение его плитки и ключа в базе не подтверждено.
  - Тесты: [test_an_own_key_survives_a_foreign_key_in_the_same_batch](../../../tests/test_pages/test_ads_image_upload.py#L914), [test_the_keys_that_survive_a_refusal_are_the_ones_the_next_save_persists](../../../tests/test_pages/test_ads_image_upload.py#L1071), [test_own_keys_over_the_ceiling_are_not_erased_by_a_new_batch](../../../tests/test_pages/test_ads_image_upload.py#L723)
  - [Контекст исходного плана](../../milestones/v2.1-phases/12-zagruzka-izobrazheniy-bez-fetch/12-06-PLAN.md#L118-L212)

- `.planning/phases/12-zagruzka-izobrazheniy-bez-fetch/12-07-PLAN.md#0` — `partially-enforced` — `3a48a3be671f` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L843) · [План](../../milestones/v2.1-phases/12-zagruzka-izobrazheniy-bez-fetch/12-07-PLAN.md#L56)
  - Поведение: При частичном отказе пользователь видит имя каждого отклонённого файла, а принятые ключи и причина переживают автосохранение и перекрывающийся выбор.
  - Проверяется: Смешанная партия возвращает принятый ключ и именованный отказ. Следующий POST не возвращает узел полосы и сохраняет ключ в базе. Разметочный гейт проверяет стратегию очереди форм.
  - Правило: test_partial_batch_keeps_the_accepted_file; test_a_refusal_row_survives_the_autosave_the_same_response_triggers
  - Место: tests/test_pages/test_ads_image_upload.py:554; tests/test_pages/test_ads_image_upload.py:1133
  - Остаток: Ни один из этих прогонов не исполняет браузерную очередь. План прямо оставляет средний из трёх выборов вытесняемым, а отказ парсера даёт общую строку вместо имён.
  - Тесты: [test_partial_batch_keeps_the_accepted_file](../../../tests/test_pages/test_ads_image_upload.py#L554), [test_a_refusal_row_survives_the_autosave_the_same_response_triggers](../../../tests/test_pages/test_ads_image_upload.py#L1133)
  - [Контекст исходного плана](../../milestones/v2.1-phases/12-zagruzka-izobrazheniy-bez-fetch/12-07-PLAN.md#L98-L200)

- `.planning/phases/12-zagruzka-izobrazheniy-bez-fetch/12-11-PLAN.md#0` — `partially-enforced` — `021108aada82` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L846) · [План](../../milestones/v2.1-phases/12-zagruzka-izobrazheniy-bez-fetch/12-11-PLAN.md#L64)
  - Поведение: Видимый прикреплённый ключ не исчезает молча с экрана или из базы при пересечении загрузки и убирания.
  - Проверяется: Порядок II сохраняет принятый ключ в ответе загрузки и адресует удаление только выбранной плитки. Порядок I передаёт снимок и метку в автосохранение, которое сохраняет другой ключ в базе.
  - Правило: test_order_ii_a_stored_key_is_not_carried_out_by_the_removal; test_order_i_a_removed_key_does_not_come_back_when_the_upload_lands_last
  - Место: tests/test_pages/test_ads_image_upload.py:1214; tests/test_pages/test_ads_image_upload.py:1320
  - Остаток: В порядке II тест проверяет сохранённый ключ в ответе загрузки, но не его запись после финального автосохранения. Общее утверждение о каждом видимом ключе шире двух сценариев.
  - Тесты: [test_order_ii_a_stored_key_is_not_carried_out_by_the_removal](../../../tests/test_pages/test_ads_image_upload.py#L1214), [test_order_i_a_removed_key_does_not_come_back_when_the_upload_lands_last](../../../tests/test_pages/test_ads_image_upload.py#L1320)
  - [Контекст исходного плана](../../milestones/v2.1-phases/12-zagruzka-izobrazheniy-bez-fetch/12-11-PLAN.md#L119-L269)

- `.planning/phases/12-zagruzka-izobrazheniy-bez-fetch/12-12-PLAN.md#0` — `partially-enforced` — `2f85d22462f6` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L849) · [План](../../milestones/v2.1-phases/12-zagruzka-izobrazheniy-bez-fetch/12-12-PLAN.md#L67)
  - Поведение: Снятое вложение без нового выбора пользователя не прикрепляется снова в документе или базе.
  - Проверяется: В порядке I запоздалый снимок приносит прежний ключ. Следующее автосохранение вычитает метку, оставляет правильный список в базе и адресно убирает плитку. Проверка снятия допускает возвращение ключа только в вычитающей метке.
  - Правило: test_order_i_a_removed_key_does_not_come_back_when_the_upload_lands_last; test_the_removal_mark_is_the_only_place_the_removed_key_comes_back
  - Место: tests/test_pages/test_ads_image_upload.py:1320; tests/test_pages/test_ads_editor.py:1013
  - Остаток: Запоздавший фрагмент может на один круг снова показать плитку. Тесты утверждают коррекцию ответом автосохранения и ограничены меткой живого документа.
  - Тесты: [test_order_i_a_removed_key_does_not_come_back_when_the_upload_lands_last](../../../tests/test_pages/test_ads_image_upload.py#L1320), [test_the_removal_mark_is_the_only_place_the_removed_key_comes_back](../../../tests/test_pages/test_ads_editor.py#L1013)
  - [Контекст исходного плана](../../milestones/v2.1-phases/12-zagruzka-izobrazheniy-bez-fetch/12-12-PLAN.md#L123-L277)

- `.planning/phases/12-zagruzka-izobrazheniy-bez-fetch/12-13-PLAN.md#0` — `partially-enforced` — `1df90baafbce` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L852) · [План](../../milestones/v2.1-phases/12-zagruzka-izobrazheniy-bez-fetch/12-13-PLAN.md#L44)
  - Поведение: Каждый действительно выбранный файл, не прикреплённый к объявлению, получает собственную строку с именем.
  - Проверяется: В тесте отказа из-за ключа два выбранных файла получают ровно по строке помимо причины для ключа. Частичный успех и сбой хранилища отдельно проверяют именование. При раннем отказе разбора текущий тест проверяет читаемую общую строку.
  - Правило: test_a_refused_key_does_not_swallow_the_batch_silently; test_partial_batch_keeps_the_accepted_file; test_a_storage_failure_becomes_a_row_and_keeps_the_accepted_keys
  - Место: tests/test_pages/test_ads_image_upload.py:993; tests/test_pages/test_ads_image_upload.py:554; tests/test_pages/test_ads_image_upload.py:1577
  - Остаток: В отказе разборщика по числу частей имена отдельных файлов недоступны. Общая формулировка также шире проверенной ветви чужого ключа.
  - Тесты: [test_a_refused_key_does_not_swallow_the_batch_silently](../../../tests/test_pages/test_ads_image_upload.py#L993), [test_partial_batch_keeps_the_accepted_file](../../../tests/test_pages/test_ads_image_upload.py#L554), [test_a_storage_failure_becomes_a_row_and_keeps_the_accepted_keys](../../../tests/test_pages/test_ads_image_upload.py#L1577)
  - [Контекст исходного плана](../../milestones/v2.1-phases/12-zagruzka-izobrazheniy-bez-fetch/12-13-PLAN.md#L117-L143)

- `.planning/phases/12-zagruzka-izobrazheniy-bez-fetch/12-13-PLAN.md#1` — `partially-enforced` — `b0df5e4739e5` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L853) · [План](../../milestones/v2.1-phases/12-zagruzka-izobrazheniy-bez-fetch/12-13-PLAN.md#L47)
  - Поведение: После отказа сверки скрытых ключей обработчик не читает содержимое файловых частей и не записывает их.
  - Проверяется: Тесты на стороне маршрута проверяют ноль вызовов записи при своём и чужом ключе вместе и при отказе партии с двумя файлами. Строки отказа берут имена частей.
  - Правило: test_an_own_key_survives_a_foreign_key_in_the_same_batch; test_a_refused_key_does_not_swallow_the_batch_silently
  - Место: tests/test_pages/test_ads_image_upload.py:914; tests/test_pages/test_ads_image_upload.py:993
  - Остаток: Проверки перехватывают запись в хранилище, но не контролируют чтение содержимого обработчиком после разбора. Чтение ASGI-разборщиком до сверки прямо допускается планом.
  - Тесты: [test_an_own_key_survives_a_foreign_key_in_the_same_batch](../../../tests/test_pages/test_ads_image_upload.py#L914), [test_a_refused_key_does_not_swallow_the_batch_silently](../../../tests/test_pages/test_ads_image_upload.py#L993)
  - [Контекст исходного плана](../../milestones/v2.1-phases/12-zagruzka-izobrazheniy-bez-fetch/12-13-PLAN.md#L130-L143)

## Ручные номера и единый писатель

- Серьёзность: Высокая
- Последствия: Гонка, ошибка постановки флага или обход писателя могут перезаписать выбранный пользователем номер, изменить служебные поля строки или создать несовместимое состояние учётной записи.
- Обоснование: Здесь цена выше простой ошибки подписи. План 16-05 ставит ручной выбор выше автообновления, а 18-02, 19-01/05/07 и 20-01 применяют эту границу на независимых входах.

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-03-PLAN.md#0` — `partially-enforced` — `2769cd93c95f` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L982) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-03-PLAN.md#L43)
  - Поведение: Ревизия и модель разрешают одному номеру принадлежать нескольким строкам аккаунтов.
  - Проверяется: После upgrade 0023 две строки SQLite получают одинаковый номер и PRAGMA не видит индексов. Модельный тест flush пропускает пару TG/WA с одним номером. Форма пропускает совпадение двух TG и показывает оба аккаунта. Мера снята на SQLite.
  - Правило: test_two_accounts_with_one_number_coexist_and_no_index_exists; test_two_accounts_share_one_number; test_the_same_number_on_two_accounts_makes_them_twins_without_a_refusal
  - Место: tests/test_migrations/test_0023_messenger_account_phone.py:343; tests/test_models/test_messenger_account_phone_check.py:166; tests/test_pages/test_account_phone_form.py:628
  - Остаток: Отдельная PostgreSQL-ветвь DDL 0023 не запускается этими тестами. Модельная проверка форм колонок сверяет типы и nullable, не ограничения уникальности PostgreSQL.
  - Тесты: [test_two_accounts_with_one_number_coexist_and_no_index_exists](../../../tests/test_migrations/test_0023_messenger_account_phone.py#L343), [test_two_accounts_share_one_number](../../../tests/test_models/test_messenger_account_phone_check.py#L166), [test_the_same_number_on_two_accounts_makes_them_twins_without_a_refusal](../../../tests/test_pages/test_account_phone_form.py#L628)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-03-PLAN.md#L284-L346)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-03-PLAN.md#1` — `partially-enforced` — `ef93bdb2b532` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L983) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-03-PLAN.md#L45)
  - Поведение: 0023 оставляет старые номера неизвестными, сохраняя исходные данные, а заполнение выполняет единый писатель.
  - Проверяется: Реальный upgrade на временной SQLite с посевом TG, WA и MAX оставляет все три пары NULL/0 и исходный credentials MAX. Проверка снимка сравнивает остальные колонки до и после. Для последующей записи есть анализ app и scripts и тест отказа чужих ORM-операций с сохранением строки после rollback.
  - Правило: test_after_the_upgrade_every_account_is_unknown; test_the_upgrade_changes_no_existing_value; test_no_phone_write_outside_the_writer_in_the_live_tree; test_a_foreign_write_is_refused
  - Место: tests/test_migrations/test_0023_messenger_account_phone.py:243; tests/test_migrations/test_0023_messenger_account_phone.py:265; tests/test_application/test_phone_single_writer_gate.py:3891; tests/test_application/test_phone_writer_runtime_guard.py:607
  - Остаток: Исполнена ветвь миграции SQLite. Проверки писателя имеют пределы для сырого SQL и драйверного соединения, поэтому не доказывают исключительность всех возможных последующих записей.
  - Тесты: [test_after_the_upgrade_every_account_is_unknown](../../../tests/test_migrations/test_0023_messenger_account_phone.py#L243), [test_the_upgrade_changes_no_existing_value](../../../tests/test_migrations/test_0023_messenger_account_phone.py#L265), [test_no_phone_write_outside_the_writer_in_the_live_tree](../../../tests/test_application/test_phone_single_writer_gate.py#L3891), [test_a_foreign_write_is_refused](../../../tests/test_application/test_phone_writer_runtime_guard.py#L607)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-03-PLAN.md#L284-L346)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-05-PLAN.md#0` — `partially-enforced` — `5e0568913249` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L986) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-05-PLAN.md#L39)
  - Поведение: Автоматическая запись не затирает ручной номер последовательно и при вклинивании другой сессии. Запись строится одним условным UPDATE.
  - Проверяется: Последовательная ручная запись остаётся с признаком True и даёт KEPT. Автовход мастера также сохраняет ручную пару. Независимые сессии на файловой SQLite проверяют ручную запись во всех позициях относительно операторов fill_reported_phone, а отрицание чтение-проверка-запись теряет её ровно в позиции 2. Счётчик успешной ветви видит один Update.
  - Правило: test_a_manual_number_survives_a_later_automatic_write; test_recording_keeps_a_manual_number; test_the_production_writer_keeps_the_manual_number_in_every_position; test_control_read_check_write_loses_the_manual_number_between_read_and_write; test_the_existence_probe_runs_only_after_an_update_that_touched_no_row
  - Место: tests/test_application/test_account_phone_writer.py:131; tests/test_application/test_account_phone_writer.py:251; tests/test_application/test_account_phone_race.py:270; tests/test_application/test_account_phone_race.py:248; tests/test_application/test_account_phone_writer.py:308
  - Остаток: Проверка типов операторов не проверяет дословный состав WHERE, в частности отдельный предикат ложности ручного признака при действующем CHECK. Гонка измерена на SQLite для fill_reported_phone.
  - Тесты: [test_a_manual_number_survives_a_later_automatic_write](../../../tests/test_application/test_account_phone_writer.py#L131), [test_recording_keeps_a_manual_number](../../../tests/test_application/test_account_phone_writer.py#L251), [test_the_production_writer_keeps_the_manual_number_in_every_position](../../../tests/test_application/test_account_phone_race.py#L270), [test_control_read_check_write_loses_the_manual_number_between_read_and_write](../../../tests/test_application/test_account_phone_race.py#L248), [test_the_existence_probe_runs_only_after_an_update_that_touched_no_row](../../../tests/test_application/test_account_phone_writer.py#L308)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-05-PLAN.md#L189-L321)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-06-PLAN.md#0` — `partially-enforced` — `724177f1e8f3` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L988) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-06-PLAN.md#L33)
  - Поведение: Номер и признак нельзя записать вне общего писателя через присваивание, Core UPDATE или сырой SQL.
  - Проверяется: AST-гейт видит подложенное присваивание и литеральный SQL, в app и scripts утверждает отсутствие находок при ненулевом обходе. Матрица защиты при исполнении запускает чужие записи через ORM и Core, требует отказ и прежнюю строку после rollback. Отдельная матрица сырого SQL сверяет для форм число статических находок, включая нулевые.
  - Правило: test_a_planted_phone_write_outside_the_writer_reddens_the_gate; test_no_phone_write_outside_the_writer_in_the_live_tree; test_a_raw_sql_phone_write_in_a_string_constant_is_a_write; test_a_foreign_write_is_refused; test_a_raw_sql_form_has_its_measured_static_verdict
  - Место: tests/test_application/test_phone_single_writer_gate.py:3248; tests/test_application/test_phone_single_writer_gate.py:3891; tests/test_application/test_phone_single_writer_gate.py:4502; tests/test_application/test_phone_writer_runtime_guard.py:607; tests/test_application/test_phone_single_writer_gate.py:4297
  - Остаток: Защита при исполнении имеет измеренные границы для текстового SQL и прямого DBAPI. Статический канал сырого SQL зависит от формы исходника и не заменяет ограничение для всех записей в базе.
  - Тесты: [test_a_planted_phone_write_outside_the_writer_reddens_the_gate](../../../tests/test_application/test_phone_single_writer_gate.py#L3248), [test_no_phone_write_outside_the_writer_in_the_live_tree](../../../tests/test_application/test_phone_single_writer_gate.py#L3891), [test_a_raw_sql_phone_write_in_a_string_constant_is_a_write](../../../tests/test_application/test_phone_single_writer_gate.py#L4502), [test_a_foreign_write_is_refused](../../../tests/test_application/test_phone_writer_runtime_guard.py#L607), [test_a_raw_sql_form_has_its_measured_static_verdict](../../../tests/test_application/test_phone_single_writer_gate.py#L4297)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-06-PLAN.md#L164-L262)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-08-PLAN.md#0` — `partially-enforced` — `c9acb4dbacc1` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L993) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-08-PLAN.md#L37)
  - Поведение: Проверка существования выполняется после нулевого условного UPDATE и лишь выдаёт KEPT или MISSING.
  - Проверяется: Сбор операторов на трёх свежих посевах проверяет WRITTEN с одним Update и KEPT/MISSING с Update перед Select. Отдельный тест MISSING на несуществующем id с валидным номером оставляет посеянную строку прежней, гонка подтверждает отсутствие потери ручного значения.
  - Правило: test_the_existence_probe_runs_only_after_an_update_that_touched_no_row; test_an_automatic_write_to_a_missing_account_is_named_missing; test_the_production_writer_keeps_the_manual_number_in_every_position
  - Место: tests/test_application/test_account_phone_writer.py:308; tests/test_application/test_account_phone_writer.py:292; tests/test_application/test_account_phone_race.py:270
  - Остаток: Список типов и итоги трёх посевов не исследуют выражение exists или точный WHERE UPDATE и не измеряют все возможные пути вызова вне session.execute.
  - Тесты: [test_the_existence_probe_runs_only_after_an_update_that_touched_no_row](../../../tests/test_application/test_account_phone_writer.py#L308), [test_an_automatic_write_to_a_missing_account_is_named_missing](../../../tests/test_application/test_account_phone_writer.py#L292), [test_the_production_writer_keeps_the_manual_number_in_every_position](../../../tests/test_application/test_account_phone_race.py#L270)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-08-PLAN.md#L191-L240)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-14-PLAN.md#1` — `partially-enforced` — `f4260438272c` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1008) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-14-PLAN.md#L38)
  - Поведение: Проверка членства отвергает чужой объект до нормализации, без SQL или flush. Ожидающий вставки член с мусором не сбрасывается.
  - Проверяется: Отдельные проверки подают валидный и мусорный ввод не добавленному объекту и валидный ввод отсоединённому и чужому объектам. Они требуют ValueError, ноль вызовов execute и сохранность соответствующего состояния. На pending-члене с None тест требует UNPARSEABLE, ноль execute и отсутствие id, что обнаруживает ранний flush ожидающей вставки.
  - Правило: test_recording_an_account_never_added_to_the_session_raises; test_recording_an_account_outside_this_session_raises; test_recording_garbage_for_a_pending_member_issues_nothing
  - Место: tests/test_application/test_account_phone_writer.py:344; tests/test_application/test_account_phone_writer.py:372; tests/test_application/test_account_phone_writer.py:417
  - Остаток: В отказной ветви тесты не следят за вызовом normalize_reported и не считают каждый вызов flush. Они закрепляют наблюдаемые отказы и отсутствие раннего сброса для ожидающего члена на None.
  - Тесты: [test_recording_an_account_never_added_to_the_session_raises](../../../tests/test_application/test_account_phone_writer.py#L344), [test_recording_an_account_outside_this_session_raises](../../../tests/test_application/test_account_phone_writer.py#L372), [test_recording_garbage_for_a_pending_member_issues_nothing](../../../tests/test_application/test_account_phone_writer.py#L417)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-14-PLAN.md#L200-L307)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-16-PLAN.md#1` — `partially-enforced` — `5efd0067d33f` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1013) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-16-PLAN.md#L41)
  - Поведение: Ручной вход принимает каждый образец метаданных четырёх типов аккаунта, сохраняя правило О-7 (а), при котором остаток Германии и Израиля не становится нормой.
  - Проверяется: Сторож для регионов и типов из ACCOUNT_NUMBER_TYPES сравнивает результат normalize_manual с E.164 для каждого международного образца и требует минимум 800 образцов. Правило пункта 5 заново считает остаток и сверяет документированные причины и регионы, включая DE и IL.
  - Правило: test_every_account_type_example_number_of_the_metadata_is_accepted_by_hand; test_the_manual_path_names_its_extra_digit_boundary_with_its_measurement
  - Место: tests/test_services/test_phone.py:1155; tests/test_services/test_phone.py:1042
  - Остаток: Утверждения не сравнивают множество принятых тестовых строк с полным остатком перебора и не доказывают отсутствие любой мыслимой альтернативной реализации О-7 (б). Сторож образцов не обобщает результат на все настоящие номера.
  - Тесты: [test_every_account_type_example_number_of_the_metadata_is_accepted_by_hand](../../../tests/test_services/test_phone.py#L1155), [test_the_manual_path_names_its_extra_digit_boundary_with_its_measurement](../../../tests/test_services/test_phone.py#L1042)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-16-PLAN.md#L271-L410)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-19-PLAN.md#1` — `partially-enforced` — `68634b018f7c` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1020) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-19-PLAN.md#L38)
  - Поведение: Проверка членства сохраняет приоритет перед нормализацией и не вызывает SQL или flush. Отдельная линия после flush сообщает отсутствие id.
  - Проверяется: Тесты с валидным и мусорным входом для не добавленного объекта требуют первого ValueError и нулевого execute, отдельные строки покрывают detached и foreign. Сторож ожидающей строки на None выявляет ранний сброс по отсутствию id. Подменённый flush во второй линии даёт новый текст вместо ошибки членства и ноль операторов.
  - Правило: test_recording_an_account_never_added_to_the_session_raises; test_recording_an_account_outside_this_session_raises; test_recording_garbage_for_a_pending_member_issues_nothing; test_each_refusal_of_the_recorder_names_its_own_cause
  - Место: tests/test_application/test_account_phone_writer.py:344; tests/test_application/test_account_phone_writer.py:372; tests/test_application/test_account_phone_writer.py:417; tests/test_application/test_account_phone_writer.py:444
  - Остаток: Для чужого объекта порядок вызова самого нормализатора и отсутствие любого вызова flush напрямую не перехватываются. Тест второй линии подменяет flush и судит итог ошибки, а не последовательность функций.
  - Тесты: [test_recording_an_account_never_added_to_the_session_raises](../../../tests/test_application/test_account_phone_writer.py#L344), [test_recording_an_account_outside_this_session_raises](../../../tests/test_application/test_account_phone_writer.py#L372), [test_recording_garbage_for_a_pending_member_issues_nothing](../../../tests/test_application/test_account_phone_writer.py#L417), [test_each_refusal_of_the_recorder_names_its_own_cause](../../../tests/test_application/test_account_phone_writer.py#L444)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-19-PLAN.md#L208-L248)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-51-PLAN.md#3` — `partially-enforced` — `8718540ae8b4` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1133) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-51-PLAN.md#L56)
  - Поведение: Условная запись автоисточника, порядок его запросов и совместная очистка номера с флагом.
  - Проверяется: Проверка типов операторов требует Update на WRITTEN и Update затем Select на KEPT и MISSING. Гонка проверяет сохранность ручного номера в каждой измеренной позиции. Очистка после ручной записи даёт пару неизвестного номера и снова разрешает дозаполнение.
  - Правило: test_the_existence_probe_runs_only_after_an_update_that_touched_no_row; test_the_production_writer_keeps_the_manual_number_in_every_position; test_clearing_returns_the_unknown_state_and_reopens_automatic_sources
  - Место: tests/test_application/test_account_phone_writer.py:308; tests/test_application/test_account_phone_race.py:270; tests/test_application/test_account_phone_writer.py:160
  - Остаток: В проверке очистки не измеряется точное число операторов очистки. Утверждение о числе относится непосредственно к автоисточнику.
  - Тесты: [test_the_existence_probe_runs_only_after_an_update_that_touched_no_row](../../../tests/test_application/test_account_phone_writer.py#L308), [test_the_production_writer_keeps_the_manual_number_in_every_position](../../../tests/test_application/test_account_phone_race.py#L270), [test_clearing_returns_the_unknown_state_and_reopens_automatic_sources](../../../tests/test_application/test_account_phone_writer.py#L160)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-51-PLAN.md#L296-L331)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-58-PLAN.md#0` — `partially-enforced` — `7b4219373cc0` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1152) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-58-PLAN.md#L39)
  - Поведение: Обычные записи об аккаунте проходят защиту, а разрешение на колонки номера сосредоточено у писателя.
  - Проверяется: Набор законных путей проверяет создание без номера, status через присваивание, сессию, соединение и bulk mappings, удаление через сессию и соединение. Реестр и обход writer_scope подтверждают заявленную статическую границу.
  - Правило: test_a_legitimate_write_passes; test_the_runtime_guard_is_entered_only_by_the_writer; test_the_exception_registry_names_only_the_writer_module
  - Место: tests/test_application/test_phone_writer_runtime_guard.py:837; tests/test_application/test_phone_single_writer_gate.py:9242; tests/test_application/test_phone_single_writer_gate.py:9113
  - Остаток: Законные операции проверены на перечисленных путях, а другие способы выдачи разрешения вне распознаваемых форм статического сканера не проверены на исполнении.
  - Тесты: [test_a_legitimate_write_passes](../../../tests/test_application/test_phone_writer_runtime_guard.py#L837), [test_the_runtime_guard_is_entered_only_by_the_writer](../../../tests/test_application/test_phone_single_writer_gate.py#L9242), [test_the_exception_registry_names_only_the_writer_module](../../../tests/test_application/test_phone_single_writer_gate.py#L9113)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-58-PLAN.md#L256-L322)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-58-PLAN.md#2` — `partially-enforced` — `ab2e8f44aa4f` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1154) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-58-PLAN.md#L43)
  - Поведение: Защита распознаёт таблицу по имени, закрыто отказывает несудимой вставке и не сообщает значение номера.
  - Проверяется: Два параметра лёгкой таблицы проверяют отказ и сохранность строки для иного объекта с тем же именем. Параметры закрытого отказа подтверждают отсутствие новой строки для двух типов несудимой вставки. FOREIGN_WRITES отдельно проверяет отсутствие номера в исключении.
  - Правило: test_a_foreign_write_is_refused; test_a_write_whose_values_cannot_be_judged_is_refused_closed; test_no_number_reaches_a_python_log_call_in_the_live_trees
  - Место: tests/test_application/test_phone_writer_runtime_guard.py:607; tests/test_application/test_phone_writer_runtime_guard.py:1172; tests/test_phone_privacy_gate.py:5336
  - Остаток: Закрытый отказ подтверждён для заданных вставок, но сами закрытые параметры не утверждают текст отказа и журнальный вывод. Журнал курсорного отказа не проверяется событийным перехватом.
  - Тесты: [test_a_foreign_write_is_refused](../../../tests/test_application/test_phone_writer_runtime_guard.py#L607), [test_a_write_whose_values_cannot_be_judged_is_refused_closed](../../../tests/test_application/test_phone_writer_runtime_guard.py#L1172), [test_no_number_reaches_a_python_log_call_in_the_live_trees](../../../tests/test_phone_privacy_gate.py#L5336)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-58-PLAN.md#L256-L322)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-61-PLAN.md#0` — `partially-enforced` — `57d97b167ee1` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1160) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-61-PLAN.md#L41)
  - Поведение: Сравнивать только загруженное значение и сохранять отказы remove и modified.
  - Проверяется: Параметры подтверждают законный merge и равное присваивание без изменения истории, отказ изменённого, истёкшего и нового значения, а также удаление атрибута и flag_modified. Отдельно проверяется закрытый отказ merge поверх истёкшей копии.
  - Правило: test_a_legitimate_write_passes; test_a_foreign_write_is_refused; test_a_write_whose_values_cannot_be_judged_is_refused_closed
  - Место: tests/test_application/test_phone_writer_runtime_guard.py:837; tests/test_application/test_phone_writer_runtime_guard.py:607; tests/test_application/test_phone_writer_runtime_guard.py:1172
  - Остаток: Тесты проверяют наблюдаемые отказы, но не флаг active_history у слушателя и отсутствие дополнительного SELECT при любом незагруженном значении.
  - Тесты: [test_a_legitimate_write_passes](../../../tests/test_application/test_phone_writer_runtime_guard.py#L837), [test_a_foreign_write_is_refused](../../../tests/test_application/test_phone_writer_runtime_guard.py#L607), [test_a_write_whose_values_cannot_be_judged_is_refused_closed](../../../tests/test_application/test_phone_writer_runtime_guard.py#L1172)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-61-PLAN.md#L173-L197)

- `.planning/phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-61-PLAN.md#1` — `partially-enforced` — `005143ee1df2` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1161) · [План](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-61-PLAN.md#L43)
  - Поведение: Писатель не выполняет ранний flush чужих изменений и сохраняет измеряемый порядок операторов.
  - Проверяется: Тест подготавливает чужое отложенное изменение и подтверждает отказ коммита после fill_reported_phone и сохранность обеих строк после отката. Правила гонки и трассы проверяют позиции await и порядок Update с условной пробой.
  - Правило: test_a_foreign_pending_change_is_not_flushed_under_the_writer_scope; test_the_production_writer_keeps_the_manual_number_in_every_position; test_the_existence_probe_runs_only_after_an_update_that_touched_no_row
  - Место: tests/test_application/test_phone_writer_runtime_guard.py:1356; tests/test_application/test_account_phone_race.py:270; tests/test_application/test_account_phone_writer.py:308
  - Остаток: Для set_manual_phone нет парного опыта с чужим изменением. Отсутствие явного await session.flush и точный порядок в ручной ветви этими тестами не проверяются.
  - Тесты: [test_a_foreign_pending_change_is_not_flushed_under_the_writer_scope](../../../tests/test_application/test_phone_writer_runtime_guard.py#L1356), [test_the_production_writer_keeps_the_manual_number_in_every_position](../../../tests/test_application/test_account_phone_race.py#L270), [test_the_existence_probe_runs_only_after_an_update_that_touched_no_row](../../../tests/test_application/test_account_phone_writer.py#L308)
  - [Контекст исходного плана](../../milestones/v2.2-phases/16-hranenie-nomera-normalizatsiya-i-edinyy-pisatel/16-61-PLAN.md#L237-L259)

- `.planning/phases/18-ruchnaya-pravka-nomera/18-02-PLAN.md#0` — `partially-enforced` — `18735ae9e135` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1193) · [План](../../milestones/v2.2-phases/18-ruchnaya-pravka-nomera/18-02-PLAN.md#L100)
  - Поведение: Ручной маршрут изменяет колонки только через писателя, включая запрет обхода через ORM и сырой DML.
  - Проверяется: Успешный POST проверяет состояние пары колонок. FOREIGN_WRITES утверждает отказы присваивания и ORM-операторов. Статический обход проверяет живое дерево и антивакуум; таблицы литералов и границ дают находки, включая INSERT OR REPLACE и прямой драйверный вызов для измеренных форм.
  - Правило: test_a_valid_number_is_saved_and_the_redirect_carries_only_the_outcome_code; test_a_foreign_write_is_refused; test_no_phone_write_outside_the_writer_in_the_live_tree; test_a_literal_write_form_is_a_write; test_a_raw_sql_form_has_its_measured_static_verdict
  - Место: tests/test_pages/test_account_phone_form.py:188; tests/test_application/test_phone_writer_runtime_guard.py:607; tests/test_application/test_phone_single_writer_gate.py:3891; tests/test_application/test_phone_single_writer_gate.py:8302; tests/test_application/test_phone_single_writer_gate.py:4297
  - Остаток: Проверка успеха не утверждает вызов set_manual_phone непосредственно. Runtime-таблица не доказывает общий отказ для текстового SQL, DML внутри CTE и прямого драйвера; статические правила ограничены корпусом.
  - Тесты: [test_a_valid_number_is_saved_and_the_redirect_carries_only_the_outcome_code](../../../tests/test_pages/test_account_phone_form.py#L188), [test_a_foreign_write_is_refused](../../../tests/test_application/test_phone_writer_runtime_guard.py#L607), [test_no_phone_write_outside_the_writer_in_the_live_tree](../../../tests/test_application/test_phone_single_writer_gate.py#L3891), [test_a_literal_write_form_is_a_write](../../../tests/test_application/test_phone_single_writer_gate.py#L8302), [test_a_raw_sql_form_has_its_measured_static_verdict](../../../tests/test_application/test_phone_single_writer_gate.py#L4297)
  - [Контекст исходного плана](../../milestones/v2.2-phases/18-ruchnaya-pravka-nomera/18-02-PLAN.md#L364-L463)

- `.planning/phases/18-ruchnaya-pravka-nomera/18-02-PLAN.md#5` — `partially-enforced` — `15c242a3f373` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1198) · [План](../../milestones/v2.2-phases/18-ruchnaya-pravka-nomera/18-02-PLAN.md#L110)
  - Поведение: Редактирование принимает существующий дубликат и неизменённый автономер на том же аккаунте в пределах штатной формы.
  - Проверяется: Дубликат даёт успешный адрес и две подписи двойников. Сохранение неизменённого автоматического номера меняет флаг у прежнего ID. Форма проходит простой POST, а писатель оставляет пару в ожидаемом состоянии.
  - Правило: test_the_same_number_on_two_accounts_makes_them_twins_without_a_refusal; test_saving_an_automatic_number_unchanged_makes_it_manual; test_a_valid_number_is_saved_and_the_redirect_carries_only_the_outcome_code
  - Место: tests/test_pages/test_account_phone_form.py:628; tests/test_pages/test_account_phone_form.py:647; tests/test_pages/test_account_phone_form.py:188
  - Остаток: Успешный результат исключает обязательное SMS для проверенного пути. Тесты не проверяют отсутствие JS-маски, вспомогательного SMS или сравнения в обработчике и не измеряют DELETE с повторной вставкой.
  - Тесты: [test_the_same_number_on_two_accounts_makes_them_twins_without_a_refusal](../../../tests/test_pages/test_account_phone_form.py#L628), [test_saving_an_automatic_number_unchanged_makes_it_manual](../../../tests/test_pages/test_account_phone_form.py#L647), [test_a_valid_number_is_saved_and_the_redirect_carries_only_the_outcome_code](../../../tests/test_pages/test_account_phone_form.py#L188)
  - [Контекст исходного плана](../../milestones/v2.2-phases/18-ruchnaya-pravka-nomera/18-02-PLAN.md#L490-L551)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-01-PLAN.md#0` — `partially-enforced` — `a403972fc7ce` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1201) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-01-PLAN.md#L54)
  - Поведение: Сохранение номера TG через единственный писатель, включая защиту от обхода через ORM и SQL.
  - Проверяется: QR и 2FA перечитывают новый аккаунт с номером и false для ручного флага. Статический обход app и scripts отвергает распознанные записи вне модуля и проверяет непустоту. Замеры формы SQL из параметра и границ защиты фиксируют пределы правила.
  - Правило: test_a_qr_scan_gives_the_new_account_its_number_without_a_second_connection; test_a_right_password_gives_the_new_account_its_number; test_no_phone_write_outside_the_writer_in_the_live_tree
  - Место: tests/test_routes/test_tg_user_auth.py:486; tests/test_routes/test_tg_user_auth.py:580; tests/test_application/test_phone_single_writer_gate.py:3891
  - Остаток: Сырой DBAPI с текстом из параметра не покрыт. Граница на исполнении также включает непросматриваемый текст SQL и некоторые формы с регистром имени таблицы. Трасеры не наблюдают прямой вызов record_reported_phone.
  - Тесты: [test_a_qr_scan_gives_the_new_account_its_number_without_a_second_connection](../../../tests/test_routes/test_tg_user_auth.py#L486), [test_a_right_password_gives_the_new_account_its_number](../../../tests/test_routes/test_tg_user_auth.py#L580), [test_no_phone_write_outside_the_writer_in_the_live_tree](../../../tests/test_application/test_phone_single_writer_gate.py#L3891)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-01-PLAN.md#L245-L250)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-03-PLAN.md#0` — `partially-enforced` — `6bc707462319` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1209) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-03-PLAN.md#L41)
  - Поведение: Поле phone ответа MAX содержит только номер из client.me, без подстановки номера из формы и её источников.
  - Проверяется: Двойник клиента с contact.phone даёт число в connected-ответе. При пустом contact.phone и непустом state.phone тест утверждает null. Отдельно проверено отсутствие поля, если сессии нет.
  - Правило: test_the_own_number_from_client_me_reaches_the_status_answer; test_the_form_number_never_leaks_into_the_status_answer; test_the_no_session_answer_carries_no_phone_field
  - Место: tests/test_worker/test_max_worker.py:310; tests/test_worker/test_max_worker.py:326; tests/test_worker/test_max_worker.py:424
  - Остаток: Запас из state.phone проверен прямо. Источники phone.txt и окружение PHONE не подменены независимо от тестового создания клиента.
  - Тесты: [test_the_own_number_from_client_me_reaches_the_status_answer](../../../tests/test_worker/test_max_worker.py#L310), [test_the_form_number_never_leaks_into_the_status_answer](../../../tests/test_worker/test_max_worker.py#L326), [test_the_no_session_answer_carries_no_phone_field](../../../tests/test_worker/test_max_worker.py#L424)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-03-PLAN.md#L184-L213)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-05-PLAN.md#0` — `partially-enforced` — `ecfa4c6ebec9` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1214) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-05-PLAN.md#L67)
  - Поведение: Захват WA сохраняет номер центральным писателем и исключает альтернативные записи защищённых колонок.
  - Проверяется: WA-трасер перечитывает syncing с номером и false для ручного признака. Статический обход исключает распознанные записи вне писателя. Тест отказа захвата подменяет fill_reported_phone, связывая точку отказа с действующим путём.
  - Правило: test_a_wa_connection_stores_the_number_the_worker_reported; test_a_failing_capture_still_connects_the_account; test_no_phone_write_outside_the_writer_in_the_live_tree
  - Место: tests/test_pages/test_connect_phone_capture.py:74; tests/test_pages/test_connect_phone_capture.py:170; tests/test_application/test_phone_single_writer_gate.py:3891
  - Остаток: Произвольный SQL из параметра через сырой DBAPI указан как граница гейта. Трасер подтверждает итог, а не исключительность всех возможных форм записи на исполнении.
  - Тесты: [test_a_wa_connection_stores_the_number_the_worker_reported](../../../tests/test_pages/test_connect_phone_capture.py#L74), [test_a_failing_capture_still_connects_the_account](../../../tests/test_pages/test_connect_phone_capture.py#L170), [test_no_phone_write_outside_the_writer_in_the_live_tree](../../../tests/test_application/test_phone_single_writer_gate.py#L3891)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-05-PLAN.md#L255-L275)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-06-PLAN.md#2` — `partially-enforced` — `30bbae44b2a9` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1221) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-06-PLAN.md#L52)
  - Поведение: Старт MAX сохраняет нормализованный ввод в credentials, оставляя поля известного номера нетронутыми.
  - Проверяется: Транспорт свободного ввода проверяет новую строку connecting с E.164 в credentials и phone is None. Отказ 422 не создаёт строку. Ограничение модели запрещает сохранить ручной флаг с пустым номером. Статическое правило проверяет распознанные прямые записи.
  - Правило: test_a_free_form_number_starts_the_session_with_the_normalized_value; test_an_invalid_number_answers_422_and_opens_no_qr; test_a_manual_flag_without_a_number_is_refused_on_insert; test_no_phone_write_outside_the_writer_in_the_live_tree
  - Место: tests/test_pages/test_max_connect_transport.py:138; tests/test_pages/test_max_connect_transport.py:303; tests/test_models/test_messenger_account_phone_check.py:71; tests/test_application/test_phone_single_writer_gate.py:3891
  - Остаток: Нет наблюдения за вызовом писателя на старте и за всеми промежуточными записями. Проверка результата новой строки не покрывает все случаи уже существующего аккаунта.
  - Тесты: [test_a_free_form_number_starts_the_session_with_the_normalized_value](../../../tests/test_pages/test_max_connect_transport.py#L138), [test_an_invalid_number_answers_422_and_opens_no_qr](../../../tests/test_pages/test_max_connect_transport.py#L303), [test_a_manual_flag_without_a_number_is_refused_on_insert](../../../tests/test_models/test_messenger_account_phone_check.py#L71), [test_no_phone_write_outside_the_writer_in_the_live_tree](../../../tests/test_application/test_phone_single_writer_gate.py#L3891)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-06-PLAN.md#L223-L237)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-07-PLAN.md#1` — `partially-enforced` — `1ff879cc633f` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1224) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-07-PLAN.md#L56)
  - Поведение: Опрос MAX сохраняет номер через общий писатель и исключает обход записи номера.
  - Проверяется: Трасеры приоритетного и запасного источника проверяют сохранение номера и автоматическое происхождение. Статический тест app/scripts отвергает распознанные альтернативные записи. Замеры таблицы сырых форм и runtime-границ показывают неполноту.
  - Правило: test_entered_a_scanned_b_shows_b; test_max_without_a_reported_number_shows_the_form_number_without_the_manual_mark; test_no_phone_write_outside_the_writer_in_the_live_tree
  - Место: tests/test_pages/test_connect_phone_capture.py:284; tests/test_pages/test_connect_phone_capture.py:373; tests/test_application/test_phone_single_writer_gate.py:3891
  - Остаток: Произвольный сырой DBAPI SQL из параметра и формы за границей статического распознавания не защищены всем набором правил. Итоговое состояние не показывает любой скрытый вызов записи.
  - Тесты: [test_entered_a_scanned_b_shows_b](../../../tests/test_pages/test_connect_phone_capture.py#L284), [test_max_without_a_reported_number_shows_the_form_number_without_the_manual_mark](../../../tests/test_pages/test_connect_phone_capture.py#L373), [test_no_phone_write_outside_the_writer_in_the_live_tree](../../../tests/test_application/test_phone_single_writer_gate.py#L3891)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-07-PLAN.md#L222-L236)

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-01-PLAN.md#0` — `partially-enforced` — `708c7c417b89` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1229) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-01-PLAN.md#L51)
  - Поведение: Дозаполнение вызывает единый писатель и сохраняет автофлаг, включая защиту от прямых записей номера.
  - Проверяется: Трасер читает закоммиченную пару с false. Считающая обёртка в положительном контроле подтверждает вызов fill_reported_phone на каждый аккаунт. Статический обход покрывает распознаваемые записи app и scripts.
  - Правило: test_tracer_a_reported_number_is_written_committed_and_printed_masked; test_dry_run_never_calls_the_writer; test_no_phone_write_outside_the_writer_in_the_live_tree
  - Место: tests/test_scripts/test_backfill_account_phones.py:127; tests/test_scripts/test_backfill_account_phones.py:404; tests/test_application/test_phone_single_writer_gate.py:3891
  - Остаток: Произвольный текст SQL из параметра через сырой DBAPI входит в явно измеренную границу. Трасеры не наблюдают все альтернативные операции записи и промежуточные значения.
  - Тесты: [test_tracer_a_reported_number_is_written_committed_and_printed_masked](../../../tests/test_scripts/test_backfill_account_phones.py#L127), [test_dry_run_never_calls_the_writer](../../../tests/test_scripts/test_backfill_account_phones.py#L404), [test_no_phone_write_outside_the_writer_in_the_live_tree](../../../tests/test_application/test_phone_single_writer_gate.py#L3891)
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-01-PLAN.md#L275-L286)

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-01-PLAN.md#1` — `partially-enforced` — `0e8bcb0cee15` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1230) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-01-PLAN.md#L53)
  - Поведение: Дозаполнение сохраняет служебные поля строки и загружает только нужные колонки, без ORM-сущностей.
  - Проверяется: В шести исходах сравнивается префикс снимка id, type, user_id, status и credentials. Тест выборки удерживает фильтры, но проверяет набор кандидатов, а не структуру SQL или содержимое identity_map.
  - Правило: test_status_unchanged_by_any_outcome; test_selection_skips_manual_and_filled_and_ignores_status
  - Место: tests/test_scripts/test_backfill_account_phones.py:247; tests/test_scripts/test_backfill_account_phones.py:172
  - Остаток: Снимок не включает session_data, last_synced_at и last_sync_result. Отдельного утверждения о проекции колонок или нулевой загрузке ORM-сущностей нет.
  - Тесты: [test_status_unchanged_by_any_outcome](../../../tests/test_scripts/test_backfill_account_phones.py#L247), [test_selection_skips_manual_and_filled_and_ignores_status](../../../tests/test_scripts/test_backfill_account_phones.py#L172)
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-01-PLAN.md#L275-L287)

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-07-PLAN.md#1` — `partially-enforced` — `c4153544d540` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1253) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-07-PLAN.md#L46)
  - Поведение: Предсказание не меняет ни одной колонки и не обращается к обходным формам DML.
  - Проверяется: Снимок до и после совпадает на семи колонках, счётчик писателя пуст. При конкурирующем изменении трасер сохраняет номер второй сессии. Статический обход проверяет распознаваемые записи номера вне модуля писателя.
  - Правило: test_dry_run_writes_nothing_and_predicts; test_dry_run_predicts_kept_and_gone_by_reading; test_no_phone_write_outside_the_writer_in_the_live_tree
  - Место: tests/test_scripts/test_backfill_account_phones.py:475; tests/test_scripts/test_backfill_account_phones.py:432; tests/test_application/test_phone_single_writer_gate.py:3891
  - Остаток: Нет контроля любой DML-команды до отката или изменения колонки вне снимка. Граница статического гейта включает сырой DBAPI с текстом из параметра и касается колонок номера, не любых колонок.
  - Тесты: [test_dry_run_writes_nothing_and_predicts](../../../tests/test_scripts/test_backfill_account_phones.py#L475), [test_dry_run_predicts_kept_and_gone_by_reading](../../../tests/test_scripts/test_backfill_account_phones.py#L432), [test_no_phone_write_outside_the_writer_in_the_live_tree](../../../tests/test_application/test_phone_single_writer_gate.py#L3891)
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-07-PLAN.md#L218-L240)

## Очередь и безопасный режим дозаполнения

- Серьёзность: Высокая
- Последствия: Изменение брокера при пробе занятости может потерять предназначенные к отправке задания. Несогласованное определение работающего воркера и параллельный подъём создают конкуренцию за рабочие контейнеры.
- Обоснование: Ставится рядом с сохранностью данных из-за риска потери отправок. Исходные планы различают чтение состояний, очередь Telegram и подъём одного временного воркера.

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-02-PLAN.md#1` — `partially-enforced` — `a7c5d035fac2` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1234) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-02-PLAN.md#L49)
  - Поведение: Работающий WA/MAX определяется Docker running, адрес из Redis не заменяет проверку состояния.
  - Проверяется: Во входе есть running, exited, restarting и отсутствующий контейнер. Только running получает запрос, прочие дают «не запущен». Двойник Redis при сборке проверяет отсутствие обращения и использование только длины очереди через внедрённый callback.
  - Правило: test_default_polls_only_running_workers; test_build_sources_wires_the_real_sources
  - Место: tests/test_scripts/test_backfill_account_phones.py:826; tests/test_scripts/test_backfill_account_phones.py:2343
  - Остаток: Нет сценария, где устойчивый Redis-ключ адреса специально противопоставлен остановленному Docker-контейнеру при опросе с реальной сборкой источников.
  - Тесты: [test_default_polls_only_running_workers](../../../tests/test_scripts/test_backfill_account_phones.py#L826), [test_build_sources_wires_the_real_sources](../../../tests/test_scripts/test_backfill_account_phones.py#L2343)
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-02-PLAN.md#L228-L237)

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-03-PLAN.md#2` — `partially-enforced` — `723ff3e728c3` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1239) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-03-PLAN.md#L51)
  - Поведение: Внутри одного прогона опросы поднятых воркеров последовательны, одновременно работает не более одного поднятого скриптом контейнера.
  - Проверяется: Два остановленных WA на пустых очередях дают строгий start/wait/ask/stop первого до старта второго. При непустой очереди или отказе stop тесты на одном аккаунте оставляют контейнер. В коде run продолжает цикл после такой заметки.
  - Правило: test_wake_one_container_at_a_time
  - Место: tests/test_scripts/test_backfill_account_phones.py:1286
  - Остаток: Нет сценария двух кандидатов после оставленного контейнера либо отдельной матрицы последовательности смешанных WA/MAX. Штатный журнал доказывает очерёдность действий, но код может начать следующий подъём после оставления предыдущего по D-16.
  - Тесты: [test_wake_one_container_at_a_time](../../../tests/test_scripts/test_backfill_account_phones.py#L1286)
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-03-PLAN.md#L233-L242)

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-05-PLAN.md#2` — `partially-enforced` — `89a61bdbdb2f` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1247) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-05-PLAN.md#L50)
  - Поведение: Проба занятости использует только чтение списка telegram и команды inspect, сохраняя состояние брокера.
  - Проверяется: Сообщение сформировано на memory-транспорте и передано через двойник, который поддерживает только lrange. Положительные и отрицательные исходы наблюдают ровно вызовы telegram 0 -1. Двойник инспектора считает active_queues, active, reserved.
  - Правило: test_busy_probe_reads_a_real_kombu_message_from_the_telegram_list; test_busy_probe_reads_worker_queues_once_per_run
  - Место: tests/test_scripts/test_backfill_account_phones.py:2071; tests/test_scripts/test_backfill_account_phones.py:2107
  - Остаток: Тесты не проверяют сохранность очереди настоящего брокера и не перехватывают произвольный отдельно созданный клиент. На ветках fail-closed отказ неизвестной операции мог бы схлопнуться в тот же None.
  - Тесты: [test_busy_probe_reads_a_real_kombu_message_from_the_telegram_list](../../../tests/test_scripts/test_backfill_account_phones.py#L2071), [test_busy_probe_reads_worker_queues_once_per_run](../../../tests/test_scripts/test_backfill_account_phones.py#L2107)
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-05-PLAN.md#L222-L229)

- `.planning/phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-06-PLAN.md#0` — `partially-enforced` — `e37d1aa3bc09` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1248) · [План](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-06-PLAN.md#L52)
  - Поведение: По умолчанию CLI пишет, просмотр включается флагом, --apply отсутствует, справка и рецепты явно предупреждают о записи.
  - Проверяется: amain без переключателя режима сохраняет номер и печатает баннер записи. В обоих описаниях рецептов есть WRITES by default, справка содержит ПИШЕТ и --dry-run. Таблица недопустимых аргументов проверяет другие значения.
  - Правило: test_tracer_amain_parses_runs_and_exits_zero; test_recipes_say_they_write_by_default; test_script_help_runs_and_says_it_writes
  - Место: tests/test_scripts/test_backfill_account_phones.py:2139; tests/test_scripts/test_backfill_account_phones.py:2184; tests/test_scripts/test_backfill_account_phones.py:2202
  - Остаток: Тест не пробует --apply и не требует его отсутствия в списке параметров. Текст справки проверяется наличием фрагментов, отдельно его полнота не утверждается.
  - Тесты: [test_tracer_amain_parses_runs_and_exits_zero](../../../tests/test_scripts/test_backfill_account_phones.py#L2139), [test_recipes_say_they_write_by_default](../../../tests/test_scripts/test_backfill_account_phones.py#L2184), [test_script_help_runs_and_says_it_writes](../../../tests/test_scripts/test_backfill_account_phones.py#L2202)
  - [Контекст исходного плана](../../milestones/v2.2-phases/20-dozapolnenie-nomerov-suschestvuyuschih-akkauntov/20-06-PLAN.md#L245-L258)

## Вычисление момента отправки и исправление зоны

- Серьёзность: Высокая
- Последствия: Повреждённые значения могут скрыть инфраструктурную ошибку, а сохранение без объяснения заменённой зоны меняет ожидаемое время отправки.
- Обоснование: Следует за риском утраты задания: расписание можно исправить, но пропущенный момент запуска уже не вернуть. Планы 15-08/16/23 описывают разные ветви восстановления.

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-01-PLAN.md#0` — `partially-enforced` — `22ab23a6c026` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L765) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-01-PLAN.md#L52)
  - Поведение: Негодные значения при правке расписания в редакторе тихо отбрасываются без ошибки поля на обоих транспортах.
  - Проверяется: Обычный POST с негодным временем утверждает пустой times_of_day и выключенное расписание, но принимает любой код ниже 500. Тест htmx-правки утверждает успешный фрагмент на годном вводе.
  - Правило: test_malformed_time_on_update_does_not_crash; test_schedule_edit_over_htmx_swaps_only_its_card
  - Место: tests/test_pages/test_editor_schedules.py:1243; tests/test_pages/test_editor_schedules.py:390
  - Остаток: Нет прямой проверки отсутствия ошибки поля и тихого отбрасывания всех перечисленных некорректных значений при правке на обоих транспортах.
  - Тесты: [test_malformed_time_on_update_does_not_crash](../../../tests/test_pages/test_editor_schedules.py#L1243), [test_schedule_edit_over_htmx_swaps_only_its_card](../../../tests/test_pages/test_editor_schedules.py#L390)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-01-PLAN.md#L296-L326)

- `.planning/phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-08-PLAN.md#0` — `partially-enforced` — `2bb8225c5ed9` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L905) · [План](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-08-PLAN.md#L56)
  - Поведение: next_run_or_none перехватывает только ошибки испорченных значений из закрытого набора пяти типов. Инфраструктурные и программные ошибки проходят наверх.
  - Проверяется: AST запрещает голый except и базовые Exception/BaseException в теле schedule_rules, требует у помощника имя общего кортежа и пять небазовых элементов в нём. Параметризация испорченных значений проверяет None у помощника. Она принимает оба способа отказа вычислителя и не сверяет фактические типы ошибок поимённо.
  - Правило: test_no_blanket_catch_in_the_schedule_rules_body; test_the_helper_catches_exactly_the_declared_list_by_name; test_the_declared_list_holds_exactly_the_measured_names; test_the_calculator_reports_unrunnability_two_ways_and_the_helper_one
  - Место: tests/test_services/test_schedule_rules_gate.py:174; tests/test_services/test_schedule_rules_gate.py:184; tests/test_services/test_schedule_rules_gate.py:197; tests/test_schedules_out_of_domain_resume.py:486
  - Остаток: Замена одного небазового исключения на другое при длине пять проходит статическую проверку списка. Нет проверки распространения исключения СУБД, сети или произвольной ошибки помощника исполнением.
  - Тесты: [test_no_blanket_catch_in_the_schedule_rules_body](../../../tests/test_services/test_schedule_rules_gate.py#L174), [test_the_helper_catches_exactly_the_declared_list_by_name](../../../tests/test_services/test_schedule_rules_gate.py#L184), [test_the_declared_list_holds_exactly_the_measured_names](../../../tests/test_services/test_schedule_rules_gate.py#L197), [test_the_calculator_reports_unrunnability_two_ways_and_the_helper_one](../../../tests/test_schedules_out_of_domain_resume.py#L486)
  - [Контекст исходного плана](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-08-PLAN.md#L273-L309)

- `.planning/phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-08-PLAN.md#1` — `partially-enforced` — `d88c286d6ce0` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L906) · [План](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-08-PLAN.md#L58)
  - Поведение: compute_next_run_at сохраняет отличие отсутствия момента от ошибки данных, без перехвата внутри вычислителя или скрытия ошибки от планировщика.
  - Проверяется: Вычислитель даёт None отдельно на пустом списке дней и пустом списке времени. Замер шести испорченных форм принимает и RAISED, и None на каждой, проверяя единый None только у помощника. Собираемый characterisation сверяет отпечаток тела compute_next_run_at и замечает вставку try при неизменном эталоне.
  - Правило: test_empty_days_returns_none; test_empty_times_returns_none; test_the_calculator_reports_unrunnability_two_ways_and_the_helper_one; test_the_next_run_calculator_source_is_unchanged
  - Место: tests/test_services/test_schedule_service.py:50; tests/test_services/test_schedule_service.py:62; tests/test_schedules_out_of_domain_resume.py:486; tests/test_pages/test_schedule_invariants.py:174
  - Остаток: Слепок можно обновить при ремонте. Исполняемая проверка не требует конкретной испорченной форме сохранить исключение и не проверяет различение этих исходов внутри планировщика.
  - Тесты: [test_empty_days_returns_none](../../../tests/test_services/test_schedule_service.py#L50), [test_empty_times_returns_none](../../../tests/test_services/test_schedule_service.py#L62), [test_the_calculator_reports_unrunnability_two_ways_and_the_helper_one](../../../tests/test_schedules_out_of_domain_resume.py#L486), [test_the_next_run_calculator_source_is_unchanged](../../../tests/test_pages/test_schedule_invariants.py#L174)
  - [Контекст исходного плана](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-08-PLAN.md#L273-L309)

- `.planning/phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-16-PLAN.md#0` — `partially-enforced` — `5abbaaea058e` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L936) · [План](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-16-PLAN.md#L36)
  - Поведение: При неисполнимом полном расписании создание и редактор используют существующий код SCHEDULE_VALUES_OUT_OF_DOMAIN для пути восстановления.
  - Проверяется: Тесты шести форм сверяют адрес отказа с кодом из notices на 302 создания и правки. HTMX-редактор сверяет тот же HX-Location и пустое тело на days-str-1. Гейт notice требует, чтобы замеченные записи ссылались на реестр, и отвергает неиспользуемые коды.
  - Правило: test_malformed_stored_form_on_the_second_line_lands_one_outcome; test_malformed_stored_days_str_refusal_over_htmx_is_a_location_with_the_notice; test_create_on_the_second_line_never_answers_500; test_every_written_notice_code_is_registered; test_no_registered_notice_code_is_orphaned
  - Место: tests/test_pages/test_editor_schedules.py:4607; tests/test_pages/test_editor_schedules.py:4726; tests/test_pages/test_editor_schedules.py:4886; tests/test_pages/test_notices_channel.py:401; tests/test_pages/test_notices_channel.py:419
  - Остаток: Проверки ответа используют значение текущей константы. Они не фиксируют историческое значение кода независимо и не проверяют отсутствие дополнительного кода именно у ветки создания или обновления.
  - Тесты: [test_malformed_stored_form_on_the_second_line_lands_one_outcome](../../../tests/test_pages/test_editor_schedules.py#L4607), [test_malformed_stored_days_str_refusal_over_htmx_is_a_location_with_the_notice](../../../tests/test_pages/test_editor_schedules.py#L4726), [test_create_on_the_second_line_never_answers_500](../../../tests/test_pages/test_editor_schedules.py#L4886), [test_every_written_notice_code_is_registered](../../../tests/test_pages/test_notices_channel.py#L401), [test_no_registered_notice_code_is_orphaned](../../../tests/test_pages/test_notices_channel.py#L419)
  - [Контекст исходного плана](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-16-PLAN.md#L128-L145)

- `.planning/phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-16-PLAN.md#1` — `partially-enforced` — `b5e9c61ca830` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L937) · [План](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-16-PLAN.md#L38)
  - Поведение: Создание и обновление вызывают next_run_or_none вместо прямого вызова, вычислитель не меняется и отказ не достигается общим перехватом Exception.
  - Проверяется: AST проверяет вызов помощника в каждом из двух обработчиков и ноль прямых вызовов вычислителя в schedules.py. Слепок с маркером characterisation сверяет исходник функции. Правило schedule_rules запрещает голый и базовый перехват именно в модуле помощника.
  - Правило: test_malformed_stored_values_are_asked_through_the_helper_in_the_editor_save; test_the_next_run_calculator_source_is_unchanged; test_no_blanket_catch_in_the_schedule_rules_body
  - Место: tests/test_pages/test_editor_schedules.py:4925; tests/test_pages/test_schedule_invariants.py:174; tests/test_services/test_schedule_rules_gate.py:174
  - Остаток: Слепок фиксирует текущее тело и обновляется при починке. Проверка перехвата не распространяется на новые except Exception внутри обработчиков schedules.py, даже если вызов помощника остаётся на месте.
  - Тесты: [test_malformed_stored_values_are_asked_through_the_helper_in_the_editor_save](../../../tests/test_pages/test_editor_schedules.py#L4925), [test_the_next_run_calculator_source_is_unchanged](../../../tests/test_pages/test_schedule_invariants.py#L174), [test_no_blanket_catch_in_the_schedule_rules_body](../../../tests/test_services/test_schedule_rules_gate.py#L174)
  - [Контекст исходного плана](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-16-PLAN.md#L128-L205)

- `.planning/phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-23-PLAN.md#0` — `partially-enforced` — `389c5aa592db` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L952) · [План](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-23-PLAN.md#L41)
  - Поведение: Предупреждение о замене зоны видно до сохранения на карточке редактора и во фрагменте. Исправление зоны не показывает плашку успеха и не вводит код уведомления.
  - Проверяется: GET развёрнутого редактора и фрагмент тумблера с испорченной зоной содержат подсказку, а на распознанной зоне оба пути её исключают. После обычного POST проверяются 302 без notice в Location, обновлённая зона и отсутствие прежней подсказки. Проверки notice сверяют записываемые коды с реестром и число обнаруженных мест записи по слоям.
  - Правило: test_unrecognised_zone_hint_on_the_editor_page_names_the_fallback_zone; test_unrecognised_zone_hint_on_the_card_fragment; test_recognised_zone_card_carries_no_hint_on_either_path; test_unrecognised_zone_hint_is_gone_after_the_save_and_no_notice_is_shown; test_every_written_notice_code_is_registered; test_the_number_of_notice_writers_is_the_declared_one
  - Место: tests/test_pages/test_editor_schedules.py:5148; tests/test_pages/test_editor_schedules.py:5174; tests/test_pages/test_editor_schedules.py:5209; tests/test_pages/test_editor_schedules.py:5240; tests/test_pages/test_notices_channel.py:401; tests/test_pages/test_notices_channel.py:438
  - Остаток: Тест после сохранения не проверяет в отрисованном ответе произвольную отдельную плашку успеха и не смотрит HTMX-сохранение под тем же углом. Тесты notice не закрепляют набор кодов именно для 15-23.
  - Тесты: [test_unrecognised_zone_hint_on_the_editor_page_names_the_fallback_zone](../../../tests/test_pages/test_editor_schedules.py#L5148), [test_unrecognised_zone_hint_on_the_card_fragment](../../../tests/test_pages/test_editor_schedules.py#L5174), [test_recognised_zone_card_carries_no_hint_on_either_path](../../../tests/test_pages/test_editor_schedules.py#L5209), [test_unrecognised_zone_hint_is_gone_after_the_save_and_no_notice_is_shown](../../../tests/test_pages/test_editor_schedules.py#L5240), [test_every_written_notice_code_is_registered](../../../tests/test_pages/test_notices_channel.py#L401), [test_the_number_of_notice_writers_is_the_declared_one](../../../tests/test_pages/test_notices_channel.py#L438)
  - [Контекст исходного плана](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-23-PLAN.md#L123-L166)

## Готовность воркеров, синхронизация и развёртывание

- Серьёзность: Средняя
- Последствия: Блокирующее ожидание, неверная последовательность запуска или сбой необязательного захвата номера могут оставить пользователя без соединения, синхронизации или доступного сервиса.
- Обоснование: После целостности данных идут сбои, для которых в исходных планах есть повтор, перезапуск, перезапуск по простою или повторный выкат. Полномочия Docker рассмотрены выше.

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-16-PLAN.md#2` — `partially-enforced` — `b3196ba29e14` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L813) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-16-PLAN.md#L50)
  - Поведение: Повтор синхронизации передаёт работу мосту и Celery и сохраняет syncing независимо от транспорта ответа.
  - Проверяется: Парный тест сеет два аккаунта sync_failed и для htmx проверяет переход, мост, заявку Celery и сохранённый syncing. Тест WA и MAX на обычном POST проверяет мост, точную заявку Celery и syncing, а без воркера доказывает постановку заявки с restart_sync.
  - Правило: test_retry_sync_over_htmx_lands_by_a_location_header; test_retrying_a_sync_does_not_touch_docker; test_a_retry_with_no_worker_still_hands_the_sync_to_the_queue
  - Место: tests/test_routes/test_wa_sync_status.py:217; tests/test_pages/test_connect_workers_via_celery.py:572; tests/test_pages/test_connect_workers_via_celery.py:596
  - Остаток: Путь без готового воркера проверен обычным POST. Нет соответствующей пары htmx для отказа доступа к воркеру или отказа публикации в очередь.
  - Тесты: [test_retry_sync_over_htmx_lands_by_a_location_header](../../../tests/test_routes/test_wa_sync_status.py#L217), [test_retrying_a_sync_does_not_touch_docker](../../../tests/test_pages/test_connect_workers_via_celery.py#L572), [test_a_retry_with_no_worker_still_hands_the_sync_to_the_queue](../../../tests/test_pages/test_connect_workers_via_celery.py#L596)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-16-PLAN.md#L107-L166)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-17-PLAN.md#2` — `partially-enforced` — `b9462070afe8` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L816) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-17-PLAN.md#L53)
  - Поведение: Синхронизация групп хранит серверную защиту повторного запуска и прежние фоновые пути.
  - Проверяется: Матрица проверяет освобождение заявки на успехе, отказе моста, исключении и конфликте. Повторный htmx POST после каждого исхода снова доходит до мессенджера. Занятая заявка остаётся занятой, а syncing отсекается до занятия.
  - Правило: test_sync_groups_over_htmx_releases_the_claim_on_every_exit; test_sync_groups_over_htmx_busy_claim_is_not_released_by_the_refused_request; test_sync_groups_over_htmx_exits_before_the_claim
  - Место: tests/test_routes/test_sync_groups.py:1080; tests/test_routes/test_sync_groups.py:1154; tests/test_routes/test_sync_groups.py:1194
  - Остаток: Матрица подменяет мост и проверяет страничный путь. Она не устанавливает сохранность всей фоновой обработки Celery.
  - Тесты: [test_sync_groups_over_htmx_releases_the_claim_on_every_exit](../../../tests/test_routes/test_sync_groups.py#L1080), [test_sync_groups_over_htmx_busy_claim_is_not_released_by_the_refused_request](../../../tests/test_routes/test_sync_groups.py#L1154), [test_sync_groups_over_htmx_exits_before_the_claim](../../../tests/test_routes/test_sync_groups.py#L1194)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-17-PLAN.md#L103-L158)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-18-PLAN.md#2` — `partially-enforced` — `33ad1b6666bd` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L819) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-18-PLAN.md#L53)
  - Поведение: Старт MAX сохраняет границу прежней проверки телефона и ошибку пустого значения на обоих транспортах.
  - Проверяется: Пробелы возвращают 422 и прежний текст с эхом на обоих транспортах. Два обычных варианта записи непустого номера приводят к QR на htmx. Поздняя нормализация закреплена отдельным тестом.
  - Правило: test_an_empty_phone_answers_422_with_the_echo_on_both_transports; test_a_free_form_number_starts_the_session_with_the_normalized_value
  - Место: tests/test_pages/test_max_connect_transport.py:172; tests/test_pages/test_max_connect_transport.py:138
  - Остаток: Сохранность прежнего множества допустимых непустых значений не проверена. Тест двух написаний подтверждает лишь эти случаи.
  - Тесты: [test_an_empty_phone_answers_422_with_the_echo_on_both_transports](../../../tests/test_pages/test_max_connect_transport.py#L172), [test_a_free_form_number_starts_the_session_with_the_normalized_value](../../../tests/test_pages/test_max_connect_transport.py#L138)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-18-PLAN.md#L198-L248)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-01-PLAN.md#1` — `partially-enforced` — `7889fbbd2eaa` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1202) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-01-PLAN.md#L56)
  - Поведение: QR и 2FA используют ответ входа, а complete_auth снимает номер с сессией без передачи управления между проверкой и pop.
  - Проверяется: QR проверяет одну фабрику и один connect. 2FA проверяет отсутствие нового connect, оба исключают вызов get_me. Два конкурентных завершения дают одну строку, повтор после снятия возвращает пустоту и номер передаётся вместе с сессией.
  - Правило: test_a_qr_scan_gives_the_new_account_its_number_without_a_second_connection; test_a_right_password_gives_the_new_account_its_number; test_concurrent_completes_yield_one_session_string; test_complete_auth_hands_over_the_number_from_the_same_pop
  - Место: tests/test_routes/test_tg_user_auth.py:486; tests/test_routes/test_tg_user_auth.py:580; tests/test_messengers/test_telegram_user.py:701; tests/test_messengers/test_telegram_user.py:763
  - Остаток: Конкурентные тесты закрепляют результат на своих точках переключения. Отдельной проверки отсутствия любого await в конкретном участке или произвольного иного удалённого запроса нет.
  - Тесты: [test_a_qr_scan_gives_the_new_account_its_number_without_a_second_connection](../../../tests/test_routes/test_tg_user_auth.py#L486), [test_a_right_password_gives_the_new_account_its_number](../../../tests/test_routes/test_tg_user_auth.py#L580), [test_concurrent_completes_yield_one_session_string](../../../tests/test_messengers/test_telegram_user.py#L701), [test_complete_auth_hands_over_the_number_from_the_same_pop](../../../tests/test_messengers/test_telegram_user.py#L763)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-01-PLAN.md#L237-L250)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-01-PLAN.md#4` — `partially-enforced` — `7ff3d98840da` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1205) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-01-PLAN.md#L62)
  - Поведение: Завершение мастера TG без номера при сохранении прежней поверхности маршрутов, форм и уведомлений.
  - Проверяется: Два успешных входа QR и 2FA проверяют отсутствие сырого и показного номера во фрагменте. Статическое правило сравнивает число POST-обработчиков с объявленным, а счётчик 302 измеряет свою вселенную конвертированных POST.
  - Правило: test_a_qr_scan_gives_the_new_account_its_number_without_a_second_connection; test_a_right_password_gives_the_new_account_its_number; test_the_number_of_post_handlers_is_the_declared_one; test_the_number_of_paired_302_assertions_is_the_declared_one
  - Место: tests/test_routes/test_tg_user_auth.py:486; tests/test_routes/test_tg_user_auth.py:580; tests/test_pages/test_htmx_gates.py:1399; tests/test_pages/test_htmx_post_pairs.py:3617
  - Остаток: Мастер проверен по успешным фрагментам. Полное отсутствие новых форм, кодов и маршрутов любой категории из счётчиков POST и 302 не следует.
  - Тесты: [test_a_qr_scan_gives_the_new_account_its_number_without_a_second_connection](../../../tests/test_routes/test_tg_user_auth.py#L486), [test_a_right_password_gives_the_new_account_its_number](../../../tests/test_routes/test_tg_user_auth.py#L580), [test_the_number_of_post_handlers_is_the_declared_one](../../../tests/test_pages/test_htmx_gates.py#L1399), [test_the_number_of_paired_302_assertions_is_the_declared_one](../../../tests/test_pages/test_htmx_post_pairs.py#L3617)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-01-PLAN.md#L245-L275)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-03-PLAN.md#2` — `partially-enforced` — `14a78db54821` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1211) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-03-PLAN.md#L45)
  - Поведение: Захват номера MAX выполняется до сигнала готовности и не срывает готовность при исключении. В строке также есть исторический пин зависимости.
  - Проверяется: Исключение помощника и сбой свойства me оставляют connected, ready_event, ready и null. Успешная ветка проверяет номер после on_start. Действующий тест requirements ожидает более новый maxapi-python 2.5.0.
  - Правило: test_a_failing_capture_does_not_break_the_connection; test_the_own_number_from_client_me_reaches_the_status_answer
  - Место: tests/test_worker/test_max_worker.py:379; tests/test_worker/test_max_worker.py:310
  - Остаток: Тест наблюдает готовность после окончания обработчика, но не порядок относительно момента set(). Пин 2.3.1 не закреплён текущей суитой, зависимость позднее обновлена.
  - Тесты: [test_a_failing_capture_does_not_break_the_connection](../../../tests/test_worker/test_max_worker.py#L379), [test_the_own_number_from_client_me_reaches_the_status_answer](../../../tests/test_worker/test_max_worker.py#L310)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-03-PLAN.md#L184-L190)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-04-PLAN.md#1` — `partially-enforced` — `06decc163596` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1213) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-04-PLAN.md#L43)
  - Поведение: Прежние команды сборки и выката остаются в заданном порядке при добавлении сборки WA.
  - Проверяется: Сухая печать проверяет наличие и порядок WA/MAX build перед маркером остановки, no-cache на жёстком пути, некоторые команды compose и порядок сборок prod-build относительно compose.
  - Правило: test_prod_deploy_builds_the_wa_image_before_any_wa_worker_teardown; test_prod_hard_deploy_rebuilds_the_wa_image_without_cache_before_teardown; test_prod_build_builds_the_wa_image_after_compose_next_to_max; test_prod_deploy_builds_max_image_before_any_dynamic_worker_teardown; test_prod_hard_deploy_rebuilds_max_image_without_cache_before_teardown
  - Место: tests/test_wa_worker_deployment.py:44; tests/test_wa_worker_deployment.py:64; tests/test_wa_worker_deployment.py:76; tests/test_max_worker_deployment.py:35; tests/test_max_worker_deployment.py:41
  - Остаток: Нет утверждения всей прежней последовательности, включая git pull, обе команды удаления воркеров и down/up -d. Сухая печать не запускает команды.
  - Тесты: [test_prod_deploy_builds_the_wa_image_before_any_wa_worker_teardown](../../../tests/test_wa_worker_deployment.py#L44), [test_prod_hard_deploy_rebuilds_the_wa_image_without_cache_before_teardown](../../../tests/test_wa_worker_deployment.py#L64), [test_prod_build_builds_the_wa_image_after_compose_next_to_max](../../../tests/test_wa_worker_deployment.py#L76), [test_prod_deploy_builds_max_image_before_any_dynamic_worker_teardown](../../../tests/test_max_worker_deployment.py#L35), [test_prod_hard_deploy_rebuilds_max_image_without_cache_before_teardown](../../../tests/test_max_worker_deployment.py#L41)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-04-PLAN.md#L229-L254)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-05-PLAN.md#1` — `partially-enforced` — `f33946464f6e` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1215) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-05-PLAN.md#L69)
  - Поведение: Обработчик владеет коммитом, а сбой захвата не отменяет переход WA в syncing.
  - Проверяется: Подменённый писатель бросает, помощник возвращает None и внешняя правка переживает коммит вызывающего. Страничный тест при таком сбое проверяет успешный ответ, syncing, один запуск синхронизации и пустой номер.
  - Правило: test_a_failing_writer_is_swallowed_and_the_outer_transaction_survives; test_a_failing_capture_still_connects_the_account
  - Место: tests/test_application/test_connect_phone.py:124; tests/test_pages/test_connect_phone_capture.py:170
  - Остаток: Тесты ловят утрату изоляции отказа. Отдельного наблюдения за отсутствием вызова commit внутри успешной ветки помощника до коммита обработчика нет.
  - Тесты: [test_a_failing_writer_is_swallowed_and_the_outer_transaction_survives](../../../tests/test_application/test_connect_phone.py#L124), [test_a_failing_capture_still_connects_the_account](../../../tests/test_pages/test_connect_phone_capture.py#L170)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-05-PLAN.md#L255-L275)

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-03-PLAN.md#1` — `partially-enforced` — `1ce07fbb6c8d` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1279) · [План](../22-nadezhnost-oplaty-i-servera/22-03-PLAN.md#L71)
  - Поведение: Задача Celery не ждёт готовности запущенного воркера. Ожидание в web не блокирует цикл событий.
  - Проверяется: При отложенном /health воркера конкурентный /health самого web отвечает в пределах 0,7 с, а страница показывает QR после готовности. Две задачи отдельно проверяют вызов своего подменённого менеджера и возврат адреса, без наблюдения ожидания готовности.
  - Правило: test_waiting_for_a_worker_does_not_block_the_event_loop; test_start_wa_worker_starts_only_its_own_container; test_start_max_worker_starts_only_its_own_container
  - Место: tests/test_pages/test_connect_workers_via_celery.py:260; tests/test_worker_tasks.py:219; tests/test_worker_tasks.py:224
  - Остаток: У задач Celery не проверено отсутствие вызова ожидания или опроса готовности. Неблокирующее ожидание измерено на маршруте подключения WA и общей реализации шва, без отдельного замера MAX.
  - Тесты: [test_waiting_for_a_worker_does_not_block_the_event_loop](../../../tests/test_pages/test_connect_workers_via_celery.py#L260), [test_start_wa_worker_starts_only_its_own_container](../../../tests/test_worker_tasks.py#L219), [test_start_max_worker_starts_only_its_own_container](../../../tests/test_worker_tasks.py#L224)
  - [Контекст исходного плана](../22-nadezhnost-oplaty-i-servera/22-03-PLAN.md#L377-L427)

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-03-PLAN.md#3` — `partially-enforced` — `e73977c5e929` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1281) · [План](../22-nadezhnost-oplaty-i-servera/22-03-PLAN.md#L75)
  - Поведение: Функции ensure для WA и MAX и ленивое получение Docker-адреса продолжают работать для задач Celery и скриптов.
  - Проверяется: Реальная функция ensure WA под подменённым менеджером проверяет устаревший адрес, запуск и ожидание, а при неготовности отдаёт None. Фабрика MAX проверяет экземпляр с ещё пустым _bridge_url, тесты обмена MAX используют явно заданный адрес. В сценариях backfill функции ensure подменены.
  - Правило: test_ensure_wa_container_replaces_stale_cached_endpoint; test_ensure_wa_container_returns_none_when_worker_never_becomes_ready; test_messenger_factory_creates_max
  - Место: tests/test_messengers/test_whatsapp.py:11; tests/test_messengers/test_whatsapp.py:31; tests/test_messengers/test_max.py:478
  - Остаток: Не закреплены вызов ленивой ветви обоими мессенджерами из реальных путей Celery и скрипта и результат работы ensure для MAX.
  - Тесты: [test_ensure_wa_container_replaces_stale_cached_endpoint](../../../tests/test_messengers/test_whatsapp.py#L11), [test_ensure_wa_container_returns_none_when_worker_never_becomes_ready](../../../tests/test_messengers/test_whatsapp.py#L31), [test_messenger_factory_creates_max](../../../tests/test_messengers/test_max.py#L478)
  - [Контекст исходного плана](../22-nadezhnost-oplaty-i-servera/22-03-PLAN.md#L246-L317)

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-04-PLAN.md#2` — `partially-enforced` — `e81c04b57982` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1285) · [План](../22-nadezhnost-oplaty-i-servera/22-04-PLAN.md#L66)
  - Поведение: Удаление аккаунта оставляет остановку воркеру по простою. В перезапуске сверка источника открывает тело, канал читается из аккаунта.
  - Проверяется: Удаление WA и MAX подтверждает отсутствие остановки, шва и публикации, а правила простоя проверяют контур менеджеров и код выхода. AST админки запрещает stop_container. Перезапуск с чужим заголовком даёт 403 без публикации, а форма без полей публикует задачу канала сохранённого аккаунта.
  - Правило: test_deleting_an_account_touches_neither_docker_nor_the_queue; test_both_managers_start_the_worker_with_an_idle_shutdown; test_both_workers_shut_themselves_down_when_idle; test_the_container_api_lives_only_in_the_restart_handler; test_restart_is_refused_for_a_foreign_origin_before_touching_anything; test_restart_starts_the_container_of_the_accounts_own_channel; test_restart_of_a_max_account_goes_to_the_max_manager
  - Место: tests/test_pages/test_account_delete_leaves_the_worker_to_idle.py:55; tests/test_pages/test_account_delete_leaves_the_worker_to_idle.py:100; tests/test_pages/test_account_delete_leaves_the_worker_to_idle.py:129; tests/test_pages/test_admin_panel.py:1093; tests/test_pages/test_admin_panel.py:819; tests/test_pages/test_admin_panel.py:735; tests/test_pages/test_admin_panel.py:761
  - Остаток: Проверка гарда админки ищет сам вызов и не требует его первой инструкцией. Матрица не передаёт поле канала, противоречащее строке аккаунта. Запрет остановки вне проверенных маршрутов web не покрыт глобально.
  - Тесты: [test_deleting_an_account_touches_neither_docker_nor_the_queue](../../../tests/test_pages/test_account_delete_leaves_the_worker_to_idle.py#L55), [test_both_managers_start_the_worker_with_an_idle_shutdown](../../../tests/test_pages/test_account_delete_leaves_the_worker_to_idle.py#L100), [test_both_workers_shut_themselves_down_when_idle](../../../tests/test_pages/test_account_delete_leaves_the_worker_to_idle.py#L129), [test_the_container_api_lives_only_in_the_restart_handler](../../../tests/test_pages/test_admin_panel.py#L1093), [test_restart_is_refused_for_a_foreign_origin_before_touching_anything](../../../tests/test_pages/test_admin_panel.py#L819), [test_restart_starts_the_container_of_the_accounts_own_channel](../../../tests/test_pages/test_admin_panel.py#L735), [test_restart_of_a_max_account_goes_to_the_max_manager](../../../tests/test_pages/test_admin_panel.py#L761)
  - [Контекст исходного плана](../22-nadezhnost-oplaty-i-servera/22-04-PLAN.md#L221-L335)

## Старт сервера и версия статических файлов

- Серьёзность: Средняя
- Последствия: Ошибочный хеш ломает обновление ресурсов у части клиентов, а неотделённая ошибка вычисления может оборвать запуск.
- Обоснование: Восстановление возможно после исправления окружения или отдачи ресурсов. Планы 07-02 и 07-06 сохраняют доступность при одинаковом классе ошибок.

- `.planning/phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-02-PLAN.md#0` — `partially-enforced` — `193e40f00b7a` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L240) · [План](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-02-PLAN.md#L48)
  - Поведение: Версия статики при пустом охвате или неполном чтении не выглядит валидным дайджестом.
  - Проверяется: Пустой каталог, каталог только со шрифтом и отсутствующий корень дают dev. Подмена read_bytes кидает ValueError и требует dev. Файлы в последнем случае не прочитаны ни разу успешно.
  - Правило: test_empty_scope_degrades_to_dev; test_missing_root_degrades_to_dev; test_non_os_error_in_computation_degrades_not_raises
  - Место: tests/test_pages/test_asset_version.py:166; tests/test_pages/test_asset_version.py:179; tests/test_pages/test_asset_version.py:220
  - Остаток: Правило не проигрывает отказ отдельного файла после успешного чтения соседнего и не даёт контроля на пропуск части ожидаемых путей при непустом обходе.
  - Тесты: [test_empty_scope_degrades_to_dev](../../../tests/test_pages/test_asset_version.py#L166), [test_missing_root_degrades_to_dev](../../../tests/test_pages/test_asset_version.py#L179), [test_non_os_error_in_computation_degrades_not_raises](../../../tests/test_pages/test_asset_version.py#L220)
  - [Контекст исходного плана](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-02-PLAN.md#L225-L252)

- `.planning/phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-06-PLAN.md#0` — `partially-enforced` — `1c40f98a56c9` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L256) · [План](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-06-PLAN.md#L52)
  - Поведение: Расчёт не публикует нормальный хеш на пустом или частично потерянном охвате.
  - Проверяется: Временный пустой каталог даёт dev, ValueError из чтения даёт dev, а настоящий набор путей сравнивается с литеральным списком. Последнее доказывает полноту текущего дерева при прогоне.
  - Правило: test_empty_scope_degrades_to_dev; test_non_os_error_in_computation_degrades_not_raises; test_inventory_scope_matches_declared_files
  - Место: tests/test_pages/test_asset_version.py:166; tests/test_pages/test_asset_version.py:220; tests/test_pages/test_asset_version.py:297
  - Остаток: Нет входа с неполным обходом при оставшемся доступном файле и утверждения о значении, которое получает приложение в такой ситуации.
  - Тесты: [test_empty_scope_degrades_to_dev](../../../tests/test_pages/test_asset_version.py#L166), [test_non_os_error_in_computation_degrades_not_raises](../../../tests/test_pages/test_asset_version.py#L220), [test_inventory_scope_matches_declared_files](../../../tests/test_pages/test_asset_version.py#L297)
  - [Контекст исходного плана](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-06-PLAN.md#L265-L322)

- `.planning/phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-06-PLAN.md#2` — `partially-enforced` — `302412380874` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L258) · [План](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-06-PLAN.md#L56)
  - Поведение: Ошибки расчёта версии не срывают запуск сервиса.
  - Проверяется: Чтение с ValueError завершается dev. Имена с surrogate-байтом дают валидный хеш и участвуют в нём при переименовании. В обоих тестах вызван вычислитель с временным корнем.
  - Правило: test_non_os_error_in_computation_degrades_not_raises; test_undecodable_name_in_scope_still_yields_a_version
  - Место: tests/test_pages/test_asset_version.py:220; tests/test_pages/test_asset_version.py:199
  - Остаток: Не проверен старт приложения с отказом ввода-вывода во время импорта и поведение прочих классов исключений, которых буквальный запрет не ограничивает.
  - Тесты: [test_non_os_error_in_computation_degrades_not_raises](../../../tests/test_pages/test_asset_version.py#L220), [test_undecodable_name_in_scope_still_yields_a_version](../../../tests/test_pages/test_asset_version.py#L199)
  - [Контекст исходного плана](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-06-PLAN.md#L270-L322)

## Свойства JSON 422 и конфигурация фрагментов

- Серьёзность: Средняя
- Последствия: Ошибка слоя форм может заменить понятный ответ API или отдать ненужный фрагмент браузеру, лишив пользователя исправляемого ввода.
- Обоснование: Технический сбой восстанавливаем без изменения уже сохранённых данных. Сценарии HTMX и JSON-API стоят на одном уровне, поскольку оба нарушают контракт ответа клиента.

- `.planning/phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-05-PLAN.md#0` — `partially-enforced` — `595c17bc9047` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L251) · [План](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-05-PLAN.md#L52)
  - Поведение: Сохраняются пять правил responseHandling в заданном порядке и исходная шестиключевая конфигурация.
  - Проверяется: Пара тестов сверяет точный порядок пяти кодов и приоритет 422 над общим правилом [45].. Текущее множество ключей включает поздний attributesToSettle, всего их семь.
  - Правило: test_auth_shell_carries_htmx_config; test_main_shell_carries_htmx_config
  - Место: tests/test_pages/test_shell.py:1549; tests/test_pages/test_shell.py:1565
  - Остаток: Исторический потолок ровно в шесть ключей больше не соблюдается действующими тестами. Они защищают текущий семиключевой контракт.
  - Тесты: [test_auth_shell_carries_htmx_config](../../../tests/test_pages/test_shell.py#L1549), [test_main_shell_carries_htmx_config](../../../tests/test_pages/test_shell.py#L1565)
  - [Контекст исходного плана](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-05-PLAN.md#L204-L250)

- `.planning/phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-05-PLAN.md#1` — `partially-enforced` — `4dcbd83fb0d3` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L252) · [План](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-05-PLAN.md#L54)
  - Поведение: 422 подменяет фрагмент формы и возвращает пользователю введённое с ошибкой заполнения.
  - Проверяется: Разбор обоих шеллов требует swap и error для 422. Ошибочный номер возвращается в значении поля вместе с сообщением, причём полный документ и фрагмент разделены по транспорту.
  - Правило: test_validation_rule_carries_both_swap_and_error; test_an_invalid_number_answers_422_with_the_echo_on_both_transports
  - Место: tests/test_pages/test_htmx_response_contract.py:237; tests/test_pages/test_account_phone_form.py:298
  - Остаток: Отсутствует исполняющий htmx тест фактической замены узла на экране. Подтверждение эхо ограничено названной формой и остальными прямыми контрактами форм.
  - Тесты: [test_validation_rule_carries_both_swap_and_error](../../../tests/test_pages/test_htmx_response_contract.py#L237), [test_an_invalid_number_answers_422_with_the_echo_on_both_transports](../../../tests/test_pages/test_account_phone_form.py#L298)
  - [Контекст исходного плана](../../milestones/v2.1-phases/07-obnovlenie-htmx-do-2-0-10-i-blok-konfiguratsii/07-05-PLAN.md#L217-L250)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-01-PLAN.md#4` — `partially-enforced` — `ea8334aac775` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L295) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-01-PLAN.md#L82)
  - Поведение: Ключ includeIndicatorStyles и седьмой ключ в конфигурацию пилота не добавляются.
  - Проверяется: Точное равенство множества в обоих шеллах запрещает добавлять includeIndicatorStyles. Живой эталон уже включает attributesToSettle и содержит семь ключей.
  - Правило: test_auth_shell_carries_htmx_config; test_main_shell_carries_htmx_config
  - Место: tests/test_pages/test_shell.py:1549; tests/test_pages/test_shell.py:1565
  - Остаток: Исторический запрет самого седьмого ключа не поддержан. Подтверждается отсутствие конкретного includeIndicatorStyles в текущем контракте.
  - Тесты: [test_auth_shell_carries_htmx_config](../../../tests/test_pages/test_shell.py#L1549), [test_main_shell_carries_htmx_config](../../../tests/test_pages/test_shell.py#L1565)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-01-PLAN.md#L868-L887)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-19-PLAN.md#2` — `partially-enforced` — `cc8485fe8dd1` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L427) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-19-PLAN.md#L64)
  - Поведение: В обработчике ответа отказа чтение ограничено статусом. Ответ 422 отличим от общего отказа.
  - Проверяется: Исходный гейт проверяет наличие 422 в очищенном сценарии и запрет responseText. Поздний разбор перечисляет обращения и отвергает значения вне detail.xhr.status и detail.successful. Это держит запрет чтения тела и заголовков, но позже добавленный признак успешного обмена допускается.
  - Правило: test_the_failure_banner_tells_a_validation_answer_from_a_crash; test_the_failure_banner_touches_no_markup_sink; test_the_banner_script_reads_only_state_signals_from_the_response
  - Место: tests/test_pages/test_shell.py:3125; tests/test_pages/test_shell.py:3092; tests/test_pages/test_failure_banner_invariants.py:602
  - Остаток: Всесценарное ограничение «только код» больше не утверждается буквально из-за detail.successful. Правило наличия 422 само по себе не исполняет ранний выход.
  - Тесты: [test_the_failure_banner_tells_a_validation_answer_from_a_crash](../../../tests/test_pages/test_shell.py#L3125), [test_the_failure_banner_touches_no_markup_sink](../../../tests/test_pages/test_shell.py#L3092), [test_the_banner_script_reads_only_state_signals_from_the_response](../../../tests/test_pages/test_failure_banner_invariants.py#L602)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-19-PLAN.md#L394-L404)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-07-PLAN.md#1` — `partially-enforced` — `2ab7c6acf294` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L783) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-07-PLAN.md#L46)
  - Поведение: После регистрации общего обработчика валидации JSON-API отвечает своим JSON 422 при любом наличии HX-Request.
  - Проверяется: Тест находит маршруты app.routes с целочисленными параметрами пути, шлёт ошибочный путь с заголовком и без и сличает 422 и байты. POST /api/schedules дополнительно проверяет ошибку тела. Обход таблицы подтверждает, что серверный признак страниц ложен у всех API endpoints.
  - Правило: test_the_json_api_keeps_its_validation_contract; test_the_page_branch_is_chosen_only_for_page_endpoints
  - Место: tests/test_pages/test_htmx_validation_sink.py:381; tests/test_pages/test_htmx_validation_sink.py:444
  - Остаток: Пары измеряют статус и тело, но не Content-Type, прежний эталонный JSON, все ошибки тела и query. Неизменность файлов прошлой правки проверялась границей diff.
  - Тесты: [test_the_json_api_keeps_its_validation_contract](../../../tests/test_pages/test_htmx_validation_sink.py#L381), [test_the_page_branch_is_chosen_only_for_page_endpoints](../../../tests/test_pages/test_htmx_validation_sink.py#L444)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-07-PLAN.md#L204-L267)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-09-PLAN.md#1` — `partially-enforced` — `0abc9172b7df` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L790) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-09-PLAN.md#L51)
  - Поведение: 422 профиля подменяет обычную область формы без заголовков смены цели и свопа по умолчанию.
  - Проверяется: Гейт перебирает константы приложения, сравнивает их с поимёнными записями и запрещает имена в шаблонной разметке. Запрос /profile с негодным полем подтверждает 422 и форму вместо страницы, но не утверждает содержимое нужных заголовков.
  - Правило: test_every_retarget_or_reswap_use_is_declared; test_an_invalid_timezone_answers_422_with_the_echo_on_both_transports
  - Место: tests/test_pages/test_htmx_gates.py:6453; tests/test_pages/test_profile.py:222
  - Остаток: Нет прямой проверки отсутствия обоих заголовков на возвращённом 422 профиля и программно собранных имён, которых не видит AST.
  - Тесты: [test_every_retarget_or_reswap_use_is_declared](../../../tests/test_pages/test_htmx_gates.py#L6453), [test_an_invalid_timezone_answers_422_with_the_echo_on_both_transports](../../../tests/test_pages/test_profile.py#L222)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-09-PLAN.md#L107-L123)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-09-PLAN.md#2` — `partially-enforced` — `f068779ff908` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L791) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-09-PLAN.md#L54)
  - Поведение: Профиль после подключения авторского ответа по-прежнему проверяет только часовой пояс.
  - Проверяется: Годный пояс сохраняется и возвращает отмеченный option. Негодный пояс даёт 422 в виде фрагмента или страницы, а пропущенный пояс попадает в ту же авторскую ошибку на базовом POST. В базе при ошибках сохраняется прежний пояс.
  - Правило: test_profile_save_over_htmx_returns_the_form_and_the_notice; test_an_invalid_timezone_answers_422_with_the_echo_on_both_transports
  - Место: tests/test_pages/test_profile.py:134; tests/test_pages/test_profile.py:222
  - Остаток: Отсутствие других правил валидации не утверждается отдельным обходом. Пропуск поля не исполняется на обоих транспортах.
  - Тесты: [test_profile_save_over_htmx_returns_the_form_and_the_notice](../../../tests/test_pages/test_profile.py#L134), [test_an_invalid_timezone_answers_422_with_the_echo_on_both_transports](../../../tests/test_pages/test_profile.py#L222)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-09-PLAN.md#L166-L190)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-09-PLAN.md#4` — `partially-enforced` — `eb995edbcd4e` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L793) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-09-PLAN.md#L60)
  - Поведение: Авторский 422 профиля обновляет ошибку у формы без общей плашки аварии.
  - Проверяется: HTTP-тест доказывает авторский 422 с формой и текстом ошибки. Исходный гейт ищет признак 422 в теле сценария, а тест исполнения подаёт серверный отказ другого статуса. Вместе они поддерживают контракт без полного соединения двух половин.
  - Правило: test_an_invalid_timezone_answers_422_with_the_echo_on_both_transports; test_the_failure_banner_tells_a_validation_answer_from_a_crash; test_a_second_failure_of_the_same_kind_shows_one_banner
  - Место: tests/test_pages/test_profile.py:222; tests/test_pages/test_shell.py:3125; tests/test_pages/test_shell.py:4784
  - Остаток: Нет теста, который подаст именно 422 слушателю и проверит скрытость плашки после события.
  - Тесты: [test_an_invalid_timezone_answers_422_with_the_echo_on_both_transports](../../../tests/test_pages/test_profile.py#L222), [test_the_failure_banner_tells_a_validation_answer_from_a_crash](../../../tests/test_pages/test_shell.py#L3125), [test_a_second_failure_of_the_same_kind_shows_one_banner](../../../tests/test_pages/test_shell.py#L4784)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-09-PLAN.md#L181-L237)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-10-PLAN.md#0` — `partially-enforced` — `0abc9172b7df` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L794) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-10-PLAN.md#L37)
  - Поведение: FORM-10 оставляет заголовки HX-Retarget и HX-Reswap поимёнными исключениями, а ошибка поля пользуется обычной целью.
  - Проверяется: Обход Python сравнивает места записи литералов с реестром, требует обоснование и отсутствие имён в шаблонах. Счёт теперь допускает одно объявленное исключение, отрицательный контроль добавляет незаявленное место во временной копии. Проверка 422 отдаёт форму профиля.
  - Правило: test_every_retarget_or_reswap_use_is_declared; test_the_number_of_retarget_or_reswap_uses_is_the_declared_one; test_control_an_undeclared_retarget_header_reddens_the_registry; test_an_invalid_timezone_answers_422_with_the_echo_on_both_transports
  - Место: tests/test_pages/test_htmx_gates.py:6453; tests/test_pages/test_htmx_gates.py:6492; tests/test_pages/test_htmx_gates.py:6512; tests/test_pages/test_profile.py:222
  - Остаток: Нет сравнения обоих заголовков в HTTP-ответах успеха и 422 и исполнения подмены общей области; AST ищет именованные константы, а не собранные выражениями заголовки.
  - Тесты: [test_every_retarget_or_reswap_use_is_declared](../../../tests/test_pages/test_htmx_gates.py#L6453), [test_the_number_of_retarget_or_reswap_uses_is_the_declared_one](../../../tests/test_pages/test_htmx_gates.py#L6492), [test_control_an_undeclared_retarget_header_reddens_the_registry](../../../tests/test_pages/test_htmx_gates.py#L6512), [test_an_invalid_timezone_answers_422_with_the_echo_on_both_transports](../../../tests/test_pages/test_profile.py#L222)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-10-PLAN.md#L166-L193)

- `.planning/phases/18-ruchnaya-pravka-nomera/18-02-PLAN.md#4` — `partially-enforced` — `1cc7695d47da` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1197) · [План](../../milestones/v2.2-phases/18-ruchnaya-pravka-nomera/18-02-PLAN.md#L108)
  - Поведение: Отказы писателя сохраняют нужную форму ответа и маршрут пользуется централизованным перенаправлением.
  - Проверяется: Неверные данные дают 422 и неизменную пару в базе на обоих транспортах. Подложенный LookupError даёт ответ как для отсутствующего аккаунта при обычном запросе. G-2 ищет собственный редирект у переведённых обработчиков.
  - Правило: test_an_invalid_number_answers_422_with_the_echo_on_both_transports; test_a_writer_lookup_error_answers_like_a_missing_account; test_no_converted_handler_builds_its_own_redirect; test_a_rejected_manual_text_raises_before_the_database_is_touched
  - Место: tests/test_pages/test_account_phone_form.py:298; tests/test_pages/test_account_phone_form.py:506; tests/test_pages/test_htmx_gates.py:1632; tests/test_application/test_account_phone_writer.py:212
  - Остаток: Отсутствие rollback не проверяется счётчиком самой сессии, а отказ LookupError не повторён с htmx в прямом тесте этой ветви.
  - Тесты: [test_an_invalid_number_answers_422_with_the_echo_on_both_transports](../../../tests/test_pages/test_account_phone_form.py#L298), [test_a_writer_lookup_error_answers_like_a_missing_account](../../../tests/test_pages/test_account_phone_form.py#L506), [test_no_converted_handler_builds_its_own_redirect](../../../tests/test_pages/test_htmx_gates.py#L1632), [test_a_rejected_manual_text_raises_before_the_database_is_touched](../../../tests/test_application/test_account_phone_writer.py#L212)
  - [Контекст исходного плана](../../milestones/v2.2-phases/18-ruchnaya-pravka-nomera/18-02-PLAN.md#L364-L463)

- `.planning/phases/19-zahvat-nomera-pri-podklyuchenii/19-06-PLAN.md#0` — `partially-enforced` — `a5b0f367e0d8` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1219) · [План](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-06-PLAN.md#L48)
  - Поведение: Отказ старта MAX выполняется на прежней форме с общим 422, безопасным текстом и локальным эхом.
  - Проверяется: Пустой и неверный ввод дают 422 на обоих транспортах без создания аккаунта, вредоносный ввод эхом экранирован ровно один раз. Гейт подсчитывает POST и требует, чтобы собственные выходы конвертированного обработчика были объявлены.
  - Правило: test_an_empty_phone_answers_422_with_the_echo_on_both_transports; test_an_invalid_number_answers_422_and_opens_no_qr; test_a_hostile_phone_never_reaches_the_response_raw; test_the_number_of_post_handlers_is_the_declared_one; test_every_own_response_exit_of_a_converted_handler_is_declared
  - Место: tests/test_pages/test_max_connect_transport.py:172; tests/test_pages/test_max_connect_transport.py:303; tests/test_pages/test_max_connect_transport.py:255; tests/test_pages/test_htmx_gates.py:1399; tests/test_pages/test_htmx_gates.py:6083
  - Остаток: Нет проверки ровно одного вызова respond_field_error с именованными _page и _fragment для MAX. Гейт не доказывает неизменность всех форм и кодов уведомлений по этому обработчику.
  - Тесты: [test_an_empty_phone_answers_422_with_the_echo_on_both_transports](../../../tests/test_pages/test_max_connect_transport.py#L172), [test_an_invalid_number_answers_422_and_opens_no_qr](../../../tests/test_pages/test_max_connect_transport.py#L303), [test_a_hostile_phone_never_reaches_the_response_raw](../../../tests/test_pages/test_max_connect_transport.py#L255), [test_the_number_of_post_handlers_is_the_declared_one](../../../tests/test_pages/test_htmx_gates.py#L1399), [test_every_own_response_exit_of_a_converted_handler_is_declared](../../../tests/test_pages/test_htmx_gates.py#L6083)
  - [Контекст исходного плана](../../milestones/v2.2-phases/19-zahvat-nomera-pri-podklyuchenii/19-06-PLAN.md#L221-L245)

## Подгрузка и состояние группы после действия

- Серьёзность: Средняя
- Последствия: Устаревший чекбокс, неверный размер выборки или второе пустое состояние вводят в заблуждение о результате действия и могут вызвать повторную операцию.
- Обоснование: Истинное состояние можно перечитать с сервера. Приоритет ниже ветвей, которые теряют данные или разглашают существование чужой записи.

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-01-PLAN.md#2` — `partially-enforced` — `08ae6171284c` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L293) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-01-PLAN.md#L76)
  - Поведение: Успешный тумблер отдаёт строку и счётчик без общего notice.
  - Проверяется: POST без заголовка заканчивается точным 302 на список без query. POST с заголовком возвращает строку и OOB счётчика; эти утверждения не исключают дополнительную плашку в том же фрагменте.
  - Правило: test_toggle_degrades_without_htmx; test_toggle_returns_the_row_fragment
  - Место: tests/test_pages/test_account_groups.py:489; tests/test_pages/test_account_groups.py:517
  - Остаток: Ни отсутствие общего OOB-уведомления на фрагментной ветке, ни видимый итог при всех режимах перехода не проверены прямо.
  - Тесты: [test_toggle_degrades_without_htmx](../../../tests/test_pages/test_account_groups.py#L489), [test_toggle_returns_the_row_fragment](../../../tests/test_pages/test_account_groups.py#L517)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-01-PLAN.md#L520-L635)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-01-PLAN.md#6` — `partially-enforced` — `6381a50e4a72` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L297) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-01-PLAN.md#L88)
  - Поведение: Отказ тумблера не компенсируется отдельным JS-откатом: если ответ есть, отображается настоящее состояние, а обрыв связи сопровождается предупреждением.
  - Проверяется: Инвентарь фиксирует известные встроенные обработчики отправки вне диалога. POST показывает строку и обновление базы в успешном сценарии; в заготовке обрыва есть слова о расхождении. Эти проверки покрывают доставку элементов, а не все варианты отказа.
  - Правило: test_only_known_non_dialog_submit_handlers_remain; test_toggle_returns_the_row_fragment; test_the_network_banner_names_the_screen_server_divergence
  - Место: tests/test_templates/test_components.py:1182; tests/test_pages/test_account_groups.py:517; tests/test_pages/test_shell.py:3145
  - Остаток: Не исполнены клиентский сценарий ошибочного ответа или потери соединения и проверка отображённого при них значения. Инвентарь inline-обработчиков не исключает произвольный откат из другого скрипта.
  - Тесты: [test_only_known_non_dialog_submit_handlers_remain](../../../tests/test_templates/test_components.py#L1182), [test_toggle_returns_the_row_fragment](../../../tests/test_pages/test_account_groups.py#L517), [test_the_network_banner_names_the_screen_server_divergence](../../../tests/test_pages/test_shell.py#L3145)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-01-PLAN.md#L475-L635)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-04-PLAN.md#1` — `partially-enforced` — `e9fb3fd5d5ba` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L308) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-04-PLAN.md#L46)
  - Поведение: Тумблер показывает авторитетное серверное состояние при ответе и при обрыве связи предупреждает о потенциальном расхождении вместо клиентского отката.
  - Проверяется: POST с разными стартовыми состояниями записывает присланное значение, прямой htmx POST возвращает строку и счётчик, а исходник сетевой плашки содержит требуемый смысл. Ветка отказа сети не исполняется.
  - Правило: test_the_toggle_honours_the_posted_state; test_toggle_returns_the_row_fragment; test_the_network_banner_names_the_screen_server_divergence
  - Место: tests/test_pages/test_account_groups.py:5645; tests/test_pages/test_account_groups.py:517; tests/test_pages/test_shell.py:3145
  - Остаток: Ни реальное отсутствие клиентского отката, ни показ правдивого значения после неуспешного ответа, ни видимость предупреждения после обрыва не воспроизводятся сквозным тестом.
  - Тесты: [test_the_toggle_honours_the_posted_state](../../../tests/test_pages/test_account_groups.py#L5645), [test_toggle_returns_the_row_fragment](../../../tests/test_pages/test_account_groups.py#L517), [test_the_network_banner_names_the_screen_server_divergence](../../../tests/test_pages/test_shell.py#L3145)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-04-PLAN.md#L143-L192)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-05-PLAN.md#3` — `partially-enforced` — `cfd12d2e802c` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L314) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-05-PLAN.md#L58)
  - Поведение: Сентинел заменяет свой узел очередной порцией, а долгоживущая область сохраняла бы собственный узел между подменами.
  - Проверяется: Начальная страница и порция несут тот же id. Последовательность GET → удаление → GET дочитывает точное оставшееся множество. После 09-13 ответ удаления намеренно не несёт узла курсора, что утверждено отдельным тестом.
  - Правило: test_the_sentinel_carries_a_stable_id_in_both_templates; test_the_scroll_cursor_survives_a_fragment_delete; test_the_delete_response_never_carries_a_scroll_cursor
  - Место: tests/test_pages/test_account_groups.py:2999; tests/test_pages/test_account_groups.py:2753; tests/test_pages/test_account_groups.py:2911
  - Остаток: Нет утверждения о выполненной самоподмене в браузере или точной проверке hx-swap сентинела в обоих рендерах. Изначальная OOB-починка снята у действующего механизма.
  - Тесты: [test_the_sentinel_carries_a_stable_id_in_both_templates](../../../tests/test_pages/test_account_groups.py#L2999), [test_the_scroll_cursor_survives_a_fragment_delete](../../../tests/test_pages/test_account_groups.py#L2753), [test_the_delete_response_never_carries_a_scroll_cursor](../../../tests/test_pages/test_account_groups.py#L2911)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-05-PLAN.md#L602-L639)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-06-PLAN.md#0` — `partially-enforced` — `cd3e8f0570fe` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L319) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-06-PLAN.md#L35)
  - Поведение: На странице три различимых состояния пустого списка, а переход после удаления не доставляет копию во фрагменте.
  - Проверяется: До синхронизации, после удаления и при пустом поиске видны разные тексты, поиск сохраняет действие сброса. Удаление последней найденной строки даёт 204 с пустым телом и фильтром в адресе.
  - Правило: test_empty_state_before_the_first_sync; test_empty_state_after_all_groups_were_deleted; test_empty_state_when_the_search_matched_nothing; test_deleting_the_last_matched_row_lands_on_the_empty_state
  - Место: tests/test_pages/test_account_groups.py:1885; tests/test_pages/test_account_groups.py:1898; tests/test_pages/test_account_groups.py:1957; tests/test_pages/test_account_groups.py:3315
  - Остаток: Рендеры проверяют различимость и ветвление, но не доказывают единственность исходника всех этих состояний или отсутствие их копии в непустом фрагментном ответе.
  - Тесты: [test_empty_state_before_the_first_sync](../../../tests/test_pages/test_account_groups.py#L1885), [test_empty_state_after_all_groups_were_deleted](../../../tests/test_pages/test_account_groups.py#L1898), [test_empty_state_when_the_search_matched_nothing](../../../tests/test_pages/test_account_groups.py#L1957), [test_deleting_the_last_matched_row_lands_on_the_empty_state](../../../tests/test_pages/test_account_groups.py#L3315)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-06-PLAN.md#L156-L195)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-06-PLAN.md#2` — `partially-enforced` — `b716f7245692` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L321) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-06-PLAN.md#L41)
  - Поведение: Линейка после удаления под поиском описывает весь аккаунт, хотя выбор перехода использует оставшуюся выдачу.
  - Проверяется: Рендер первой страницы показывает 32 из 35 при ограниченной выдаче. Отдельно поиск сужает строки, а POST с поиском выбирает корректный 204 при оставшихся группах аккаунта.
  - Правило: test_counter_line_counts_the_whole_table; test_search_narrows_the_page; test_deleting_the_last_matched_row_lands_on_the_empty_state
  - Место: tests/test_pages/test_account_groups.py:988; tests/test_pages/test_account_groups.py:919; tests/test_pages/test_account_groups.py:3315
  - Остаток: Ни один из этих сценариев не сравнивает точные числа линейки до/после удаления при всё ещё непустом несовпадающем с полным набором поиске, в том числе в OOB-ответе.
  - Тесты: [test_counter_line_counts_the_whole_table](../../../tests/test_pages/test_account_groups.py#L988), [test_search_narrows_the_page](../../../tests/test_pages/test_account_groups.py#L919), [test_deleting_the_last_matched_row_lands_on_the_empty_state](../../../tests/test_pages/test_account_groups.py#L3315)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-06-PLAN.md#L156-L195)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-06-PLAN.md#3` — `partially-enforced` — `6c106855c7f9` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L322) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-06-PLAN.md#L44)
  - Поведение: Успешное удаление не выдаёт общий notice ни в адресе, ни во фрагменте.
  - Проверяется: На обычном 302 и на 204 без остатка групп точные адреса не содержат notice. Фрагментная ветвь проверяет ровно три OOB-узла и обязательные id, исключая дополнительный OOB-блок уведомления в этих сценариях.
  - Правило: test_delete_degrades_without_htmx; test_last_group_goes_to_location; test_the_delete_response_never_carries_a_scroll_cursor
  - Место: tests/test_pages/test_account_groups.py:1501; tests/test_pages/test_account_groups.py:1579; tests/test_pages/test_account_groups.py:2911
  - Остаток: Не проверено отсутствие notice в адресе при активном поиске и отсутствует отдельное утверждение об отсутствии текста общей плашки в каждом успешном HTML-ответе.
  - Тесты: [test_delete_degrades_without_htmx](../../../tests/test_pages/test_account_groups.py#L1501), [test_last_group_goes_to_location](../../../tests/test_pages/test_account_groups.py#L1579), [test_the_delete_response_never_carries_a_scroll_cursor](../../../tests/test_pages/test_account_groups.py#L2911)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-06-PLAN.md#L168-L195)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-11-PLAN.md#0` — `partially-enforced` — `05ebeecd3737` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L346) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-11-PLAN.md#L43)
  - Поведение: Выбранная строка не несёт запечённого количества строк порции. Пересчёт курсора не должен зависеть от того, из какой порции пришла строка.
  - Проверяется: После 09-13 правило ответа удаления требует 200 с тремя OOB-узлами и без сентинела при пустом теле и с прежним `rendered_rows`. Правило включаемых данных требует ноль объявлений на реальных короткой и крупной страницах. Регрессия курсора сверяет итоговый список без потерянных и повторённых строк при наложении запросов. Старое положительное считывание количества заменено контрактом ключевого курсора.
  - Правило: test_the_delete_response_never_carries_a_scroll_cursor; test_no_declared_include_selector_names_an_id_the_document_lacks; test_an_interleaved_portion_and_delete_never_double_a_row
  - Место: tests/test_pages/test_account_groups.py:2911; tests/test_pages/test_account_groups.py:3758; tests/test_pages/test_account_groups.py:4332
  - Остаток: Нет прямой проверки, что поля в формах строк первой и последующей порций не содержат зафиксированных значений, или что число при старом контракте снималось бы в момент нажатия.
  - Тесты: [test_the_delete_response_never_carries_a_scroll_cursor](../../../tests/test_pages/test_account_groups.py#L2911), [test_no_declared_include_selector_names_an_id_the_document_lacks](../../../tests/test_pages/test_account_groups.py#L3758), [test_an_interleaved_portion_and_delete_never_double_a_row](../../../tests/test_pages/test_account_groups.py#L4332)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-11-PLAN.md#L302-L311)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-11-PLAN.md#1` — `partially-enforced` — `45da715e783f` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L347) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-11-PLAN.md#L46)
  - Поведение: Параметр включения полей не наследуется с предка списка к форме тумблера и другим соседним формам.
  - Проверяется: Правило утверждает ноль `hx-include` в HTML короткого и крупного списков после замены счётчика ключом. Это поймало бы атрибут на предке внутри проверенных страниц. Подстановка `hx-include` отдельно проверяет распознавание селекторов по ID и достижимость узла, а остальная работа наследования htmx остаётся за пределами ASGI.
  - Правило: test_no_declared_include_selector_names_an_id_the_document_lacks
  - Место: tests/test_pages/test_account_groups.py:3758
  - Остаток: Нет наблюдения тела запроса тумблера в браузере при наследовании и отдельного отрицательного утверждения для фрагмента последующей порции.
  - Тесты: [test_no_declared_include_selector_names_an_id_the_document_lacks](../../../tests/test_pages/test_account_groups.py#L3758)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-11-PLAN.md#L302-L311)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-11-PLAN.md#3` — `partially-enforced` — `bc9cd7ff1963` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L349) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-11-PLAN.md#L52)
  - Поведение: Три состояния пустой выдачи различаются на странице, а фрагмент не создаёт вторую копию пустого состояния.
  - Проверяется: Раздельные GET по несинхронизированному, опустевшему и отфильтрованному аккаунтам отличают три сообщения. При удалении последней группы или последнего совпадения htmx получает 204 с пустым телом и `HX-Location`, для поиска с сохранением фильтра. Найденный статический запрет второго экземпляра во фрагменте разбирает шаблоны редактора расписаний.
  - Правило: test_empty_state_before_the_first_sync; test_empty_state_after_all_groups_were_deleted; test_empty_state_when_the_search_matched_nothing; test_last_group_goes_to_location; test_deleting_the_last_matched_row_lands_on_the_empty_state
  - Место: tests/test_pages/test_account_groups.py:1885; tests/test_pages/test_account_groups.py:1898; tests/test_pages/test_account_groups.py:1957; tests/test_pages/test_account_groups.py:1579; tests/test_pages/test_account_groups.py:3315
  - Остаток: Нет прямого подсчёта экземпляров на странице групп и обхода всех её шаблонов фрагментов на повторный экземпляр пустого состояния.
  - Тесты: [test_empty_state_before_the_first_sync](../../../tests/test_pages/test_account_groups.py#L1885), [test_empty_state_after_all_groups_were_deleted](../../../tests/test_pages/test_account_groups.py#L1898), [test_empty_state_when_the_search_matched_nothing](../../../tests/test_pages/test_account_groups.py#L1957), [test_last_group_goes_to_location](../../../tests/test_pages/test_account_groups.py#L1579), [test_deleting_the_last_matched_row_lands_on_the_empty_state](../../../tests/test_pages/test_account_groups.py#L3315)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-11-PLAN.md#L369-L387)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-15-PLAN.md#2` — `partially-enforced` — `99101d5a0eaa` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L383) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-15-PLAN.md#L65)
  - Поведение: Маршрут порции сохраняет общий выбор ответа: при отказе htmx получает переход в заголовке без полного документа, а запрос без htmx получает 302.
  - Проверяется: Пять сценариев проверяют отказ без сессии и при чужом аккаунте с htmx (204, `HX-Location`, без целой страницы), обе базовые ветви (302, `Location`) и успешный htmx-фрагмент с ожидаемыми строками. Заявленный G-2 собирает входы через `_declares_post` и не включает GET `account_groups_partial`.
  - Правило: test_the_portion_route_never_answers_with_a_whole_document; test_the_portion_route_never_answers_a_foreign_account_with_a_document; test_the_portion_route_never_answers_a_request_without_htmx_with_a_fragment; test_partial_of_a_foreign_account_leaks_nothing; test_the_portion_route_never_answers_a_happy_request_with_a_redirect
  - Место: tests/test_pages/test_account_groups.py:6790; tests/test_pages/test_account_groups.py:6823; tests/test_pages/test_account_groups.py:6855; tests/test_pages/test_account_groups.py:853; tests/test_pages/test_account_groups.py:6878
  - Остаток: Поведенческие ответы закрыты для обеих названных ветвей. Отдельного структурного контроля запрета собственного `RedirectResponse` в теле именно этого GET-маршрута нет.
  - Тесты: [test_the_portion_route_never_answers_with_a_whole_document](../../../tests/test_pages/test_account_groups.py#L6790), [test_the_portion_route_never_answers_a_foreign_account_with_a_document](../../../tests/test_pages/test_account_groups.py#L6823), [test_the_portion_route_never_answers_a_request_without_htmx_with_a_fragment](../../../tests/test_pages/test_account_groups.py#L6855), [test_partial_of_a_foreign_account_leaks_nothing](../../../tests/test_pages/test_account_groups.py#L853), [test_the_portion_route_never_answers_a_happy_request_with_a_redirect](../../../tests/test_pages/test_account_groups.py#L6878)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-15-PLAN.md#L502-L525)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-17-PLAN.md#2` — `partially-enforced` — `715b8a11ae2b` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L402) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-17-PLAN.md#L70)
  - Поведение: В подменяемой строке группы нет Alpine-выражений с состоянием. Панель подтверждения находится снаружи и не является целью.
  - Проверяется: Запрос страницы сравнивает положение панели и закрытие строки. Тест фрагмента исключает второй корень панели, а гейты ищут конфликт id и выражения в статически найденных шаблонах. Сценарий сноса из 09-17 выполняет отдельный тест компонента, но он не строит полный DOM свопа.
  - Правило: test_confirm_panel_lives_outside_the_row; test_toggle_fragment_carries_no_second_modal; test_no_client_state_node_is_a_swap_target; test_no_client_state_expression_lives_inside_a_swap_declaring_template
  - Место: tests/test_pages/test_account_groups.py:1730; tests/test_pages/test_account_groups.py:555; tests/test_templates/test_htmx_markup_gates.py:6426; tests/test_templates/test_htmx_markup_gates.py:6447
  - Остаток: Нет полного дерева потомков для всех динамических целей. Гейты используют статические идентификаторы и файлы, объявляющие цель.
  - Тесты: [test_confirm_panel_lives_outside_the_row](../../../tests/test_pages/test_account_groups.py#L1730), [test_toggle_fragment_carries_no_second_modal](../../../tests/test_pages/test_account_groups.py#L555), [test_no_client_state_node_is_a_swap_target](../../../tests/test_templates/test_htmx_markup_gates.py#L6426), [test_no_client_state_expression_lives_inside_a_swap_declaring_template](../../../tests/test_templates/test_htmx_markup_gates.py#L6447)
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-17-PLAN.md#L30-L40)

- `.planning/phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-09-PLAN.md#1` — `partially-enforced` — `f7c2e0e5c0a5` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L910) · [План](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-09-PLAN.md#L56)
  - Поведение: Размер подгрузки объявлен одним PAGE_SIZE на раздел без второго литерала в разметке, второй Python-константы или запасного значения в фильтре Jinja.
  - Проверяется: Правило 1 запрещает пять форм литерала в исходниках шаблонов. Действующий преемник правила 6 проверяет по трём разделам шесть сентинелов, отсутствие limit и мёртвого ключа контекста, умолчание параметра limit по сигнатуре и число карточек ответа без limit.
  - Правило: test_no_page_size_literal_is_left_in_the_template_sources; test_the_six_sentinels_carry_no_page_size_and_the_server_default_is_the_module_constant
  - Место: tests/test_templates/test_markup_literal_inventory.py:279; tests/test_templates/test_markup_literal_inventory.py:488
  - Остаток: Отсутствие других независимых объявлений размера в Python и общего Jinja-умолчания вне шести адресов не проверено. Обход шаблонов ограничен пятью формами записи литерала.
  - Тесты: [test_no_page_size_literal_is_left_in_the_template_sources](../../../tests/test_templates/test_markup_literal_inventory.py#L279), [test_the_six_sentinels_carry_no_page_size_and_the_server_default_is_the_module_constant](../../../tests/test_templates/test_markup_literal_inventory.py#L488)
  - [Контекст исходного плана](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-09-PLAN.md#L136-L190)

## Подмены редактора расписаний

- Серьёзность: Средняя
- Последствия: Подмена панели, неправильный порядок карточек или потеря позиции под фильтром прерывают редактирование и создают риск повторного нажатия.
- Обоснование: Данные можно перечитать. Сценарии формы, фильтра и подтверждения имеют равный приоритет вследствие локализованного сбоя интерфейса.

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-01-PLAN.md#1` — `partially-enforced` — `627bc9370c46` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L766) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-01-PLAN.md#L55)
  - Поведение: Успех сохранения расписания виден обновлённой карточкой без плашки.
  - Проверяется: При сохранении строки с прежней неверной зоной обычный POST даёт 302 без notice. Успех htmx проверяет 200 и первую раскрытую карточку, но в этих утверждениях допустима неожиданная отдельная плашка.
  - Правило: test_unrecognised_zone_hint_is_gone_after_the_save_and_no_notice_is_shown; test_schedule_edit_over_htmx_swaps_only_its_card
  - Место: tests/test_pages/test_editor_schedules.py:5240; tests/test_pages/test_editor_schedules.py:390
  - Остаток: В успешном htmx-ответе нет утверждения об отсутствии OOB-узла уведомления. Без htmx это непосредственно проверено только на сценарии старой зоны.
  - Тесты: [test_unrecognised_zone_hint_is_gone_after_the_save_and_no_notice_is_shown](../../../tests/test_pages/test_editor_schedules.py#L5240), [test_schedule_edit_over_htmx_swaps_only_its_card](../../../tests/test_pages/test_editor_schedules.py#L390)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-01-PLAN.md#L296-L326)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-01-PLAN.md#2` — `partially-enforced` — `4ab61c93fdfb` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L767) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-01-PLAN.md#L58)
  - Поведение: При правке расписания подмена касается карточки и текста панели, но не корня подтверждения с Alpine-состоянием.
  - Проверяется: Оба запроса правки требуют отсутствие корня панели в ответе. Второй дополнительно утверждает innerHTML абзаца и равенство его текста после перезагрузки. Обход шаблонов проверяет размещение панели вне целей, а G-12 ловит совпадение id состояния с читаемыми целями.
  - Правило: test_schedule_edit_over_htmx_swaps_only_its_card; test_schedule_edit_over_htmx_refreshes_the_summary_and_the_panel_text; test_every_confirmation_panel_lives_outside_every_swap_target; test_no_client_state_node_is_a_swap_target
  - Место: tests/test_pages/test_editor_schedules.py:390; tests/test_pages/test_editor_schedules.py:435; tests/test_templates/test_confirmation_panel_invariants.py:920; tests/test_templates/test_htmx_markup_gates.py:6426
  - Остаток: Тест ответа требует нужный OOB-узел и отсутствие id корня в теле, но отдельно не запрещает добавочный динамический OOB-селектор на этот корень.
  - Тесты: [test_schedule_edit_over_htmx_swaps_only_its_card](../../../tests/test_pages/test_editor_schedules.py#L390), [test_schedule_edit_over_htmx_refreshes_the_summary_and_the_panel_text](../../../tests/test_pages/test_editor_schedules.py#L435), [test_every_confirmation_panel_lives_outside_every_swap_target](../../../tests/test_templates/test_confirmation_panel_invariants.py#L920), [test_no_client_state_node_is_a_swap_target](../../../tests/test_templates/test_htmx_markup_gates.py#L6426)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-01-PLAN.md#L427-L449)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-03-PLAN.md#1` — `partially-enforced` — `d22fc167e591` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L774) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-03-PLAN.md#L48)
  - Поведение: В редакторе подменяемая карточка тумблера несёт только пустой x-data, а панель остаётся снаружи.
  - Проверяется: С двумя расписаниями тест тумблера требует тело только второй карточки, прежнюю развёрнутую соседнюю карточку на базовом адресе и верное серверное состояние. Статические гейты проверяют выражения в шаблонах вызывающих и вынос панелей. Ищут также совпадения id узлов состояния и целей.
  - Правило: test_schedule_toggle_over_htmx_keeps_the_expanded_neighbour; test_every_confirmation_panel_lives_outside_every_swap_target; test_no_client_state_expression_lives_inside_a_swap_declaring_template; test_no_client_state_node_is_a_swap_target
  - Место: tests/test_pages/test_editor_schedules.py:676; tests/test_templates/test_confirmation_panel_invariants.py:920; tests/test_templates/test_htmx_markup_gates.py:6447; tests/test_templates/test_htmx_markup_gates.py:6426
  - Остаток: Для реально собранного htmx-фрагмента нет полного обхода потомков на stateful x-data после подстановок, в том числе в ветви отказа возобновления.
  - Тесты: [test_schedule_toggle_over_htmx_keeps_the_expanded_neighbour](../../../tests/test_pages/test_editor_schedules.py#L676), [test_every_confirmation_panel_lives_outside_every_swap_target](../../../tests/test_templates/test_confirmation_panel_invariants.py#L920), [test_no_client_state_expression_lives_inside_a_swap_declaring_template](../../../tests/test_templates/test_htmx_markup_gates.py#L6447), [test_no_client_state_node_is_a_swap_target](../../../tests/test_templates/test_htmx_markup_gates.py#L6426)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-03-PLAN.md#L195-L230)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-04-PLAN.md#0` — `partially-enforced` — `ca043e88cbd9` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L775) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-04-PLAN.md#L48)
  - Поведение: Пауза строки при активном фильтре подменяет свою строку без перехода и сохраняет непрерывность порций.
  - Проверяется: При active-фильтре тест берёт сентинел до паузы, проверяет запись паузы и точный состав продолжения. Он принимает и 200, и 204. Второй тест требует 200 и строку с серверным флажком, но не воспроизводит экран под фильтром.
  - Правило: test_the_next_portion_does_not_skip_a_row_after_a_toggle_under_the_state_filter; test_the_list_toggle_answers_with_its_own_row_over_htmx
  - Место: tests/test_pages/test_schedules_list.py:928; tests/test_pages/test_schedules_list.py:1016
  - Остаток: Нет проверки, одновременно требующей активный фильтр и отсутствие самого перехода. Сохранение строки под рукой в реальном DOM остаётся браузерным наблюдением.
  - Тесты: [test_the_next_portion_does_not_skip_a_row_after_a_toggle_under_the_state_filter](../../../tests/test_pages/test_schedules_list.py#L928), [test_the_list_toggle_answers_with_its_own_row_over_htmx](../../../tests/test_pages/test_schedules_list.py#L1016)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-04-PLAN.md#L207-L233)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-04-PLAN.md#2` — `partially-enforced` — `5a2c0b8c49fc` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L777) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-04-PLAN.md#L54)
  - Поведение: Внутри подменяемой строки сводного списка допустим пустой x-data без клиентского состояния.
  - Проверяется: Выполненный POST тумблера возвращает единственную статью своего экрана. Гейты читают шаблоны с объявленной целью, в том числе вызовы обёртки строки, и отклоняют выражения и конфликтующие цели.
  - Правило: test_the_list_toggle_answers_with_its_own_row_over_htmx; test_no_client_state_expression_lives_inside_a_swap_declaring_template; test_no_client_state_node_is_a_swap_target
  - Место: tests/test_pages/test_schedules_list.py:1016; tests/test_templates/test_htmx_markup_gates.py:6447; tests/test_templates/test_htmx_markup_gates.py:6426
  - Остаток: Тест ответа не разбирает фактических потомков строки на x-data. Статический гейт не разрешает все динамические цели и вызовы макросов.
  - Тесты: [test_the_list_toggle_answers_with_its_own_row_over_htmx](../../../tests/test_pages/test_schedules_list.py#L1016), [test_no_client_state_expression_lives_inside_a_swap_declaring_template](../../../tests/test_templates/test_htmx_markup_gates.py#L6447), [test_no_client_state_node_is_a_swap_target](../../../tests/test_templates/test_htmx_markup_gates.py#L6426)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-04-PLAN.md#L207-L245)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-05-PLAN.md#0` — `partially-enforced` — `6da1703e049d` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L778) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-05-PLAN.md#L45)
  - Поведение: Создание помещает новую карточку в конец непустого редактора, согласованно с порядком сервера после обновления.
  - Проверяется: Рендер пустого и наполненного редактора требует beforeend и #sched-list только при наличии списка. Тест htmx создаёт вторую запись и требует новый id первой статьёй ответа, а после GET сравнивает линейку. Но последнее сравнение утверждает число, а не место карточки.
  - Правило: test_the_create_form_targets_the_list_only_when_the_list_exists; test_schedule_create_over_htmx_appends_the_card_to_the_list
  - Место: tests/test_pages/test_editor_schedules.py:1696; tests/test_pages/test_editor_schedules.py:245
  - Остаток: Нет утверждения о совпадении порядка карточек после вставки и повторного GET. Позиция карточки в браузере остаётся ручным наблюдением.
  - Тесты: [test_the_create_form_targets_the_list_only_when_the_list_exists](../../../tests/test_pages/test_editor_schedules.py#L1696), [test_schedule_create_over_htmx_appends_the_card_to_the_list](../../../tests/test_pages/test_editor_schedules.py#L245)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-05-PLAN.md#L209-L230)

## Подписи аккаунтов и история

- Серьёзность: Средняя
- Последствия: Пользователь может перепутать аккаунты, а лишние запросы карты номеров замедляют подгрузку истории. Потеря признака ручного ввода скрывает происхождение показанного номера.
- Обоснование: Ошибка обычно видна на конкретном экране и исправляется обновлением или правильной навигацией. Проверка конструктора 18-01 защищает от молчаливой потери этой пометки на входе.

- `.planning/phases/17-pokaz-nomera-na-vseh-ekranah/17-01-PLAN.md#0` — `partially-enforced` — `8633bb28d7f9` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1170) · [План](../../milestones/v2.2-phases/17-pokaz-nomera-na-vseh-ekranah/17-01-PLAN.md#L74)
  - Поведение: Владелец видит полный хранимый номер без маски в пользовательских подписях.
  - Проверяется: Чип расписания, список аккаунтов, пользовательская история и шапка групп сверяют точный текст номера. Тест пустого и неразбираемого значения относится к общему форматированию, а проход по экранам прежде всего сверяет идентификаторы.
  - Правило: test_the_account_chip_shows_the_number_at_its_address; test_the_account_card_shows_the_number_at_its_address; test_the_history_card_shows_the_number_at_its_address; test_the_groups_header_shows_the_number_at_both_addresses; test_the_page_title_carries_the_plain_label
  - Место: tests/test_pages/test_editor_schedules.py:1360; tests/test_pages/test_account_label_accounts.py:59; tests/test_pages/test_account_label_history.py:75; tests/test_pages/test_account_label_groups.py:50; tests/test_pages/test_account_label_groups.py:69
  - Остаток: Сквозные правила подтверждают названные адреса и примеры номера. Общий проход не утверждает отсутствие маски на всех плоских адресах и комбинациях состояний.
  - Тесты: [test_the_account_chip_shows_the_number_at_its_address](../../../tests/test_pages/test_editor_schedules.py#L1360), [test_the_account_card_shows_the_number_at_its_address](../../../tests/test_pages/test_account_label_accounts.py#L59), [test_the_history_card_shows_the_number_at_its_address](../../../tests/test_pages/test_account_label_history.py#L75), [test_the_groups_header_shows_the_number_at_both_addresses](../../../tests/test_pages/test_account_label_groups.py#L50), [test_the_page_title_carries_the_plain_label](../../../tests/test_pages/test_account_label_groups.py#L69)
  - [Контекст исходного плана](../../milestones/v2.2-phases/17-pokaz-nomera-na-vseh-ekranah/17-01-PLAN.md#L258-L338)

- `.planning/phases/17-pokaz-nomera-na-vseh-ekranah/17-03-PLAN.md#1` — `partially-enforced` — `38a8e93e2f75` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1176) · [План](../../milestones/v2.2-phases/17-pokaz-nomera-na-vseh-ekranah/17-03-PLAN.md#L51)
  - Поведение: Экран групп сохраняет единственный h1 от шелла и вторую подпись в карточке.
  - Проверяется: Тест шелла считает один h1, но открывает /ads. Тест страницы групп утверждает ровно два текста с адресом подписи, что подтверждает нужные приёмники, но не считает одноимённые теги по всей странице.
  - Правило: test_ads_head_contract; test_the_groups_header_shows_the_number_at_both_addresses
  - Место: tests/test_pages/test_shell.py:734; tests/test_pages/test_account_label_groups.py:50
  - Остаток: Нет утверждения о числе h1 именно в полном HTML экрана групп. Лишний h1 без data-account-label пройдёт найденную проверку заголовков.
  - Тесты: [test_ads_head_contract](../../../tests/test_pages/test_shell.py#L734), [test_the_groups_header_shows_the_number_at_both_addresses](../../../tests/test_pages/test_account_label_groups.py#L50)
  - [Контекст исходного плана](../../milestones/v2.2-phases/17-pokaz-nomera-na-vseh-ekranah/17-03-PLAN.md#L184-L210)

- `.planning/phases/17-pokaz-nomera-na-vseh-ekranah/17-04-PLAN.md#0` — `partially-enforced` — `d551df3b6b8c` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1177) · [План](../../milestones/v2.2-phases/17-pokaz-nomera-na-vseh-ekranah/17-04-PLAN.md#L56)
  - Поведение: Запись пользовательской истории без аккаунта не получает подпись живого аккаунта с неизвестным номером.
  - Проверяется: Тест /history/partial создаёт запись без группы и рядом живой аккаунт без номера. Ответ оставляет строку, при этом не содержит адреса подписи и текста неизвестного номера. У живого аккаунта на странице, напротив, проверяется точный текст.
  - Правило: test_a_record_without_a_group_carries_no_account_label; test_a_history_card_without_a_number_reads_as_unknown
  - Место: tests/test_pages/test_account_label_history.py:159; tests/test_pages/test_account_label_history.py:87
  - Остаток: Ветка пользовательской страницы проверена для живого аккаунта. Отдельный случай уже отсутствующего аккаунта проверен на порции, без проверки каскадного удаления и повторного чтения полной страницы.
  - Тесты: [test_a_record_without_a_group_carries_no_account_label](../../../tests/test_pages/test_account_label_history.py#L159), [test_a_history_card_without_a_number_reads_as_unknown](../../../tests/test_pages/test_account_label_history.py#L87)
  - [Контекст исходного плана](../../milestones/v2.2-phases/17-pokaz-nomera-na-vseh-ekranah/17-04-PLAN.md#L233-L278)

- `.planning/phases/17-pokaz-nomera-na-vseh-ekranah/17-04-PLAN.md#1` — `partially-enforced` — `be11b0b4c9da` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1178) · [План](../../milestones/v2.2-phases/17-pokaz-nomera-na-vseh-ekranah/17-04-PLAN.md#L58)
  - Поведение: Карта номеров читается одним запросом на порцию отдельно от предпроверки retry_availability.
  - Проверяется: Пять строк порции порождают пять подписей и ровно один запрос, проецирующий phone, без DML. Прямой вызов retry_availability на двадцати записях удерживает максимум два оператора и прежние вердикты.
  - Правило: test_the_batch_reads_accounts_once; test_retry_availability_takes_a_bounded_number_of_queries
  - Место: tests/test_pages/test_account_label_history.py:176; tests/test_pages/test_history_retry.py:1742
  - Остаток: Счётчик карты фильтрует SQL по phone и не проверяет её точное место вызова. Контракт отдельной функции и отсутствие иных чтений аккаунта не утверждаются.
  - Тесты: [test_the_batch_reads_accounts_once](../../../tests/test_pages/test_account_label_history.py#L176), [test_retry_availability_takes_a_bounded_number_of_queries](../../../tests/test_pages/test_history_retry.py#L1742)
  - [Контекст исходного плана](../../milestones/v2.2-phases/17-pokaz-nomera-na-vseh-ekranah/17-04-PLAN.md#L233-L278)

- `.planning/phases/18-ruchnaya-pravka-nomera/18-01-PLAN.md#2` — `unresolved` — `1c6740c46701` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1191) · [План](../../milestones/v2.2-phases/18-ruchnaya-pravka-nomera/18-01-PLAN.md#L89)
  - Поведение: Конструктор AccountRow без phone_is_manual обязан завершаться TypeError.
  - Причина: правила нет
  - Поиск: rg -n 'AccountRow.*TypeError|TypeError.*AccountRow|AccountRow.*default|default.*AccountRow|AccountRow[(]|SyncStatusView.*default' tests
  - Результат поиска: В test_account_label.py, test_account_label_rows.py, test_account_label_accounts.py и tests/account_label_support.py посмотрены конструкторы и смежное правило умолчаний. Утверждение с пропущенным полем относится к SyncStatusView. Фикстуры и тесты AccountRow передают флаг явно, поэтому не заметят появления умолчания.
  - [Контекст исходного плана](../../milestones/v2.2-phases/18-ruchnaya-pravka-nomera/18-01-PLAN.md#L314-L355)

- `.planning/phases/18-ruchnaya-pravka-nomera/18-03-PLAN.md#1` — `partially-enforced` — `349dc9ad532d` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L1200) · [План](../../milestones/v2.2-phases/18-ruchnaya-pravka-nomera/18-03-PLAN.md#L57)
  - Поведение: Во всех ветках списка, подгрузки и опроса вход к номеру остаётся ссылкой на экран того же аккаунта.
  - Проверяется: Три группы параметров проверяют именно HTML-якорь с правильной подписью для всех статусов. Переход проверяет единственный id=phone и форму нужного аккаунта на целевом экране, а проверка исходников требует три ссылки в каждом из трёх шаблонов.
  - Правило: test_every_page_card_links_to_the_phone_field_with_the_right_word; test_every_partial_card_links_to_the_phone_field_with_the_right_word; test_every_poll_fragment_links_to_the_phone_field_with_the_right_word; test_the_phone_link_lands_on_the_phone_field_of_the_same_account; test_three_card_sources_carry_the_phone_link_three_times_each; test_accounts_three_files_dispatch_same_modal_event
  - Место: tests/test_pages/test_account_phone_links.py:125; tests/test_pages/test_account_phone_links.py:211; tests/test_pages/test_account_phone_links.py:239; tests/test_pages/test_account_phone_links.py:149; tests/test_pages/test_account_phone_links.py:288; tests/test_pages/test_responsive_markup.py:3062
  - Остаток: Замена ссылки формой выявляется. Тесты перехода не утверждают неизменность числа форм и порядковых ключей модалок при дополнительном элементе рядом с правильной ссылкой.
  - Тесты: [test_every_page_card_links_to_the_phone_field_with_the_right_word](../../../tests/test_pages/test_account_phone_links.py#L125), [test_every_partial_card_links_to_the_phone_field_with_the_right_word](../../../tests/test_pages/test_account_phone_links.py#L211), [test_every_poll_fragment_links_to_the_phone_field_with_the_right_word](../../../tests/test_pages/test_account_phone_links.py#L239), [test_the_phone_link_lands_on_the_phone_field_of_the_same_account](../../../tests/test_pages/test_account_phone_links.py#L149), [test_three_card_sources_carry_the_phone_link_three_times_each](../../../tests/test_pages/test_account_phone_links.py#L288), [test_accounts_three_files_dispatch_same_modal_event](../../../tests/test_pages/test_responsive_markup.py#L3062)
  - [Контекст исходного плана](../../milestones/v2.2-phases/18-ruchnaya-pravka-nomera/18-03-PLAN.md#L245-L298)

## Общие уведомления и признаки отправки

- Серьёзность: Умеренная
- Последствия: Пользователь может потерять сообщение об исходе, увидеть общую плашку вместо ошибки поля или пропустить подтверждение действия.
- Обоснование: При равном приоритете объединены способы отображения результата. Эта группа следует за ошибками состояния, поскольку затрагивает главным образом обратную связь и представление.

- `.planning/phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-01-PLAN.md#0` — `partially-enforced` — `40d5ac83dfd0` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L267) · [План](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-01-PLAN.md#L64)
  - Поведение: Оба отказа зависимости сообщаются человеку после перехода htmx.
  - Проверяется: Истёкшая подписка и отказ записи под имперсонацией дают соответствующие адреса в 204. Раздел оплаты объясняет серверное состояние, а известный код отказа отрисовывается общим шеллом.
  - Правило: test_a_closed_route_answers_htmx_with_a_location_header; test_an_impersonated_action_answers_htmx_with_a_location_header; test_the_notice_does_not_depend_on_the_redirect_flag; test_every_notice_code_lands_with_its_words_on_the_main_shell
  - Место: tests/test_pages/test_htmx_response_layer.py:124; tests/test_pages/test_htmx_response_layer.py:304; tests/test_pages/test_billing_section.py:1031; tests/test_pages/test_notices_channel.py:541
  - Остаток: Нет браузерного прохода событий от отвергнутого действия до видимого текста, включая выполнение перехода, размещение и доступность плашки.
  - Тесты: [test_a_closed_route_answers_htmx_with_a_location_header](../../../tests/test_pages/test_htmx_response_layer.py#L124), [test_an_impersonated_action_answers_htmx_with_a_location_header](../../../tests/test_pages/test_htmx_response_layer.py#L304), [test_the_notice_does_not_depend_on_the_redirect_flag](../../../tests/test_pages/test_billing_section.py#L1031), [test_every_notice_code_lands_with_its_words_on_the_main_shell](../../../tests/test_pages/test_notices_channel.py#L541)
  - [Контекст исходного плана](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-01-PLAN.md#L178-L304)

- `.planning/phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-04-PLAN.md#0` — `partially-enforced` — `4634047c9bf4` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L273) · [План](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-04-PLAN.md#L65)
  - Поведение: Отправленная форма с обычной ошибкой поля не поднимает общую аварийную плашку.
  - Проверяется: Помощник G-23 ищет литерал кода 422 в JS после очистки источника. Невалидный номер даёт текст рядом с полем и только пустую OOB-подмену вежливой области. Наличие литерала не доказывает управление плашкой.
  - Правило: test_the_failure_banner_tells_a_validation_answer_from_a_crash; test_an_invalid_number_answers_422_with_the_echo_on_both_transports
  - Место: tests/test_pages/test_shell.py:3125; tests/test_pages/test_account_phone_form.py:298
  - Остаток: Нет исполнения обработчика с событием от реального 422 и проверки, что аварийная плашка остаётся скрытой в браузере.
  - Тесты: [test_the_failure_banner_tells_a_validation_answer_from_a_crash](../../../tests/test_pages/test_shell.py#L3125), [test_an_invalid_number_answers_422_with_the_echo_on_both_transports](../../../tests/test_pages/test_account_phone_form.py#L298)
  - [Контекст исходного плана](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-04-PLAN.md#L285-L380)

- `.planning/phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-06-PLAN.md#0` — `partially-enforced` — `37be3a21b2b5` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L277) · [План](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-06-PLAN.md#L58)
  - Поведение: Все двенадцать исходных писателей доставляют прежний смысл уведомления, включая впервые сообщаемый успех сохранения профиля.
  - Проверяется: По статическому обходу все записываемые коды есть в реестре и каждый код где-то записывается. Пара GET по всем кодам утверждает слова и вариант на обоих шеллах. POST профиля с переходом доказывает одну прежде немую ветку целиком до HTML.
  - Правило: test_every_written_notice_code_is_registered; test_no_registered_notice_code_is_orphaned; test_every_notice_code_lands_with_its_words_on_the_main_shell; test_every_notice_code_lands_with_its_words_on_the_auth_shell; test_saving_the_profile_finally_tells_the_person_it_worked
  - Место: tests/test_pages/test_notices_channel.py:401; tests/test_pages/test_notices_channel.py:419; tests/test_pages/test_notices_channel.py:541; tests/test_pages/test_notices_channel.py:569; tests/test_pages/test_notices_channel.py:616
  - Остаток: Статический обход не сопоставляет каждый из двенадцати конкретных исходов с правильным кодом. Нет единого контроля всех двенадцати пар «фактическая операция → её собственный отображённый смысл».
  - Тесты: [test_every_written_notice_code_is_registered](../../../tests/test_pages/test_notices_channel.py#L401), [test_no_registered_notice_code_is_orphaned](../../../tests/test_pages/test_notices_channel.py#L419), [test_every_notice_code_lands_with_its_words_on_the_main_shell](../../../tests/test_pages/test_notices_channel.py#L541), [test_every_notice_code_lands_with_its_words_on_the_auth_shell](../../../tests/test_pages/test_notices_channel.py#L569), [test_saving_the_profile_finally_tells_the_person_it_worked](../../../tests/test_pages/test_notices_channel.py#L616)
  - [Контекст исходного плана](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-06-PLAN.md#L204-L259)

- `.planning/phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-06-PLAN.md#1` — `partially-enforced` — `c4c4d144f990` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L278) · [План](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-06-PLAN.md#L63)
  - Поведение: Ошибка заполнения остаётся у поля, общей области допустима пустая очистка прежнего исхода.
  - Проверяется: Неверный номер даёт 422 с эхом и локальным текстом на обоих путях, общий блок не сообщает об исходе. После успешного POST следующий 422 несёт только пустую подмену содержимого вежливой области.
  - Правило: test_an_invalid_number_answers_422_with_the_echo_on_both_transports; test_a_422_htmx_answer_clears_the_previous_notice
  - Место: tests/test_pages/test_account_phone_form.py:298; tests/test_pages/test_account_phone_form.py:357
  - Остаток: Доказаны конкретные ветки формы номера. Нет полного контроля всех форм и срабатывания браузерной очистки после каждого отказа.
  - Тесты: [test_an_invalid_number_answers_422_with_the_echo_on_both_transports](../../../tests/test_pages/test_account_phone_form.py#L298), [test_a_422_htmx_answer_clears_the_previous_notice](../../../tests/test_pages/test_account_phone_form.py#L357)
  - [Контекст исходного плана](../../milestones/v2.1-phases/08-fundament-otveta-kanal-uvedomleniy-paket-geytov-i-denezhnyy/08-06-PLAN.md#L277-L335)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-12-PLAN.md#2` — `partially-enforced` — `4f132d5d7225` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L801) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-12-PLAN.md#L54)
  - Поведение: Форма блокировки в блоке действий отправляется без панели подтверждения, соседние панели остаются отдельными.
  - Проверяется: Тест POST блокировки берёт блок до первого OOB-узла, утверждает form action блокировки, новое состояние и отсутствие role=dialog в ответе. Гейт запрещает прямые атрибуты hx-confirm в шаблонах. Форма ответа и исходные панели разных действий не смешиваются.
  - Правило: test_block_toggle_over_htmx_refreshes_every_place_of_the_state; test_no_template_carries_hx_confirm
  - Место: tests/test_pages/test_admin_panel.py:3081; tests/test_templates/test_confirmation_panel_invariants.py:563
  - Остаток: Не проверено отсутствие обработчика, открывающего существующий внешний диалог при клике на форму блокировки в браузере.
  - Тесты: [test_block_toggle_over_htmx_refreshes_every_place_of_the_state](../../../tests/test_pages/test_admin_panel.py#L3081), [test_no_template_carries_hx_confirm](../../../tests/test_templates/test_confirmation_panel_invariants.py#L563)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-12-PLAN.md#L218-L255)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-13-PLAN.md#2` — `partially-enforced` — `4f132d5d7225` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L804) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-13-PLAN.md#L52)
  - Поведение: Тумблеры блокировки и бесплатного доступа работают сразу, без открытия панели подтверждения.
  - Проверяется: Два POST над посеянным пользователем проверяют состоявшееся изменение, новый текст кнопки и отсутствие role=dialog в ответе htmx. Обычный POST выполняет обратное действие.
  - Правило: test_block_toggle_over_htmx_refreshes_every_place_of_the_state; test_free_access_toggle_over_htmx_refreshes_the_access_tile
  - Место: tests/test_pages/test_admin_panel.py:3081; tests/test_pages/test_admin_panel.py:3174
  - Остаток: Тесты вызывают маршруты напрямую. Они не утверждают отсутствие промежуточного подтверждения при щелчке по первоначально отрисованной кнопке.
  - Тесты: [test_block_toggle_over_htmx_refreshes_every_place_of_the_state](../../../tests/test_pages/test_admin_panel.py#L3081), [test_free_access_toggle_over_htmx_refreshes_the_access_tile](../../../tests/test_pages/test_admin_panel.py#L3174)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-13-PLAN.md#L173-L207)

- `.planning/phases/11-massovyy-perevod-razdelov-pisma/11-21-PLAN.md#1` — `partially-enforced` — `c79ea91fce51` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L828) · [План](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-21-PLAN.md#L63)
  - Поведение: Базовое правило .form-busy единственно и не объявляет position.
  - Проверяется: Проверка панели отвергает position в базовом объявлении, селектор без области и класс области на форме панели. Разбор сохраняет последнее правило для совпавшего точного селектора.
  - Правило: test_the_confirmation_panel_indicator_keeps_its_accepted_place
  - Место: tests/test_templates/test_htmx_markup_gates.py:5661
  - Остаток: Отдельного запрета на второе объявление с тем же точным селектором нет. Цикл может заменить сохранённое тело последним совпадением.
  - Тесты: [test_the_confirmation_panel_indicator_keeps_its_accepted_place](../../../tests/test_templates/test_htmx_markup_gates.py#L5661)
  - [Контекст исходного плана](../../milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-21-PLAN.md#L256-L268)

## Историческая совместимость рендера подтверждения

- Серьёзность: Умеренная
- Последствия: Регрессия умолчания общего макроса могла затронуть пятнадцать экранов за пределами пилота. Фаза 10 впоследствии целенаправленно перевела эти места на HTMX.
- Обоснование: Последняя группа отражает историческую границу побайтового сравнения. Обе исходные записи имеют одинаковый эффект и сохраняют отдельные тождества.

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-02-PLAN.md#0` — `unresolved` — `c94339533aa2` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L298) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-02-PLAN.md#L52)
  - Поведение: Вызовы modal() без опций в остальных пятнадцати местах сохраняют побайтовый рендер до 09-02.
  - Причина: правила нет
  - Поиск: 09-02, задача 1 → test_components.py, test_account_groups.py и гейты разметки. rg -n 'байт.*байт|byte.for.byte|modal.*(default|render|snapshot)|PANEL_SENDING_STATE_ATTRS' tests — изучено прямое рендерное правило макроса.
  - Результат поиска: Тест test_the_panel_hands_the_sending_state_to_every_call_site требует положительные htmx-атрибуты на рендере без опций после перевода Фазой 10. Упоминание прежней совместимости сохранилось в докстринге, а сравнения с прежними байтами или проверки всех пятнадцати рендеров нет.
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-02-PLAN.md#L224-L362)

- `.planning/phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-05-PLAN.md#1` — `unresolved` — `9ccf81e6cc42` — [Реестр](../../milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml#L312) · [План](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-05-PLAN.md#L52)
  - Поведение: Введение поля на одном экране не меняет байты рендера остальных пятнадцати вызовов modal() без опций.
  - Причина: правила нет
  - Поиск: 09-05, задача 1 → ожидаемое добавление поля на пилоте. rg -n 'байт.*байт|byte.for.byte|modal.*(default|snapshot)|PANEL_SENDING_STATE_ATTRS' tests/test_templates tests/test_pages — проверены прямой рендер и тест зависимости свойств от макроса.
  - Результат поиска: Текущий прямой рендер без аргументов должен включать hx-post, hx-swap, индикатор и гард, согласно test_the_panel_hands_the_sending_state_to_every_call_site. Тестов сравнения прежних байтов для этих вызовов не найдено.
  - [Контекст исходного плана](../../milestones/v2.1-phases/09-pilot-na-account-groups-skvoznoy-kontrakt-formy/09-05-PLAN.md#L456-L485)
