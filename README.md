# SG Record Backend

A Simple Spotify Architecture with Django REST API backed by PostgreSQL, Redis, Celery, and Sentry error monitoring. The Docker Compose configuration is for local development.

## Requirements

- Docker Engine and the Docker Compose plugin
- Python 3.12 for running tests locally

## Configure environment

Create a root-level `.env` file with the required settings:

```dotenv
DATABASE_NAME=sg_record
DATABASE_USER=sg_record
DATABASE_PASSWORD=<local-database-password>
DJANGO_SECRET_KEY=<base64-encoded-secret>
```

Generate a secret for `DJANGO_SECRET_KEY`:

```sh
python3 -c 'import base64, secrets; print(base64.b64encode(secrets.token_urlsafe(50).encode()).decode())'
```

Copy the output into `.env`. The value is Base64-encoded, not encrypted. Keep
it private and stable between restarts; never commit it.

Older repository revisions contained a hardcoded Django signing key. Treat
that historical key as compromised: use a newly generated value in every
environment and rotate it if a deployment may have used the old one. Changing
the key invalidates sessions and JWTs signed with it. Updating the current
settings file does not remove secrets from Git history; history cleanup needs
to be coordinated with everyone who has cloned the repository.

The backend and Celery worker load `.env`. These additional variables are
optional unless your local configuration uses the associated feature:

| Variable | Purpose |
| --- | --- |
| `DATABASE_HOST`, `DATABASE_PORT` | Database connection; Compose sets these for the backend |
| `USER_ACTIVATION_DELAY_MIN` | Delay before account activation after failed logins |
| `MAX_NUMBER_OF_FAILED_LOGIN_ATTEMPTS` | Failed-login threshold |
| `STRIPE_PUBLISHABLE_KEY`, `STRIPE_SECRET_KEY` | Stripe integration |
| `DEFAULT_FROM_EMAIL` | Sender address for outgoing email |
| `SENTRY_DSN` | Enable Sentry error reporting for Django, Celery, and `ERROR`-level logs |
| `SENTRY_ENVIRONMENT`, `SENTRY_RELEASE` | Optional Sentry environment and release labels |
| `ARTIST_AUDIO_UPLOAD_MAX_BYTES` | Maximum original audio upload size |
| `USE_S3_STORAGE` | Enable S3-compatible object storage |
| `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_REGION_NAME` | S3 bucket settings |
| `AWS_S3_ENDPOINT_URL` | DigitalOcean Spaces or other S3 endpoint |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | S3 credentials |
| `AUDIO_CDN_URL` | Optional CDN origin for audio delivery |

Store secret values in `.env` or a secret manager, not in source control.
Sentry reporting is disabled when `SENTRY_DSN` is unset.

## Start the application

Build the image and start the services:

```sh
docker compose up -d --build
```

Check service status:

```sh
docker compose ps
```

The API is available at [http://localhost:9000](http://localhost:9000).
The backend waits for PostgreSQL, applies migrations, and then starts Django's
development server. Celery starts after PostgreSQL and Redis are healthy.

PostgreSQL is available to host tools at `127.0.0.1:5435`; containers connect
to `psql_db:5432`. Redis is available to Compose services only and is not
published on a host port.

Follow backend and worker logs:

```sh
docker compose logs -f sg_backend sg_celery
```

Stop the services while retaining the PostgreSQL data volume:

```sh
docker compose down
```

## API documentation

With Django `DEBUG` enabled, these local endpoints provide API documentation:

- Swagger UI: [http://localhost:9000/api/docs/](http://localhost:9000/api/docs/)
- ReDoc: [http://localhost:9000/api/redoc/](http://localhost:9000/api/redoc/)
- OpenAPI JSON: [http://localhost:9000/api/swagger.json/](http://localhost:9000/api/swagger.json/)

The schema is generated from API views, serializers, and endpoint docstrings.
These routes are disabled when `DEBUG` is false.

Artist song, album, upload, processing, publishing, and dashboard details are
documented in [docs/artist-song-api.md](docs/artist-song-api.md).

## Run tests with pytest

Create and activate a local virtual environment, then install development and
test dependencies:

```sh
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

Set a temporary key for the test process. This does not change `.env`:

```sh
export DJANGO_SECRET_KEY="$(python -c 'import base64, secrets; print(base64.b64encode(secrets.token_urlsafe(50).encode()).decode())')"
```

Run the full suite:

```sh
python -m pytest
```

Run only the `user` tests:

```sh
python -m pytest tests/user/
```

Run an individual test module:

```sh
python -m pytest tests/user/test_api_urls.py
python -m pytest tests/user/test_factories.py
python -m pytest tests/user/test_wait_for_db.py
```

Useful pytest options:

```sh
python -m pytest -v
python -m pytest -k "swagger"
```

Tests live under `tests/`. `tests/factories.py` defines Factory Boy factories
that are exposed as pytest fixtures. The current suite covers API route
resolution, Swagger and ReDoc endpoints, user factory defaults, and database
connection retry behavior; it does not require a live database.

Run the lint checks for the artist song feature and its tests:

```sh
python -m ruff check song tests/sg_app/test_artist_song_api.py
python -m ruff format --check song tests/sg_app/test_artist_song_api.py
```

## Development and production

The Compose setup uses Django's development server and is not a production
deployment configuration. Before production deployment, configure production
settings such as `DEBUG`, `ALLOWED_HOSTS`, HTTPS, and secret management.