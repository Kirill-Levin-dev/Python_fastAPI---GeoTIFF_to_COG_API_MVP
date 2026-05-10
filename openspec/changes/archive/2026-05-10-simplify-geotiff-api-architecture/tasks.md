## 1. Baseline And Characterization

- [x] 1.1 Run the current unit test suite and record any pre-existing failures
- [x] 1.2 Add or update tests that preserve registration, login, JWT authentication, and owner rejection behavior
- [x] 1.3 Add or update tests that preserve signed upload initiation response fields, stored bucket/key behavior, and absence of persisted URLs
- [x] 1.4 Add or update tests that preserve upload completion status transitions for success, missing object, expired pending upload, retry after queued, and invalid raster
- [x] 1.5 Add or update tests that preserve RQ enqueueing, worker success, worker failure, duplicate worker skipping, and durable PostgreSQL status behavior
- [x] 1.6 Add or update tests that preserve authorized user access to owned generated COGs through the TiTiler-backed API route
- [x] 1.7 Add tests or static checks for Compose credential externalization and minimal public service exposure

## 2. Service Decomposition

- [x] 2.1 Review all handwritten `app/` modules and record the target responsibility of each module before editing
- [x] 2.2 Move file response mapping and owner-scoped file lookup out of `app/main.py`
- [x] 2.3 Move upload initiation workflow into an upload service with explicit database, storage, settings, and user inputs
- [x] 2.4 Move upload completion workflow into small service functions for terminal-state checks, expiration handling, object stat, raster validation, persistence, and queueing
- [x] 2.5 Move file status and listing workflow into a file query service
- [x] 2.6 Move COG access status gating, owner lookup reuse, TiTiler target derivation, and response construction into a COG access service without changing authorization rules
- [x] 2.7 Keep FastAPI route handlers limited to dependency resolution, service invocation, and response return
- [x] 2.8 Refactor `app/config.py`, `app/db.py`, `app/models.py`, `app/schemas.py`, `app/security.py`, `app/storage.py`, `app/queue.py`, `app/raster.py`, and `app/worker.py` where needed for clear responsibilities and concise functions

## 3. Runtime Secrets Without Auth Logic Changes

- [x] 3.1 Keep registration, login, password hashing, JWT validation, and owner authorization semantics unchanged
- [x] 3.2 Remove committed working service credentials from Docker Compose without changing authentication behavior
- [x] 3.3 Reference JWT signing secret from runtime environment configuration instead of a literal Compose value
- [x] 3.4 Add tests or static checks proving the Compose file references credentials through environment configuration

## 4. Storage And Network Boundaries

- [x] 4.1 Rename MinIO settings to distinguish internal object operations from the externally reachable presigned upload endpoint
- [x] 4.2 Refactor `MinioStorage` to use one internal MinIO client for bucket, stat, download, and upload operations
- [x] 4.3 Restrict external endpoint usage to presigned upload URL generation only
- [x] 4.4 Remove unused or unnecessary public MinIO download URL behavior if no endpoint or test requires it
- [x] 4.5 Add tests proving signed upload URLs use a host-reachable endpoint while server-side object operations use the internal endpoint
- [x] 4.6 Simplify TiTiler configuration while preserving authorized client access to owned generated COGs
- [x] 4.7 Update COG access tests to verify owner access still succeeds and non-owner/status-gated access remains rejected

## 5. Runtime Configuration

- [x] 5.1 Update `docker-compose.yml` to read PostgreSQL, MinIO, TiTiler S3, and JWT credentials from environment variables
- [x] 5.2 Add an ignored local `.env` workflow and a committed example environment file with placeholder values
- [x] 5.3 Remove hard-coded working credentials from API, worker, database, MinIO, and TiTiler service definitions
- [x] 5.4 Keep or remove the published TiTiler host port based on the final authorized COG access design, documenting why it is still needed if retained
- [x] 5.5 Keep API and MinIO host exposure sufficient for Postman or browser clients to run the signed upload flow

## 6. Exception And Import Cleanup

- [x] 6.1 Remove optional import fallbacks for declared runtime dependencies in storage and queue modules
- [x] 6.2 Remove impossible dependency checks that only exist because of optional import fallbacks
- [x] 6.3 Replace broad exception handling in upload completion with narrow queue, storage, validation, and HTTP translation paths
- [x] 6.4 Replace broad exception handling in raster validation with explicit validation failure mapping and unexpected error propagation where appropriate
- [x] 6.5 Keep worker failure handling only where it updates durable processing status and stores a concise failure reason

## 7. Verification

- [x] 7.1 Run the full unit test suite
- [x] 7.2 Run OpenSpec validation for `simplify-geotiff-api-architecture`
- [x] 7.3 Run or document a Docker Compose smoke flow covering registration, login, signed upload initiation, direct MinIO upload, completion, processing, status, and COG access
- [x] 7.4 Inspect the final diff for behavior-preserving scope, removed dead code introduced by the refactor, and absence of unrelated formatting churn
