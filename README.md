# Caregiver API

Django + DRF application for managing caregiver visits to patients.

## Tech Stack

- Django 5.2 + Django REST Framework
- Authentication: Simple JWT
- Database: PostgreSQL
- Background tasks: Celery + Redis
- Containerization: Docker Compose

## Quick Start (Docker)

> **Note:** A `.env` file is required. Use `.env.example` as a template.

```bash
cp .env.example .env
docker-compose up --build -d
docker-compose exec web python manage.py createsuperuser
```

Open http://localhost:8000/admin/ to create test data (users, duties).

## API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| POST | `/api/token/` | Obtain JWT token |
| POST | `/api/token/refresh/` | Refresh JWT token |
| GET | `/api/visits/` | List visits (paginated, filterable) |
| POST | `/api/visits/` | Create visit |
| GET | `/api/visits/{id}/` | Retrieve visit |
| PATCH | `/api/visits/{id}/` | Update visit |
| DELETE | `/api/visits/{id}/` | Soft delete visit |
| GET | `/api/visits/unfinished/?caregiver_id=X` | Unfinished visits/duties count |

### Filters and sorting

- `?status=scheduled` - filter by status
- `?caregiver=1` - filter by caregiver ID
- `?patient=2` - filter by patient ID
- `?start_date_from=2024-01-01T00:00:00Z` - filter by start date
- `?ordering=start_date_time` - sort (prefix with `-` for descending)
- `?limit=10&offset=0` - pagination

## Postman

Import `postman_collection.json` into Postman to test all endpoints. Run "Get JWT Token" first to authenticate.

## Running Tests

```bash
docker-compose exec web python manage.py test
```

## Celery

Celery is used for a periodic task that marks overdue scheduled visits as missed (runs every 5 minutes). In Docker, celery-worker and celery-beat services start automatically.

## FastAPI Microservice

The `/api/visits/unfinished/` endpoint is read-only and performs aggregation queries, making it a good candidate for extraction into a lightweight FastAPI microservice as the system grows. FastAPI with an async database driver (e.g. `asyncpg`) handles high concurrent polling load more efficiently by not blocking threads while waiting for database responses. As the system evolves, this service could expand into a full reporting/analytics microservice (e.g. caregiver workload stats, duty completion rates, weekly missed visit reports). The service could connect to a read replica to avoid additional load on the primary database, and be organized following clean architecture principles to separate business logic, data access, and the API layer.
