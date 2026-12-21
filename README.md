# tg-ai-publisher

A FastAPI application with PostgreSQL configuration and a health-check endpoint.

## Docker Compose

Requirements: Docker Engine and Docker Compose.

Copy the example environment file and set the PostgreSQL credentials:

```bash
cp .env.example .env
```

Start the API and PostgreSQL:

```bash
docker compose up --build
```

The API is available at <http://localhost:8001>. Interactive API documentation is available at <http://localhost:8001/docs>, and the OpenAPI schema at <http://localhost:8001/openapi.json>.

Compose reads `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB` from `.env` for PostgreSQL and the API. The API connects to the database using the Compose service hostname `postgres`. These credentials are for local development only.

Apply the database schema from a separate terminal after starting Compose:

```bash
docker compose exec api alembic upgrade head
```

PostgreSQL applies these values only when initializing an empty data volume. If the `postgres_data` volume already exists, keep `.env` values matching the existing database; changing them does not update its user or password. Do not remove the volume unless you intend to delete its data.

The health endpoint confirms that the API responds; it does not check the database connection.

## Local development

Requirements: Python 3.14 or newer, [uv](https://docs.astral.sh/uv/), and Docker Compose for PostgreSQL.

1. Copy `.env.example` to `.env` and set the PostgreSQL username, password, and database. The application defaults to `localhost` when connecting from your host machine. If `.env` contains `DATABASE_URL`, it takes precedence over the separate `POSTGRES_*` settings.
2. Install project dependencies:

   ```bash
   uv sync
   ```

3. Start PostgreSQL:

   ```bash
   docker compose up -d postgres
   ```

4. Apply the database schema:

   ```bash
   uv run alembic upgrade head
   ```

5. Start the API:

   ```bash
   uv run uvicorn app.main:app --reload
   ```

The locally running API listens on port `8000`. Stop the database with `docker compose down`; the `postgres_data` volume is preserved.

## API

The currently available endpoint is `GET /api/health`:

```bash
curl http://localhost:8001/api/health
```

Expected response:

```json
{"status":"ok"}
```

Use port `8000` instead when running the API locally outside Compose.

## Tests

Run the test suite with:

```bash
uv run pytest
```