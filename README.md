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

### Health check

`GET /api/health` confirms that the API responds; it does not check the database connection:

```bash
curl http://localhost:8001/api/health
```

Expected response:

```json
{"status":"ok"}
```

Use port `8000` instead when running the API locally outside Compose.

### Sources

The source API supports RSS feeds (`type: "rss"`) and Telegram channels (`type: "tg"`). Source URLs must be unique. Telegram identifiers such as `@example_channel` are accepted.

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/sources/` | List sources |
| `POST` | `/api/sources/` | Create a source (`201 Created`) |
| `GET` | `/api/sources/{source_id}` | Get a source |
| `PUT` | `/api/sources/{source_id}` | Replace all editable fields |
| `PATCH` | `/api/sources/{source_id}` | Update the provided fields |
| `DELETE` | `/api/sources/{source_id}` | Delete a source (`204 No Content`) |

Example:

```bash
curl -X POST http://localhost:8001/api/sources/ \
  -H 'Content-Type: application/json' \
  -d '{"type":"rss","name":"Example feed","url":"https://example.com/rss"}'
```

Missing source IDs return `404 Not Found`; attempting to create or update a duplicate URL returns `409 Conflict`. Invalid fields return `422 Unprocessable Entity`.

### Keywords

Keywords can be managed independently through the following endpoints:

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/keywords/` | List keywords |
| `POST` | `/api/keywords/` | Create a keyword (`201 Created`) |
| `PATCH` | `/api/keywords/{keyword_id}` | Update a keyword |
| `DELETE` | `/api/keywords/{keyword_id}` | Delete a keyword (`204 No Content`) |

Keyword uniqueness is case-insensitive, including Unicode case folding. A duplicate word returns `409 Conflict`; a missing ID returns `404 Not Found`, and invalid input returns `422 Unprocessable Entity`.

The keyword matching helper recognizes whole-word Ukrainian inflections using the Ukrainian `pymorphy3` dictionary, including words with apostrophes and hyphens. It normalizes keyword case and whitespace for caching, escapes regex metacharacters, and falls back to case-insensitive exact matching for unknown words and other languages. Empty keywords or text do not match. This helper is not yet connected to news filtering.

## Tests

Run the test suite with:

```bash
uv run pytest
```