# Project Overview

This project is an MVP for a FastAPI-based geospatial file API.

The API allows users to register, authenticate with JWT tokens, initiate direct
GeoTIFF uploads to MinIO through short-lived signed URLs, confirm completed
uploads, process valid uploads into Cloud Optimized GeoTIFFs (COGs), check
processing status, and access resulting COGs through TiTiler after API
authorization. Uploaded files and generated COGs are stored in MinIO and are
private to the authenticated user who owns them.

## Goals

- Provide basic user registration and authentication.
- Issue and validate JWT access tokens for authenticated API requests.
- Let authenticated users upload GeoTIFF files directly to MinIO through
  API-issued signed URLs with explicit expiration times.
- Support large uploads in the MVP without routing file bytes through the API.
- Verify completed uploads before processing, and mark expired signed upload
  attempts in PostgreSQL when completion is requested after the upload URL
  timeout.
- Convert uploaded GeoTIFF files into valid COG files.
- Process uploads asynchronously with Redis-backed RQ workers.
- Expose processing status through the API.
- Persist file object bucket/key identifiers and upload/processing statuses in
  PostgreSQL.
- Serve generated COGs to their owning authenticated user through TiTiler.
- Run the complete MVP with Docker Compose.

## Non-Goals For The MVP

- Public file sharing.
- Multi-tenant organizations or teams.
- Password reset, email verification, OAuth, SSO, or refresh-token rotation.
- API-handled file-byte uploads for the MVP upload path.
- Partial downloads or ranged download endpoints for very large files.
- Processing non-raster formats.
- Serving non-COG or non-GeoTIFF formats through TiTiler.
- Production-grade observability, autoscaling, or deployment automation.

## Technology Stack

- Python with FastAPI for the main API service.
- JWT bearer authentication for protected endpoints.
- PostgreSQL for user data, file object bucket/key identifiers, upload
  statuses, and processing statuses.
- MinIO as S3-compatible object storage for uploaded GeoTIFFs, generated COGs,
  and object metadata needed for signed URL verification.
- Redis as the RQ queue backend, worker result/progress store, and transient
  processing coordination service.
- Docker Compose as the local runtime and service orchestrator.
- rasterio inside the API for completion-time format verification and inside
  worker processes for COG generation.
- TiTiler for serving generated COGs.

rasterio is the application-facing wrapper around GDAL. Avoid direct GDAL command
usage in application code; API code should work through rasterio interfaces.

## Runtime Services

All runtime services must be declared in Docker Compose.

Expected MVP services:

- `api`: FastAPI application for auth, signed URL upload initiation, upload
  completion verification, ownership checks, status reads, and COG access
  authorization.
- `db`: PostgreSQL database used by the API for user data, file bucket/key
  identifiers, upload statuses, and processing statuses.
- `minio`: S3-compatible object storage used for original uploads, generated
  COGs, and MVP object metadata.
- `redis`: RQ queue backend, worker result/progress backend, and transient
  processing state store.
- `worker`: background RQ worker service that consumes Redis-backed jobs,
  converts accepted rasters to COGs with rasterio, stores results in MinIO, and
  updates durable file status in PostgreSQL.
- `titiler`: TiTiler service used to serve generated COGs after the API
  authorizes access.

The API is the public authorization boundary. User-facing raster and COG access
must go through the API, which verifies authentication and object ownership
before allowing TiTiler-backed access to COGs in MinIO.

## Domain Model

Core entities:

- `User`: registered account with credentials suitable for password-based login.
- `FileObject`: uploaded GeoTIFF metadata owned by one user, including
  server-generated bucket and object keys, signed upload expiration, upload
  status, processing status, generated COG bucket and object key when available,
  and failure details when validation or processing fails.

PostgreSQL is the durable source of truth for file object bucket/key identifiers
and upload or processing statuses. It must not store signed URLs or derived
access URLs. Object metadata should include enough information to locate stored
objects without trusting user-supplied paths. Server-generated object keys
should be namespaced by owner.

## Authentication And Authorization

- Registration creates a user account with a securely hashed password.
- Login verifies credentials and returns a JWT access token.
- Protected endpoints require a valid JWT bearer token.
- Every file operation must enforce ownership against the authenticated user.
- Users must not be able to list, read, process, serve, or download files owned
  by another user.
- MinIO object keys and metadata must be generated by the API, not accepted from
  user input.

## Upload And Processing Flow

1. An authenticated user starts an upload through the API.
2. The API creates a PostgreSQL file record with server-generated bucket and
   object key details and a pending upload status.
3. The API derives and returns a short-lived signed MinIO upload URL, expiration
   time, and upload identifier from the stored bucket and object key. The signed
   URL must point to the server-generated object key.
4. The client uploads the file bytes directly to MinIO using the signed URL.
5. After the direct upload finishes, the client sends a separate authenticated
   completion request to the API.
6. The completion route verifies ownership and checks the stored signed upload
   expiration timestamp. If completion is requested after the expiration time,
   the API updates the PostgreSQL upload status to `expired` and does not
   enqueue processing.
7. If the upload is still within the signed URL timeout, the completion route
   checks that the expected MinIO object exists, verifies that the uploaded
   object is an appropriate GeoTIFF-compatible raster, updates PostgreSQL upload
   status, and enqueues COG processing through RQ backed by Redis.
8. A background worker consumes the job, reads the uploaded object from MinIO,
   converts it to COG format with rasterio, stores the generated COG in MinIO,
   and updates PostgreSQL processing status and generated COG bucket/key
   details.
9. The authenticated owner can check processing status through a GET route.
10. Once processing succeeds, the authenticated owner can request TiTiler-backed
   access to the generated COG.

COG conversion must not run inside the API request path. Redis may be used for
worker progress or result state, but PostgreSQL remains the durable source of
truth for file bucket/key identifiers and statuses.

## File Storage

For the MVP, raster storage is MinIO. MinIO data should be persisted with a
Docker volume declared in Docker Compose.

Storage rules:

- Use server-generated identifiers and object keys.
- Keep original uploads separate from generated COGs.
- Do not expose raw MinIO object keys as trusted user input.
- Keep objects namespaced by owner and type, such as original uploads vs.
  generated COGs.
- Generate signed URLs only for server-owned object locations and with explicit
  timeouts.
- Do not store signed URLs or derived access URLs in PostgreSQL; derive them
  from stored bucket/key fields when returning API responses.
- Keep signed URL generation behind a storage interface that can later support
  ranged or partial download URLs without changing ownership checks or stored
  object identity. Partial download endpoints are not part of the MVP.
- Ensure the API checks ownership before allowing access to any MinIO object,
  including TiTiler-backed COG access.

## API Surface

Expected MVP endpoint groups:

- Health check endpoint.
- User registration endpoint.
- Login endpoint that returns a JWT access token.
- Authenticated endpoint to initiate an upload and receive a signed MinIO upload
  URL with an expiration time.
- Authenticated endpoint to complete or confirm an upload after the direct MinIO
  upload finishes.
- Authenticated GET endpoint to check upload and COG processing status.
- Authenticated endpoint to list the current user's files.
- Authenticated endpoint to access TiTiler-backed COG output for a file owned by
  the current user.

Endpoint details should be specified in OpenSpec changes before implementation.

## Conventions

- Keep the implementation small and explicit.
- Prefer straightforward FastAPI dependencies for authentication and database
  access.
- Keep ownership checks close to file-access operations.
- Use FastAPI for upload coordination, completion verification, bounded format
  validation, and status APIs; use workers for COG generation outside the
  completion request.
- Use rasterio for raster format validation and COG generation logic.
- Use TiTiler for serving generated COGs.
- Do not add direct GDAL command integrations unless a future OpenSpec change
  explicitly introduces them.
- Prefer Docker Compose workflows for running, testing, and validating the MVP.
- Avoid introducing services or abstractions that are not required by the current
  OpenSpec change.
