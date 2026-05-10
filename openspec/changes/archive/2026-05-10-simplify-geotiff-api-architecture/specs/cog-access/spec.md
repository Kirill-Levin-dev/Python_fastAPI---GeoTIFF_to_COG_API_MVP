## ADDED Requirements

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
