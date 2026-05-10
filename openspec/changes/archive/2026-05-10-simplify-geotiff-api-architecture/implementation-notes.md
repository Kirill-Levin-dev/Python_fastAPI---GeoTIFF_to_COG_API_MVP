## Baseline

- `pytest` outside the project virtualenv failed because SQLAlchemy was not installed in that interpreter.
- `.venv/bin/pytest` ran the suite with 12 passing tests and 1 pre-existing failure:
  `test_cog_access_is_owner_and_status_gated` failed because the fake storage method name did not match the production TiTiler URL method.

## Module Responsibilities

- `app/main.py`: FastAPI app wiring, dependency resolution, and HTTP error translation.
- `app/auth_service.py`: registration and login workflows without changing password or JWT semantics.
- `app/file_service.py`: owner-scoped file lookup and file response mapping.
- `app/upload_service.py`: upload initiation and completion workflows, status transitions, raster validation, and queue handoff.
- `app/cog_service.py`: COG access gating and TiTiler-backed access URL selection.
- `app/processing_service.py`: durable COG processing workflow used by the RQ worker entrypoint.
- `app/titiler.py`: TiTiler URL construction from configured runtime settings.
- `app/storage.py`: MinIO object operations and presigned upload URL generation.
- `app/queue.py`: Redis-backed RQ queue construction and enqueueing.
- `app/raster.py`: raster validation and COG generation through rasterio.
- `app/config.py`: environment-backed runtime settings.
- `app/db.py`: SQLAlchemy engine, session factory, and FastAPI database dependency.
- `app/models.py`: SQLAlchemy persistence model and status constants.
- `app/schemas.py`: Pydantic request and response schemas.
- `app/security.py`: password hashing, JWT creation/validation, and current-user dependency.

## Docker Compose Smoke Flow

`docker compose --env-file .env.example config` was run to validate that the
Compose file renders with externalized credentials.

Full service startup and end-to-end COG generation were not run in this session
because they require replacing `.env.example` placeholders with local secrets,
building images, starting Docker services, and pulling runtime images if they
are not already available.

Manual smoke flow:

1. Copy `.env.example` to `.env` and replace every `replace_me_*` value.
2. Run `docker compose up --build`.
3. Call `GET http://localhost:8000/health`.
4. Register and log in through the API.
5. Initiate an upload and PUT a GeoTIFF to the returned MinIO signed URL.
6. Complete the upload through the API and wait for worker processing.
7. Read file status until processing is `succeeded`.
8. Call the API COG access route and confirm the authorized TiTiler-backed response is available.
