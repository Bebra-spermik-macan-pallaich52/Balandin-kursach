# АРМ учёта производственных задач

REST-сервис курсового проекта Баландина Артёма Александровича по МДК 05.03 «Тестирование информационных систем». Сервис ведёт подразделения, сотрудников и задачи предприятия, разграничивает доступ по ролям и формирует отчёты Word и Excel.

- [Пояснительная записка](docs/coursework.docx)
- [Справочник API, роли и примеры](docs/api.md)
- [Сопоставление с заданием и образцом](docs/comparison.md)
- [Результаты проверок](docs/api-verification.md)
- [ER-диаграмма](docs/erd.svg) и [словарь данных](docs/data_dictionary.md)

## Развёртывание

Нужны Python 3.11+ и PostgreSQL 17. Создайте пользователя PostgreSQL с правами владельца двух пустых баз, например `balandin` и `balandin_test`. Тесты создают и удаляют временные схемы только в тестовой базе.

Задайте собственные адреса подключения в `DATABASE_URL` и `TEST_DATABASE_URL`, а также случайный секрет `JWT_SECRET` длиной от 32 байт. Сервис сначала читает переменные процесса, затем локальный `.env`. Используйте `postgresql+psycopg://ПОЛЬЗОВАТЕЛЬ:ПАРОЛЬ@127.0.0.1:5432/ИМЯ_БАЗЫ`. Спецсимволы пароля в URL кодируются. Для работы на учебной базе храните локальные значения вне репозитория.

Команды для Bash из корня проекта:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
export JWT_SECRET="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(48))')"
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m scripts.bootstrap_admin admin admin@example.test Иванов Иван +70000000000
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

В PowerShell используйте `python -m venv .venv` и путь `.\.venv\Scripts\python.exe`. Для переменных используйте `$env:DATABASE_URL`, `$env:TEST_DATABASE_URL` и `$env:JWT_SECRET`. При смене JWT-секрета существующие токены перестают действовать.

`bootstrap_admin` создаёт первого администратора со служебным отделом и карточкой сотрудника. Команда запрашивает пароль дважды без отображения. Создайте остальных сотрудников через Swagger, затем свяжите их карточки с учётными записями. Пример для сотрудника с ID 2:

```bash
.venv/bin/python -m scripts.create_account 2 worker --role employee
```

Роли для этой команды: `admin`, `director`, `department_head`, `employee`. При наличии готовой карточки первого администратора используйте `create_account` вместо `bootstrap_admin`. Для учебных данных есть `python -m scripts.seed_demo`. Учебные аккаунты, созданные наполнением, отключены.

## Быстрая проверка

1. Откройте Swagger на локальном сервере по пути `/docs`. Вызовите `GET /api/v1/health`. Ответ содержит `"database":"ok"`, когда миграции применены.
2. Выполните `POST /api/v1/auth/login` с логином и паролем. Введите значение `access_token` в **Authorize**, затем вызовите `GET /api/v1/auth/me`.
3. Администратор может выгрузить списочную численность через `GET /api/v1/reports/headcount/xlsx`.
4. Для полного прогона выполните `.venv/bin/python -m pytest -q` с отдельной тестовой базой.

В облачной среде с подготовленным помощником сервис запускается командой `/workspace/.balandin-dev/run serve` на порту 3000. Для проверки входа перед запуском задайте `JWT_SECRET`. Для создания администратора в той же БД используйте отдельную команду из каталога проекта:

```bash
IFS='=' read -r key pg_password < /workspace/.balandin-dev/postgres.env
DATABASE_URL="postgresql+psycopg://postgres:${pg_password}@127.0.0.1:55432/balandin" \
  .venv/bin/python -m scripts.bootstrap_admin admin admin@example.test Иванов Иван +70000000000
unset pg_password
```
