## ADDED Requirements

### Requirement: Externalized runtime credentials
The Docker Compose runtime SHALL read service credentials and JWT secrets from
runtime configuration and MUST NOT commit working secrets in `docker-compose.yml`.

#### Scenario: Compose file is inspected
- **WHEN** the Docker Compose file is inspected
- **THEN** PostgreSQL passwords, MinIO root credentials, TiTiler S3 credentials, and JWT signing secrets are referenced from environment configuration instead of literal working secret values

#### Scenario: Local environment example exists
- **WHEN** a developer prepares the local runtime
- **THEN** the repository provides an example environment configuration with placeholder values and without real committed secrets

### Requirement: Minimal public service exposure
The Docker Compose runtime SHALL expose only services that host-side clients
must call directly for the MVP flow and keep internal infrastructure services
unpublished by default.

#### Scenario: Host-side MVP flow is inspected
- **WHEN** a host-side client runs the MVP flow
- **THEN** the client can call the API, upload bytes to MinIO through a signed upload URL, and access owned generated COGs through the API's TiTiler-backed endpoint
- **AND** the client does not need direct access to PostgreSQL, Redis, or RQ worker ports

#### Scenario: TiTiler exposure is justified by API behavior
- **WHEN** the Docker Compose services are running
- **THEN** the runtime exposes TiTiler to the host only if the API's authorized COG access response requires host-side TiTiler reachability
- **AND** any TiTiler exposure preserves the API as the authorization decision point
