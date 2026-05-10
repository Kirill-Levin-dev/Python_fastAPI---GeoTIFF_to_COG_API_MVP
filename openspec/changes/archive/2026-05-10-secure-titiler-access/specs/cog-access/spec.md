## ADDED Requirements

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

## MODIFIED Requirements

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
