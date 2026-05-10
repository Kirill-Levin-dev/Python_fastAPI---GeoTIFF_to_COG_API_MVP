## Context

The archived MVP established the required behavior and produced a working FastAPI, PostgreSQL, MinIO, Redis/RQ, rasterio, and TiTiler runtime. The current code keeps most workflow decisions inside route handlers and worker entrypoints, uses optional dependency import fallbacks for packages that are project dependencies, exposes both public and internal service URLs, and commits local service credentials in Docker Compose.

The simplification should preserve behavior. This is a refactor and runtime credential hardening change, not a feature rewrite.

## Goals / Non-Goals

**Goals:**
- Keep the existing API endpoints and MVP flow intact.
- Refactor all handwritten project source files, not only `app/main.py`, with each module left smaller, clearer, and easier to test.
- Move upload, completion, status, COG access, and processing workflows into small services with explicit inputs and outputs.
- Keep route handlers thin and easy to scan.
- Reduce storage and TiTiler configuration to the smallest set of runtime boundaries required by the MVP.
- Remove committed working service credentials and require local secrets through environment configuration.
- Keep existing authentication and authorization behavior unchanged, including password hashing semantics, JWT bearer behavior, and owner-scoped file access.
- Preserve TiTiler-backed access for authorized API clients requesting their own completed COGs.
- Keep tests focused on preserved behavior plus the new architecture and runtime boundary requirements.

**Non-Goals:**
- Do not add organizations, sharing, refresh tokens, OAuth, password reset, or production deployment automation.
- Do not replace MinIO, Redis/RQ, rasterio, TiTiler, PostgreSQL, or FastAPI.
- Do not route original file bytes through FastAPI; signed direct MinIO upload remains the MVP upload path.
- Do not change registration, login, password verification, token validation, or owner authorization semantics.
- Do not introduce a broad framework-style architecture or abstractions for hypothetical future storage providers.

## Decisions

### Application services over route-owned workflows

Move business workflows from `app/main.py` into small modules such as upload, file query, COG access, and processing services. Routes should perform HTTP concerns only: dependency resolution, authentication dependency use, service invocation, and response mapping.

Rationale: the existing handlers are functional but mix status transitions, storage calls, queue calls, validation, and HTTP errors. Service functions make behavior easier to test directly and keep FastAPI wiring thin.

Alternative considered: split into a full domain/application/infrastructure package hierarchy. That would be heavier than the MVP needs and risks adding ceremony instead of removing complexity.

### Narrow infrastructure interfaces

Keep interfaces only where they remove coupling: storage, queue, raster validation/generation, and TiTiler access. Avoid generic repositories or abstract base classes unless tests or multiple call sites need them.

Rationale: SOLID in this codebase should mean clear responsibilities and dependency direction, not speculative abstractions.

Alternative considered: introduce repository classes for every model. The current data model is small, and direct SQLAlchemy usage inside focused services is simpler.

### MinIO needs an external presigned upload host, not a second storage abstraction

Server-side object operations should use one internal MinIO client configured for the Docker network. Presigned upload generation should use an externally reachable endpoint because host-side clients such as Postman and browsers cannot resolve Docker service names like `minio`.

Rationale: the networking problem is real for direct uploads. The simplification is to name and isolate this as `MINIO_PRESIGNED_ENDPOINT` or equivalent, not to maintain two general-purpose MinIO clients throughout the storage adapter.

Alternative considered: use only the Docker service name in signed URLs. That breaks host-side clients. Another option is requiring host DNS aliases for `minio`, but that makes the local workflow harder.

### TiTiler access is preserved through the API

The COG access route must still let authorized API clients access their own generated COGs through TiTiler-backed behavior. The simplification should remove unnecessary public/internal interface duplication only if the authorized client workflow still works.

Rationale: TiTiler remains part of the feature. The API should continue to enforce authentication, ownership, and succeeded status before deriving the TiTiler target and returning an access response.

Alternative considered: remove client-visible TiTiler access entirely. That would break the MVP requirement and is out of scope.

### Secrets come from environment configuration

Docker Compose should read database, MinIO, TiTiler S3, and JWT credentials from environment variables or an ignored local `.env` file. The repository may include an example file with placeholder values, but Compose should not commit working secrets.

Rationale: the current hard-coded credentials are acceptable for a throwaway demo but train the wrong operational habit and make accidental reuse more likely.

Alternative considered: Docker secrets. They are useful for production-like setups but add local MVP friction. Environment variables plus ignored local files are sufficient for this change.

## Risks / Trade-offs

- Host-side signed upload URLs still require an externally reachable MinIO endpoint -> keep that setting but narrow its purpose and test that the signed URL host is externally usable.
- Changing TiTiler routing can accidentally break authorized COG access -> keep characterization tests for the current authorized user flow before changing the implementation.
- Removing hard-coded Compose credentials adds local setup steps -> provide `.env.example` and clear variable names.
- Refactoring working code can introduce behavioral regressions -> add characterization tests before moving logic and keep endpoint response contracts unchanged.

## Migration Plan

1. Add characterization tests for current endpoint behavior, status transitions, security boundaries, and runtime configuration expectations.
2. Introduce small services behind the existing routes without changing endpoint paths or response models.
3. Move workflow logic incrementally: upload initiation, upload completion, file status/listing, COG access, and worker processing.
4. Simplify storage, TiTiler, queue, and raster modules after service boundaries are in place.
5. Externalize Compose secrets and add local environment examples.
6. Run unit tests, OpenSpec validation, and a Docker Compose smoke flow.

Rollback is straightforward because no data model or authentication behavior change is required for the architecture refactor.

## Open Questions

- Should COG access continue returning a redirect, or should the API proxy the TiTiler response, as long as authorized clients can still access their own COGs?
