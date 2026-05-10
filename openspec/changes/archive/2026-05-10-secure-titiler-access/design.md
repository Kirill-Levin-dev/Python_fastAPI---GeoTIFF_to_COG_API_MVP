## Context

Generated COGs are private user-owned files stored in MinIO. The API already has
JWT authentication, file ownership checks, processing status gates, and stored
COG bucket/key fields. Current COG access returns a redirect to a TiTiler URL,
and the Compose runtime publishes TiTiler on a host port so browsers can follow
that redirect.

That redirect makes TiTiler part of the public surface. Anyone who can guess or
obtain a TiTiler COG source URL can call TiTiler directly and bypass the API's
authentication and ownership checks.

## Goals / Non-Goals

**Goals:**

- Make the API the only user-facing entry point for generated COG access.
- Preserve owner access to succeeded generated COGs through TiTiler-backed API
  responses.
- Remove direct public TiTiler exposure from the committed Compose runtime.
- Keep object identity server-derived from persisted COG bucket/key fields.
- Add tests that fail for the current redirect/public-port behavior.

**Non-Goals:**

- Public sharing links or anonymous COG access.
- Changing upload, processing, or storage data models.
- Replacing TiTiler or adding another tile server.
- Building a generic reverse proxy for arbitrary TiTiler paths.
- Adding production ingress, TLS, or rate limiting.

## Decisions

### Proxy TiTiler Through Explicit API Routes

The API will return proxied TiTiler responses instead of redirects to TiTiler.
Each supported COG operation will route through an authenticated API endpoint
that resolves the file record, verifies ownership, verifies `processing_status`
is `succeeded`, and then calls internal TiTiler.

Rationale: this keeps the existing API as the authorization boundary and avoids
relying on unguessable object paths for security.

Alternative considered: keep redirects and make TiTiler require its own auth.
That duplicates authorization logic in TiTiler or an extra proxy layer and is
larger than the MVP needs.

### Allowlist The TiTiler Proxy Surface

The API will proxy only supported TiTiler COG operations needed by the product,
starting with the existing COG info access path and adding tile/image endpoints
only when they are explicitly used. Clients may provide route parameters needed
for the operation, such as tile coordinates, but they MUST NOT provide the COG
source URL or object key.

Rationale: a generic path-forwarding proxy is easy to accidentally turn into an
SSRF or data-exfiltration surface. An allowlist keeps the change small and
testable.

Alternative considered: expose a catch-all `/titiler/{path:path}` proxy. That is
more flexible but makes it harder to reason about which upstream operations are
safe.

### Derive The Upstream COG Source Inside The API

The API will construct the TiTiler `url` parameter from the persisted
`cog_bucket` and `cog_object_key` after authorization. Request query parameters
that attempt to supply `url`, bucket, object key, or other source identity will
be ignored or rejected before calling TiTiler.

Rationale: the database record is the source of truth for ownership and object
location. Trusting client-supplied object paths would reintroduce the bypass.

Alternative considered: sign per-request TiTiler URLs and return them to the
client. That still requires direct client reachability to TiTiler and leaves a
second externally usable access mechanism.

### Keep TiTiler Internal In Compose

The committed Compose runtime will configure the API to reach TiTiler through
the service name, such as `http://titiler:8000`, and will not publish TiTiler
ports to the host. The API port remains the user-facing port.

Rationale: if TiTiler is not directly reachable from the host, local behavior
matches the intended authorization boundary.

Alternative considered: leave TiTiler published for debugging. Developers can
use a local override file when needed, but committed default runtime should be
secure by default.

## Risks / Trade-offs

- API bandwidth and latency increase when proxying COG responses -> stream
  upstream responses instead of buffering large payloads in memory.
- Overly broad proxying can expose unsafe TiTiler operations -> allowlist
  supported operations and reject client-supplied source parameters.
- Existing clients expecting redirects will break -> preserve stable API route
  names where practical, but change responses to API-served content.
- Tests may mock TiTiler redirects today -> update tests to assert upstream
  calls and proxied responses instead of `Location` headers.
