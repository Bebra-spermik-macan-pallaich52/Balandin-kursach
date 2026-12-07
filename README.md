# АРМ учёта производственных задач

REST-сервис курсового проекта Баландина Артёма Александровича по МДК 05.03 «Тестирование информационных систем». Сервис ведёт подразделения, сотрудников и задачи предприятия, разграничивает доступ по ролям и формирует отчёты Word и Excel.

- [Пояснительная записка](docs/coursework.docx)
- [Справочник API, роли и примеры](docs/api.md)
- [Сопоставление с заданием и образцом](docs/comparison.md)
- [Результаты проверок](docs/api-verification.md)
- [ER-диаграмма](docs/erd.svg) и [словарь данных](docs/data_dictionary.md)

## Запуск на Windows в PowerShell

Нужны Python 3.11+ (рекомендуется 3.12) и запущенный Docker Desktop. Откройте PowerShell **в папке проекта**, где находятся `requirements.txt` и `compose.yaml`. Выполняйте блоки по порядку в одном окне. При ошибке остановитесь на этом шаге.

### 1. Создайте виртуальное окружение и установите зависимости

```powershell
python --version
python -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements.txt
```

Если Windows открывает Microsoft Store или не находит `python`, попробуйте `py -3.12 --version` и `py -3.12 -m venv .venv`. Если обе команды недоступны, установите [Python для Windows](https://www.python.org/downloads/windows/) с добавлением в PATH, затем откройте новое окно PowerShell. Если проект уже запускался и окружение существует, можно сразу использовать `$py`. Активировать окружение отдельной командой не требуется.

### 2. Создайте настройки и запустите PostgreSQL 17

```powershell
if (-not (Test-Path .env.local)) {
    $dbPassword = & $py -c "import secrets; print(secrets.token_hex(24))"
    if ($LASTEXITCODE -ne 0) { throw 'Не удалось создать пароль PostgreSQL.' }
    $jwtSecret = & $py -c "import secrets; print(secrets.token_urlsafe(48))"
    if ($LASTEXITCODE -ne 0) { throw 'Не удалось создать JWT-секрет.' }
    (Get-Content .env.example -Raw).Replace('CHANGE_POSTGRES_PASSWORD', $dbPassword).Replace('CHANGE_JWT_SECRET', $jwtSecret) |
        Set-Content -Path .env.local -Encoding ascii
}
docker compose --env-file .env.local up -d --wait db
```

При первом запуске контейнер создаст основную базу `balandin`. Отдельная база для тестов создаётся на шаге ниже. На компьютере PostgreSQL доступен на порту **55433**. Сохраняйте `.env.local` вместе с локальной настройкой проекта. При повторном запуске он нужен для подключения к уже созданной БД. Переменные текущего окна PowerShell имеют приоритет над `.env.local`, затем сервис использует `.env` для недостающих значений.

Если у вас уже есть PostgreSQL 17 и вы хотите использовать его, пропустите запуск Docker. Создайте пустые базы для проекта и тестов, затем укажите собственные `DATABASE_URL` и `TEST_DATABASE_URL` в `.env.local`. Формат адреса: `postgresql+psycopg://пользователь:пароль@127.0.0.1:5432/имя_базы`. Спецсимволы пароля в URL кодируются. Для входа нужен случайный `JWT_SECRET`, созданный командой выше.

### 3. Примените миграции и создайте первого администратора

```powershell
& $py -m alembic upgrade head
& $py -m alembic check
& $py -m scripts.bootstrap_admin admin admin@example.test Иванов Иван +70000000000
```

Последнюю команду выполняйте один раз на новой базе. Она попросит ввести и подтвердить пароль длиной **12–128 символов**. При вводе символы не отображаются. Для входа используйте логин `admin` и этот пароль.

### 4. Запустите FastAPI и проверьте вход

```powershell
& $py -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Оставьте PowerShell открытым. В браузере откройте [Swagger](http://127.0.0.1:8000/docs).

1. Вызовите **GET /api/v1/health** через **Try it out → Execute**. Ожидаемый ответ — `{"status":"ok","database":"ok"}`.
2. В **POST /api/v1/auth/login** передайте `{"username":"admin","password":"ваш пароль"}` и скопируйте значение `access_token` из ответа.
3. Нажмите **Authorize**, вставьте только токен и вызовите **GET /api/v1/auth/me**. Ожидаемая роль — `admin`.
4. Для проверки файла вызовите **GET /api/v1/reports/headcount/xlsx**.

Если порт 8000 занят другим приложением, используйте `--port 8002` и откройте [Swagger на порту 8002](http://127.0.0.1:8002/docs). Если Docker сообщает, что не может подключиться к движку, откройте Docker Desktop и дождитесь его запуска. При ошибке аутентификации PostgreSQL проверьте, что `.env.local` соответствует паролю существующей БД, а прежние переменные подключения не заданы в PowerShell.

### Учётные записи, тесты и остановка

Обычную карточку сотрудника создайте через Swagger под администратором. Затем используйте её ID. Пример для сотрудника с ID 2:

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m scripts.create_account 2 worker --role employee
```

Доступные роли — `admin`, `director`, `department_head`, `employee`. Команда `& $py -m scripts.seed_demo` добавляет учебные данные по желанию. Созданные ею учебные аккаунты отключены.

Если используете Docker, подготовьте отдельную базу для тестов. При повторном запуске этот блок проверит, существует ли база.

```powershell
$testDb = docker compose --env-file .env.local exec -T db psql -X -U balandin -d balandin -Atc "SELECT 1 FROM pg_database WHERE datname = 'balandin_test'"
if ($LASTEXITCODE -ne 0) { throw 'Не удалось проверить тестовую базу.' }
if ($testDb -ne '1') {
    docker compose --env-file .env.local exec -T db createdb -U balandin balandin_test
    if ($LASTEXITCODE -ne 0) { throw 'Не удалось создать тестовую базу.' }
}
```

Запустите тесты из папки проекта при работающей PostgreSQL:

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements-dev.txt
& $py -m pytest -q
```

Тесты используют временные схемы в `balandin_test`. Для остановки API нажмите **Ctrl+C**. Команда `docker compose --env-file .env.local stop db` останавливает БД с сохранением данных.

## Linux и облачная среда

На Linux можно выполнить тот же порядок, используя `python3 -m venv .venv` и `.venv/bin/python`. Настройки можно создать из `.env.example`, подставив одинаковый пароль в три места и случайный JWT-секрет.

В подготовленной облачной среде задайте `JWT_SECRET` и запустите `/workspace/.balandin-dev/run serve` на порту 3000. Полный набор тестов в этой среде запускается командой `/workspace/.balandin-dev/run test`.
