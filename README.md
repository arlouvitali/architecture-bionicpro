# architecture-bionicpro

- Задание 1, задача 1: архитектурные изменения для SSO, внешних IdP и отчётного контура описаны в `BionicPRO_C4_model.drawio.xml`.
- Задание 1, задача 2: PKCE реализован в `frontend/src/App.tsx`, `frontend/src/components/ReportPage.tsx`, `frontend/public/silent-check-sso.html` и `keycloak/realm-export.json`.
- Задание 2, задача 1: архитектура ETL, ClickHouse и `/reports` также отражена в `BionicPRO_C4_model.drawio.xml`.
- Задание 2, задача 2: Airflow DAG и расписание находятся в `airflow/dags/reports_etl.py`, схемы источников и витрины — в `crm/init`, `telemetry/init`, `clickhouse/init`.
- Задание 2, задача 3: backend API реализован в `reports-api/app`.
- Задание 2, задача 4: ограничение доступа к своему отчёту реализовано в `reports-api/app/auth.py` и `reports-api/app/main.py`.
- Задание 2, задача 5: UI-кнопка запроса отчёта и отображение результата реализованы в `frontend/src/components/ReportPage.tsx`.

## Быстрый запуск

```bash
docker compose up --build
```

## Тестовые пользователи

- `prothetic1 / prothetic123`
- `prothetic2 / prothetic123`
- `prothetic3 / prothetic123`

