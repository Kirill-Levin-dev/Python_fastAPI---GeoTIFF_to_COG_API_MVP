## ADDED Requirements

### Requirement: Externally usable signed upload URL
Signed upload URLs returned by the API SHALL be usable by host-side clients
while server-side MinIO object operations continue to use the Docker-internal
storage endpoint.

#### Scenario: Host-side client receives upload URL
- **WHEN** an authenticated host-side client initiates an upload in the Docker Compose runtime
- **THEN** the returned signed upload URL uses an endpoint reachable from the host-side client
- **AND** the signed URL still targets the server-generated bucket and object key

#### Scenario: Server-side storage uses internal endpoint
- **WHEN** the API or worker checks, downloads, or uploads MinIO objects
- **THEN** it uses the Docker-internal MinIO endpoint rather than the host-side presigned URL endpoint

### Requirement: Presigned endpoint has narrow purpose
The MinIO configuration SHALL distinguish server-side object operations from
presigned URL host selection without exposing a second general-purpose storage
client throughout application code.

#### Scenario: Storage adapter is inspected
- **WHEN** the storage adapter is inspected
- **THEN** server-side object operations share one internal MinIO client
- **AND** presigned upload URL generation is the only code path that uses the externally reachable endpoint setting
