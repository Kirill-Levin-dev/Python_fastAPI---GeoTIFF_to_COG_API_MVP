## Why

We need an MVP API that lets authenticated users upload private GeoTIFF files
directly to object storage, confirm completed uploads, and access processed
Cloud Optimized GeoTIFFs without exposing other users' data. The first version
should handle large raster uploads without routing file bytes through FastAPI and
should run asynchronous processing as a complete local system through Docker
Compose.

## What Changes

- Add a FastAPI service with health, registration, login, and JWT-protected
  endpoints.
- Add PostgreSQL-backed persistence for user accounts and file records,
  including server-generated bucket/object keys, upload statuses, processing
  statuses, and generated COG object keys.
- Add MinIO-backed object storage for original GeoTIFF uploads and generated
  COGs.
- Add authenticated upload initiation that creates a server-owned object
  key and returns a derived short-lived signed MinIO upload URL with its timeout.
- Add authenticated upload completion confirmation after the direct MinIO upload
  finishes.
- When `/complete` is called after the signed upload URL timeout, update the
  PostgreSQL upload status to `expired` and do not start processing.
- Verify completion by checking that the expected MinIO object exists, belongs
  to the authenticated user, and is an appropriate GeoTIFF-compatible raster
  before processing starts.
- Add Redis-backed RQ worker processing for COG generation using rasterio as the
  application-facing wrapper around GDAL.
- Add an authenticated GET route for upload and processing status.
- Add authenticated file listing for the current user's uploaded rasters and
  generated COGs.
- Add TiTiler-backed access to generated COGs after the API verifies the user's
  JWT and ownership of the requested object.
- Keep signed URL generation structured so future ranged or partial download
  URLs can be added without changing ownership checks or stored object identity;
  partial downloads are not part of the MVP.
- Derive signed or access URLs from stored bucket/object keys when returning API
  responses instead of storing URLs in PostgreSQL.
- Add Docker Compose configuration for the full MVP runtime, including FastAPI,
  PostgreSQL, MinIO, Redis, RQ worker, and TiTiler services.
- Add automated tests for the MVP flows, including authentication, ownership
  checks, signed URL upload coordination, completion verification, status reads,
  queued processing, raster format validation, COG generation, and authorized
  TiTiler access.

## Capabilities

### New Capabilities

- `user-auth`: User registration, credential verification, JWT issuance, and JWT
  validation for protected API requests.
- `signed-url-raster-upload`: Authenticated GeoTIFF upload initiation through
  short-lived signed MinIO URLs, completion confirmation, completion
  verification, MinIO object storage, and owner-scoped PostgreSQL file status
  metadata.
- `async-cog-processing`: Redis-backed RQ worker processing for COG generation
  with rasterio, generated COG storage, and status updates.
- `cog-access`: Authenticated access to owner-scoped generated COGs through
  TiTiler after API authorization.
- `compose-runtime`: Docker Compose runtime for the API, PostgreSQL, MinIO,
  Redis, RQ worker, and TiTiler services.

### Modified Capabilities

- None.

## Impact

- Adds FastAPI application code for authentication, upload coordination,
  upload completion verification, ownership checks, processing status reads, and
  TiTiler access mediation.
- Adds PostgreSQL schema and database access for user accounts, file
  bucket/object keys, upload statuses including `expired`, processing statuses,
  and generated COG object keys.
- Adds MinIO buckets, object-key conventions, signed URL generation, and object
  access integration.
- Adds Redis and RQ worker service integration for asynchronous COG processing.
- Adds rasterio as the application-facing geospatial dependency for upload
  format validation and worker-side COG processing.
- Adds TiTiler as the COG-serving service.
- Adds Docker Compose service definitions, environment configuration, volumes,
  and service wiring for the MVP runtime.
- Adds test coverage for core API behavior, storage interactions, geospatial
  processing outcomes, expired signed upload completion handling, worker status
  transitions, and access-control guarantees.
