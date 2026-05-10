## Why

The GeoTIFF upload MVP now works, but the implementation has grown more complex than the current feature set requires. This change simplifies the code and runtime boundaries while preserving existing functionality and tightening credential handling.

## What Changes

- Preserve the existing MVP behavior: registration, login, signed direct MinIO uploads, upload completion, raster validation, RQ-backed COG processing, status reads, file listing, and owner-scoped TiTiler-backed COG access for authorized API clients.
- Refactor all handwritten project source files, not only `app/main.py`, so each module has a clear responsibility and concise functions.
- Decompose route handlers, worker functions, storage, queueing, raster, configuration, model/schema, and security code where that reduces complexity without changing behavior.
- Remove optional dependency import guards from runtime modules and rely on declared project dependencies.
- Replace broad, unnecessary `try`/`except` blocks with narrow error handling at clear infrastructure boundaries.
- Externalize service credentials and JWT secrets from `docker-compose.yml`; provide placeholders or documented local environment configuration instead of committed working secrets.
- Keep existing authentication and authorization behavior unchanged, including current password hashing semantics and owner-scoped access rules.
- Simplify MinIO configuration while preserving direct host-side uploads through signed URLs: use one internal storage client for server-side object operations and a narrowly named externally reachable presigned URL endpoint for client uploads.
- Keep TiTiler access available to authorized API clients while avoiding unnecessary public/internal interface duplication in application code.

## Capabilities

### New Capabilities
- `api-code-architecture`: Behavior-preserving internal architecture and maintainability requirements for the FastAPI app, worker, storage, queue, and raster modules.

### Modified Capabilities
- `compose-runtime`: Externalize runtime credentials and clarify which services are exposed to the host versus kept internal.
- `signed-url-raster-upload`: Clarify that signed upload URLs must remain usable by host-side clients without requiring a second full MinIO abstraction in application code.
- `cog-access`: Preserve authorized TiTiler-backed COG access while simplifying how the API reaches TiTiler.

## Impact

- Affected code: all handwritten application modules under `app/`, tests, runtime configuration, and OpenSpec validation tests where present.
- Affected runtime: `docker-compose.yml`, local environment configuration, and any example environment file.
- Affected dependencies: no new dependency is expected unless implementation reveals a clear simplification need.
- API compatibility: no endpoint removals, no response field removals, and no change to the signed upload flow.
