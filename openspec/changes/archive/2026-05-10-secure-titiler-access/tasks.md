## 1. Security Regression Tests

- [x] 1.1 Add COG access tests showing an authenticated owner receives a TiTiler-backed response from the API instead of a redirect to a public TiTiler URL
- [x] 1.2 Add tests showing unauthenticated users, non-owners, and owners of non-succeeded files are rejected before any upstream TiTiler request is made
- [x] 1.3 Add a test showing client-supplied COG source data, such as `url`, bucket, or object key parameters, cannot change the TiTiler target derived by the API
- [x] 1.4 Add a Compose configuration test or validation that the `titiler` service has no published host ports and the API uses the internal TiTiler service URL

## 2. API Proxy Implementation

- [x] 2.1 Refactor `app.titiler.TiTilerClient` from a public URL builder into a small internal HTTP client for allowlisted TiTiler COG operations
- [x] 2.2 Update `app.cog_service` so it authorizes the file, verifies processing success, derives the COG source from stored bucket/key fields, and calls the TiTiler client without trusting request-supplied source identity
- [x] 2.3 Update the COG access route in `app.main` to return API-served TiTiler responses instead of `RedirectResponse` objects
- [x] 2.4 Preserve existing file status/listing behavior so succeeded files still expose an API COG access path, not a TiTiler URL

## 3. Runtime Wiring

- [x] 3.1 Update `docker-compose.yml` so the API reaches TiTiler through the internal Compose service URL, such as `http://titiler:8000`
- [x] 3.2 Remove public host port publishing from the `titiler` service in `docker-compose.yml`
- [x] 3.3 Remove or update comments/configuration that justify TiTiler host exposure for API redirects

## 4. Verification

- [x] 4.1 Run the relevant pytest suite for COG access, TiTiler proxy behavior, storage/config, and Compose validation
- [x] 4.2 Run OpenSpec validation/status for `secure-titiler-access` and confirm the change is ready to apply
