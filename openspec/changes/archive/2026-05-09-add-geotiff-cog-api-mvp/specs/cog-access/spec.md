## ADDED Requirements

### Requirement: Authenticated COG access
The system SHALL require authentication before serving or proxying access to a
generated COG.

#### Scenario: Unauthenticated COG access rejected
- **WHEN** an unauthenticated client requests access to a generated COG
- **THEN** the system rejects the request

#### Scenario: Authenticated owner can access succeeded COG
- **WHEN** an authenticated owner requests access to a file whose processing status is `succeeded`
- **THEN** the system allows TiTiler-backed access to the generated COG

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
COG bucket/object keys and MUST NOT trust user-supplied object paths or stored
access URLs.

#### Scenario: TiTiler target derived from stored key
- **WHEN** an authenticated owner requests access to a succeeded COG
- **THEN** the API derives the TiTiler target from the stored COG bucket/object key

#### Scenario: Client-supplied path ignored
- **WHEN** a COG access request includes client-supplied object path data
- **THEN** the API does not use that data as the trusted TiTiler target
