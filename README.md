# АРМ учёта производственных задач

REST-сервис курсового проекта Баландина Артёма Александровича по МДК 05.03 «Тестирование информационных систем». Сервис ведёт подразделения, сотрудников и задачи предприятия, разграничивает доступ по ролям и формирует отчёты Word и Excel.

## Первый этап · FastAPI

1. Распакуйте проект и откройте PowerShell в корне.
2. Выполните `cd .\07_final_api`.
3. Следуйте [инструкции запуска](07_final_api/README.md). Понадобятся Python 3.12 и PostgreSQL 17. Для PostgreSQL можно использовать Docker Desktop.

При обновлении старого проекта перенесите свои настройки в `07_final_api/.env.local`. Если БД уже работала в Docker, сохраните старое имя проекта Compose через `$env:COMPOSE_PROJECT_NAME` перед запуском. Найти его можно командой `docker compose ls -a`. Это позволит подключить прежний том с данными.

## Материалы

- [Пояснительная записка для Word 2007 (.doc)](docs/coursework/PZ_Balandin_Word2007.doc)

- [Записка Word](docs/coursework/Пояснительная_записка.docx) · [PDF](docs/coursework/Пояснительная_записка.pdf) · [Требования](docs/coursework/REQUIREMENTS.md)
- [Руководство пользователя](docs/guides/USER_GUIDE.md) · [Описание API v1 и v2](docs/api/API.md)
- [Схемы](docs/diagrams/README.md) · [Словарь данных](docs/database/DATA_DICTIONARY.md)
- [Тестирование](docs/testing/INDEX.md) · [Карточки в Word](docs/testing/TEST_CASES.docx)
- [Все материалы](docs/README.md)
