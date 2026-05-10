## Why

TiTiler is currently reachable directly, which lets unauthenticated users bypass
the API authorization boundary if they can guess or obtain a file identifier or
object reference. Generated COG access must stay private to the authenticated
owner and be served only through API-enforced authorization.

## What Changes

- Require user-facing TiTiler-backed COG access to be proxied through the API.
- Prevent direct public client access to the TiTiler service in the Docker
  Compose runtime.
- Ensure every proxied COG request authenticates the user, verifies ownership of
  the requested file, and verifies that COG processing succeeded before TiTiler
  is called.
- Ensure the API derives the TiTiler target from persisted server-generated COG
  bucket/key fields, not from request parameters or guessable client-provided
  paths.
- Return an authorization failure for unauthenticated users and non-owners
  without leaking another user's COG content through TiTiler.
- **BREAKING**: Existing clients must stop following direct TiTiler redirects
  from the API; COG responses will be served through API proxy endpoints.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cog-access`: Tighten COG access requirements so TiTiler is an internal
  backend and all user-facing tile/metadata/image requests are authenticated,
  owner-scoped API proxy requests.
- `compose-runtime`: Require the local Compose runtime to keep TiTiler reachable
  by the API but not exposed as a public client-facing service.

## Impact

- API: add or update authenticated proxy endpoints for TiTiler-backed COG
  requests.
- Authorization: reuse existing JWT authentication and file ownership checks for
  each proxied COG request.
- Storage lookup: derive TiTiler source URLs from stored generated COG bucket/key
  fields.
- Docker Compose: remove public TiTiler port publishing while preserving
  service-to-service API access to TiTiler.
- Tests: cover unauthenticated, non-owner, not-ready, and owner-success proxy
  paths, plus Compose exposure expectations.
