# cog-access Specification

## Purpose
TBD - created by archiving change add-geotiff-cog-api-mvp. Update Purpose after archive.
## Requirements
### Requirement: Authenticated COG access
The system SHALL require authentication before serving API-proxied
TiTiler-backed access to a generated COG and MUST NOT expose user-facing
redirects to directly reachable TiTiler URLs.

#### Scenario: Unauthenticated COG access rejected
- **WHEN** an unauthenticated client requests access to a generated COG
- **THEN** the system rejects the request
- **AND** the request is not forwarded to TiTiler

#### Scenario: Authenticated owner can access succeeded COG
- **WHEN** an authenticated owner requests access to a file whose processing status is `succeeded`
- **THEN** the system returns TiTiler-backed COG access through the API
- **AND** the client does not need direct network access to TiTiler

### Requirement: COG ownership enforcement
The system SHALL enforce owner-scoped access for generated COGs.

#### Scenario: Non-owner COG access rejected
- **WHEN** an authenticated user requests access to a COG owned by another user
- **THEN** the system rejects the request

### Requirement: Processing status gate
The system SHALL allow TiTiler-backed COG access only after processing succeeds.

#### Scenario: Queued COG not accessible
- **WHEN** an authenticated owner requests COG access for a file whose processing status is `queued`
- **THEN** the system rejects COG access

#### Scenario: Failed COG not accessible
- **WHEN** an authenticated owner requests COG access for a file whose processing status is `failed`
- **THEN** the system rejects COG access

### Requirement: Server-derived TiTiler target
The system SHALL construct TiTiler-backed access from stored server-generated
COG bucket/object keys and MUST NOT trust user-supplied object paths, source
URLs, or stored access URLs.

#### Scenario: TiTiler target derived from stored key
- **WHEN** an authenticated owner requests access to a succeeded COG
- **THEN** the API derives the TiTiler target from the stored COG bucket/object key
- **AND** the API sends that target to internal TiTiler without exposing it as a user-facing redirect

#### Scenario: Client-supplied path ignored
- **WHEN** a COG access request includes client-supplied object path data
- **THEN** the API does not use that data as the trusted TiTiler target
- **AND** the request cannot cause TiTiler to read a different COG object

### Requirement: API-bound TiTiler access
The system SHALL preserve TiTiler-backed COG access for authorized API clients
requesting generated COGs they own.

#### Scenario: Owner requests succeeded COG access
- **WHEN** an authenticated owner requests access to a file whose processing status is `succeeded`
- **THEN** the API authorizes the request using the existing authentication, ownership, and processing-status rules
- **AND** the client receives TiTiler-backed access to that generated COG

#### Scenario: Non-owner remains rejected
- **WHEN** an authenticated user requests TiTiler-backed access to another user's generated COG
- **THEN** the system rejects the request using the existing owner-scoped authorization behavior

#### Scenario: TiTiler interface is simplified without feature loss
- **WHEN** the TiTiler access implementation is refactored
- **THEN** unnecessary public/internal TiTiler configuration is removed only if authorized client access to owned COGs remains functional

### Requirement: Supported TiTiler proxy surface
The system SHALL proxy only explicitly supported TiTiler COG operations through
the API and MUST apply authentication, ownership, and processing-status checks
before each upstream TiTiler request.

#### Scenario: Supported owner proxy request forwarded
- **WHEN** an authenticated owner requests a supported TiTiler-backed operation for a succeeded generated COG
- **THEN** the API forwards the request to internal TiTiler using the server-derived COG target
- **AND** the client receives the TiTiler-backed response from the API

#### Scenario: Unsupported proxy operation rejected
- **WHEN** an authenticated owner requests an unsupported TiTiler operation through the API
- **THEN** the system rejects the request without forwarding it to TiTiler

