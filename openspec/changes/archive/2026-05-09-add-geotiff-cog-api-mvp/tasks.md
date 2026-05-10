## 1. Project And Runtime Setup

- [ ] 1.1 Add Python project configuration with dependencies for FastAPI, PostgreSQL access and migrations, MinIO, Redis/RQ, JWT/password hashing, rasterio, and tests
- [ ] 1.2 Create the FastAPI application entrypoint and health check route
- [ ] 1.3 Add Docker Compose services for API, PostgreSQL, MinIO, Redis, RQ worker, and TiTiler
- [ ] 1.4 Configure Compose networking and environment variables so API can reach PostgreSQL, MinIO, Redis, and TiTiler
- [ ] 1.5 Configure Compose environment variables so the RQ worker can reach PostgreSQL, MinIO, and Redis
- [ ] 1.6 Add Docker volumes for PostgreSQL and MinIO persistence
- [ ] 1.7 Add MinIO bucket initialization for original uploads and generated COGs, separated by bucket or object key namespace

## 2. Database Model And Migrations

- [ ] 2.1 Add the `users` table with a unique login identifier and password hash field
- [ ] 2.2 Add file status enums for upload status and processing status
- [ ] 2.3 Add the `files` table with owner id, display name, original bucket/key, COG bucket/key, signed upload expiration, statuses, metadata, error, and timestamp fields
- [ ] 2.4 Add indexes for file owner, upload status, and processing status
- [ ] 2.5 Verify migrations do not add columns for signed URLs or derived access URLs
- [ ] 2.6 Add database session wiring for API routes and worker code

## 3. Authentication

- [ ] 3.1 Implement secure password hashing and verification utilities
- [ ] 3.2 Implement user registration with duplicate login rejection and no password/hash leakage in responses
- [ ] 3.3 Implement login that returns a JWT access token for valid credentials
- [ ] 3.4 Implement JWT bearer authentication dependency for protected endpoints
- [ ] 3.5 Apply authentication dependency to all file, upload, status, processing, and COG access routes

## 4. Storage And URL Derivation

- [ ] 4.1 Implement server-generated object key conventions namespaced by owner and file id
- [ ] 4.2 Implement a storage adapter for deriving signed upload URLs from stored bucket/object keys
- [ ] 4.3 Implement storage adapter methods for MinIO object stat/head checks
- [ ] 4.4 Implement storage adapter methods for opening stored raster objects for rasterio validation and processing
- [ ] 4.5 Implement storage adapter methods for writing generated COG objects to MinIO
- [ ] 4.6 Keep storage URL derivation isolated so future ranged or partial signed download URLs can be added without changing ownership checks

## 5. Signed Upload API

- [ ] 5.1 Implement authenticated upload initiation that creates a pending file row with server-generated original bucket/key and signed upload expiration
- [ ] 5.2 Return file id, derived signed MinIO upload URL, expiration timestamp, and required upload headers from upload initiation
- [ ] 5.3 Ensure upload initiation ignores any client-supplied trusted object path
- [ ] 5.4 Implement authenticated upload completion route that loads files by file id and owner id
- [ ] 5.5 Make upload completion idempotent for already expired, rejected, queued, processing, and succeeded files
- [ ] 5.6 In upload completion, mark still-pending uploads as `expired` when the stored signed upload expiration timestamp has passed
- [ ] 5.7 In upload completion, stat the expected MinIO object before accepting completion
- [ ] 5.8 In upload completion, reject missing MinIO objects without enqueueing processing
- [ ] 5.9 In upload completion, validate GeoTIFF-compatible raster format with rasterio before enqueueing processing
- [ ] 5.10 In upload completion, mark invalid rasters as `rejected` with processing status `failed` and a concise error
- [ ] 5.11 In upload completion, mark valid uploads as `uploaded` and enqueue COG processing through RQ
- [ ] 5.12 Implement authenticated file status route that returns upload status, processing status, timestamps, and failure detail for owned files
- [ ] 5.13 Implement authenticated file listing route that returns only files owned by the current user

## 6. Redis RQ COG Processing

- [ ] 6.1 Configure Redis-backed RQ queue creation in API code
- [ ] 6.2 Implement enqueue logic that creates a job containing the file id only after completion validation succeeds
- [ ] 6.3 Implement the RQ worker entrypoint
- [ ] 6.4 Implement worker job loading by file id with ownership-independent server-side lookup
- [ ] 6.5 Make worker jobs skip files that already have processing status `succeeded`
- [ ] 6.6 Make worker jobs avoid conflicting duplicate processing for files already in active processing
- [ ] 6.7 Update processing status to `processing` when a worker starts a job
- [ ] 6.8 Read the original upload from MinIO using stored original bucket/key
- [ ] 6.9 Generate a COG using rasterio-facing application code without direct GDAL command execution
- [ ] 6.10 Store generated COG output in MinIO at a server-generated COG bucket/key
- [ ] 6.11 Persist generated COG bucket/key and processing status `succeeded` in PostgreSQL
- [ ] 6.12 Persist processing status `failed` and concise error details when conversion fails
- [ ] 6.13 Treat PostgreSQL as the authoritative source for status and Redis progress as transient only

## 7. COG Access

- [ ] 7.1 Implement authenticated COG access route for generated COGs
- [ ] 7.2 Enforce file ownership before allowing COG access
- [ ] 7.3 Reject COG access unless processing status is `succeeded`
- [ ] 7.4 Derive the TiTiler target from stored COG bucket/key instead of user-supplied paths or stored URLs
- [ ] 7.5 Ensure TiTiler is accessed through the API authorization boundary in the local runtime

## 8. Tests And Validation

- [ ] 8.1 Add tests for registration, duplicate registration rejection, password hashing, login, and protected endpoint authentication
- [ ] 8.2 Add tests for signed upload initiation, server-generated object keys, derived upload URLs, and absence of persisted URLs
- [ ] 8.3 Add tests for direct MinIO upload completion success and missing object rejection
- [ ] 8.4 Add tests for expired `/complete` marking pending uploads as `expired` without enqueueing processing
- [ ] 8.5 Add tests that completion retries after queued, processing, or succeeded states do not mark uploads as `expired`
- [ ] 8.6 Add tests for non-owner completion, status, listing, and COG access rejection
- [ ] 8.7 Add tests for invalid raster rejection and valid GeoTIFF-compatible raster acceptance
- [ ] 8.8 Add tests for RQ enqueueing, worker success, generated COG bucket/key persistence, and PostgreSQL status transitions
- [ ] 8.9 Add tests for worker conversion failure and duplicate worker job handling
- [ ] 8.10 Add tests for COG access status gating and TiTiler target derivation from stored COG bucket/key
- [ ] 8.11 Add Compose validation or smoke test covering service startup and the local MVP flow
- [ ] 8.12 Run OpenSpec validation for `add-geotiff-cog-api-mvp`
