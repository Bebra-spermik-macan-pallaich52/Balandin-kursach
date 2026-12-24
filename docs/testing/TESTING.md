# Отчёт о проверке первого этапа

Среда — Python 3.12.14, PostgreSQL 17, FastAPI 0.168.1, pytest 9.2.0. Перед запуском подготовьте отдельную тестовую базу по [инструкции](../guides/DEPLOYMENT.md).

В PowerShell из каталога 07_final_api выполните команды ниже. Они обновят файлы JUnit.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements-dev.txt
& $py -m pytest -q tests --cov=app --cov-report=term-missing --cov-fail-under=80 --junitxml=../docs/testing/junit-app.xml
& $py -m pytest -q tests_http --junitxml=../docs/testing/junit-http.xml
```

| Набор | Пройдено | Ошибок | Пропусков | Протокол |
|---|---:|---:|---:|---|
| TestClient с PostgreSQL | 61 | 0 | 0 | [JUnit](junit-app.xml) |
| HTTP через Uvicorn | 6 | 0 | 0 | [JUnit](junit-http.xml) |

Покрытие строк app в первом наборе — 96,41 % (912 из 946). [Детализация по модулям](coverage.txt). В контрольном прогоне предупреждений не было. Alembic check не обнаружил расхождений модели со схемой.

При повторной проверке TC_API_15 сервер вернул 409 при удалении подразделения с сотрудником. Проверка ссылок выполняется до удаления. TC_API_13 подтверждает удаление свободного подразделения с кодом 204.
