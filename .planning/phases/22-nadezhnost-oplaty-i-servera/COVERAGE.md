No external API integration: the phase adds a dedicated thread pool, deadline, and HTTP timeout to the existing YooKassa payment call, and moves Docker control behind internal Celery tasks.
