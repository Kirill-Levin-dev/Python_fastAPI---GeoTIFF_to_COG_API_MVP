## ADDED Requirements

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
