# Работа с АРМ через API

После [запуска](DEPLOYMENT.md) откройте [Swagger v2](http://127.0.0.1:8000/api/v2/docs). Вызовите POST /api/v2/auth/login и вставьте значение access_token в Authorize. При смене роли нажмите Logout и войдите с другой учётной записью. Все пути ниже указаны относительно /api/v2.

## Администратор

Создайте отдел через POST /departments. Сохраните его id и передайте как department_id в POST /employees. Заполните ФИО, должность и контакты. Для закрытых полей используйте PUT /employees/{id}/personal-data. Состав и форматы полей указаны в Schema. Используйте вымышленные учебные данные. Для отчёта о численности скачайте GET /reports/headcount/docx или GET /reports/headcount/xlsx.

## Руководитель

В GET /employees введите фамилию в last_name. Передайте id найденного сотрудника как assignee_id вместе с department_id и title в POST /tasks. Для срока due_at укажите смещение часового пояса. В GET /tasks оставьте фильтры пустыми для общего списка, выберите overdue=true для просроченных или status_code=done для завершённых.

После проверки результата отправьте PATCH /tasks/{id} с телом `{"status_code":"done"}`. Проверьте GET /tasks/{id}/history. Для отчёта вызовите GET /reports/departments/{id}/tasks/xlsx с параметрами year и month. Уберите month для годового отчёта. Диаграмма по сотруднику доступна через GET /reports/employees/{id}/progress.xlsx с параметром year.

## Работник

В GET /board найдите назначенную задачу в колонке new. Отправьте PATCH /tasks/{id} с телом `{"status_code":"in_progress"}`. Повторно запросите доску. Карточка переместится в in_progress. Выполнение подтверждает руководитель.

## Консольный клиент

Во втором окне PowerShell из 07_final_api выполните `.\.venv\Scripts\python.exe -m client.main board`. Пароль вводится скрыто. Вместо board используйте me для профиля, tasks для списка или history --task 15 для истории, заменив 15 на доступный ID.

Код 401 означает, что требуется вход, 403 — недостаточно прав, 404 — запись отсутствует или скрыта. При 409 проверьте связи и уникальность, при 422 изучите поле detail в ответе.
