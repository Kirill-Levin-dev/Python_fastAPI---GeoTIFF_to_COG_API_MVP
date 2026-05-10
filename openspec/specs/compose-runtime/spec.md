# compose-runtime Specification

## Purpose
TBD - created by archiving change add-geotiff-cog-api-mvp. Update Purpose after archive.
## Requirements
### Requirement: Compose service set
The system SHALL provide a Docker Compose runtime containing the MVP services:
FastAPI API, PostgreSQL, MinIO, Redis, RQ worker, and TiTiler.

#### Scenario: Compose services declared
- **WHEN** the Docker Compose configuration is inspected
- **THEN** it declares services for the API, PostgreSQL, MinIO, Redis, RQ worker, and TiTiler

### Requirement: Runtime service wiring
The Docker Compose runtime SHALL wire services so the API can reach PostgreSQL,
MinIO, Redis, and TiTiler, and the RQ worker can reach PostgreSQL, MinIO, and
Redis.

#### Scenario: API dependencies configured
- **WHEN** the API service starts in Docker Compose
- **THEN** it has configuration to connect to PostgreSQL, MinIO, Redis, and TiTiler

#### Scenario: Worker dependencies configured
- **WHEN** the RQ worker service starts in Docker Compose
- **THEN** it has configuration to connect to PostgreSQL, MinIO, and Redis

### Requirement: Persistent local storage
The Docker Compose runtime SHALL persist PostgreSQL and MinIO data using Docker
volumes.

#### Scenario: PostgreSQL data persisted
- **WHEN** the Compose runtime is restarted
- **THEN** PostgreSQL data is retained by a Docker volume

#### Scenario: MinIO data persisted
- **WHEN** the Compose runtime is restarted
- **THEN** MinIO object data is retained by a Docker volume

### Requirement: MinIO buckets
The runtime SHALL provide MinIO buckets or initialization needed to store
original uploads separately from generated COGs.

#### Scenario: Original and generated objects separated
- **WHEN** the local runtime is initialized
- **THEN** storage is available for original uploads
- **AND** storage is available for generated COGs
- **AND** original uploads and generated COGs are separated by bucket or object key namespace

### Requirement: API health check
The API SHALL expose a health check endpoint that does not require
authentication.

#### Scenario: Health check succeeds
- **WHEN** a client requests the health check endpoint
- **THEN** the API returns a successful health response

### Requirement: Local MVP flow
The Docker Compose runtime SHALL support the complete MVP flow locally.

#### Scenario: End-to-end runtime supports MVP
- **WHEN** all Docker Compose services are running
- **THEN** the system supports registration, login, signed upload initiation, upload completion, Redis-backed RQ processing, status reads, and TiTiler-backed COG access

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

### Requirement: Internal TiTiler exposure
The Docker Compose runtime SHALL keep TiTiler reachable by the API over the
Compose network and MUST NOT publish TiTiler as a public host-facing service.

#### Scenario: TiTiler has no public host port
- **WHEN** the Docker Compose configuration is inspected
- **THEN** the TiTiler service does not publish a host port

#### Scenario: API can reach internal TiTiler
- **WHEN** the API service starts in Docker Compose
- **THEN** it has configuration to reach TiTiler through the internal Compose service network

