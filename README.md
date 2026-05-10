# pix4d-geotiff-cog-api

FastAPI MVP for authenticated GeoTIFF uploads to MinIO via short-lived signed URLs, asynchronous conversion to Cloud Optimized GeoTIFFs (COGs), and TiTiler-backed access to the resulting COGs through the API authorization boundary.

## What This Service Does

1. **User auth (JWT)**: users can register and log in to obtain a bearer token.
2. **Direct uploads to object storage**: the API issues a **short-lived signed MinIO upload URL** so the client uploads bytes directly to MinIO (not through the API).
3. **Completion + validation**: the client calls an authenticated completion endpoint; the API verifies ownership, checks the object exists, and validates the uploaded raster.
4. **Async processing**: a Redis-backed RQ worker converts the uploaded GeoTIFF into a COG and stores it in MinIO.
5. **COG access via API**: the client accesses TiTiler-backed output **through the API**, which enforces authentication + ownership + “processing succeeded”.

## Local Run (Docker Compose)

### Prereqs

- Docker + Docker Compose

### Configure Environment

Create a `.env` file from `.env.example` and fill values:

- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`
- `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD`
- `MINIO_PRESIGNED_ENDPOINT` (host-side endpoint used in returned presigned upload URLs; default `localhost:9000`)
- `TITILER_URL` (internal URL used by the API; default `http://titiler:8000`)
- `JWT_SECRET`

### Start The Stack

```bash
docker compose up -d --build
```

Services (see `docker-compose.yml`):

- `api`: FastAPI app, exposed on `http://localhost:8000`
- `worker`: RQ worker for async COG conversion
- `db`: PostgreSQL
- `redis`: Redis for RQ
- `minio`: object storage, exposed on `http://localhost:9000` and console `http://localhost:9001`
- `titiler`: internal-only TiTiler service (not published to host)

### Run Tests (Optional)

```bash
.venv/bin/python -m pytest -q
```

## Architecture (Brief)

- **API layer**: `app/api/routes/*` defines HTTP routes and request/response wiring.
- **Core**: `app/core/*` handles configuration and authentication helpers (JWT).
- **Persistence**: `app/persistence/*` defines SQLAlchemy models and DB session wiring.
- **Services**: `app/services/*` holds business logic and infrastructure adapters:
  - uploads: signed URL issuance, completion checks, raster validation, enqueueing
  - processing: worker-side state transitions and COG persistence
  - storage: MinIO adapter and object key generation
  - titiler: internal HTTP client used by the API to proxy TiTiler responses
  - queue: RQ enqueueing
  - files: ownership-scoped lookup, status/listing mapping, COG access gating

The API is the **only public authorization boundary**. TiTiler is treated as an internal backend and is called by the API using server-derived COG identifiers (bucket/key), not client-supplied URLs.

## Routes

Base URL: `http://localhost:8000`

### Health

- `GET /health`
  - Returns `{"status":"ok"}`.

### Auth (JWT)

- `POST /auth/register`
  - Body: `{"username": "...", "password": "..."}`.
  - Creates a user and returns a user payload (no password/hash).

- `POST /auth/login`
  - Body: `{"username": "...", "password": "..."}`.
  - Returns `{"access_token":"...","token_type":"bearer"}`.

- `POST /auth/token`
  - Form data (`application/x-www-form-urlencoded`): `username=...&password=...`
  - Intended for Swagger UI `/docs` authorization (OAuth2 password flow).
  - Returns `{"access_token":"...","token_type":"bearer"}`.

### Uploads

All upload routes require `Authorization: Bearer <token>`.

- `POST /uploads`
  - Body: `{"display_name":"raster.tif"}`.
  - Creates a file record and returns:
    - `file_id`
    - `upload_url` (signed MinIO URL, short-lived)
    - `expires_at`

- `POST /uploads/{file_id}/complete`
  - Confirms the direct MinIO upload is done, validates the raster, and enqueues async processing.
  - Returns the file status snapshot.

### Files

All file routes require `Authorization: Bearer <token>`.

- `GET /files`
  - Lists only the authenticated user’s files.

- `GET /files/{file_id}/status`
  - Returns status for one file (404 if not owned).

- `GET /files/{file_id}/cog`
  - Returns TiTiler-backed output for a file whose processing status is `succeeded`.
  - The API:
    - verifies auth + ownership
    - checks processing status
    - derives the COG source as `s3://<bucket>/<key>` from persisted fields
    - calls internal TiTiler and proxies the response back to the client

## End-to-End Flow (Example)

1. Register:

```bash
curl -sS -X POST http://localhost:8000/auth/register \
  -H 'content-type: application/json' \
  -d '{"username":"alice","password":"password123"}'
```

2. Log in and export token:

```bash
TOKEN="$(curl -sS -X POST http://localhost:8000/auth/login \
  -H 'content-type: application/json' \
  -d '{"username":"alice","password":"password123"}' | python -c 'import sys,json; print(json.load(sys.stdin)["access_token"])')"
```

3. Initiate upload:

```bash
RESP="$(curl -sS -X POST http://localhost:8000/uploads \
  -H "authorization: Bearer $TOKEN" \
  -H 'content-type: application/json' \
  -d '{"display_name":"raster.tif"}')"
echo "$RESP"
```

4. Upload bytes directly to MinIO using `upload_url` from the response (example uses `curl` PUT):

```bash
UPLOAD_URL="$(echo "$RESP" | python -c 'import sys,json; print(json.load(sys.stdin)["upload_url"])')"
FILE_ID="$(echo "$RESP" | python -c 'import sys,json; print(json.load(sys.stdin)["file_id"])')"

curl -sS -X PUT --upload-file ./raster.tif "$UPLOAD_URL"
```

5. Complete upload (validates + enqueues worker):

```bash
curl -sS -X POST "http://localhost:8000/uploads/$FILE_ID/complete" \
  -H "authorization: Bearer $TOKEN"
```

6. Poll status until `processing_status` is `succeeded`:

```bash
curl -sS "http://localhost:8000/files/$FILE_ID/status" \
  -H "authorization: Bearer $TOKEN"
```

7. Access TiTiler-backed output via the API:

```bash
curl -i "http://localhost:8000/files/$FILE_ID/cog" \
  -H "authorization: Bearer $TOKEN"
```

## Notes / Gotchas

- TiTiler is not published to the host in Compose; clients must use the API route (`/files/{file_id}/cog`), not TiTiler directly.
- `MINIO_PRESIGNED_ENDPOINT` must be host-reachable (for example `localhost:9000`) because presigned upload URLs are consumed by the client.
- If you change `.env`, recreate containers so new environment values apply:
  - `docker compose up -d --force-recreate api worker`
