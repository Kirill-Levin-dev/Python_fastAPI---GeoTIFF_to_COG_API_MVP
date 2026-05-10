# signed-url-raster-upload Specification

## Purpose
TBD - created by archiving change add-geotiff-cog-api-mvp. Update Purpose after archive.
## Requirements
### Requirement: Signed upload initiation
The system SHALL allow an authenticated user to initiate a GeoTIFF upload and
receive a short-lived signed MinIO upload URL.

#### Scenario: Upload initiation succeeds
- **WHEN** an authenticated user initiates an upload
- **THEN** the system creates a file record owned by that user
- **AND** the file record has upload status `pending`
- **AND** the response includes a file identifier, signed upload URL, and expiration timestamp

#### Scenario: Upload initiation requires authentication
- **WHEN** an unauthenticated client initiates an upload
- **THEN** the system rejects the request
- **AND** no file record is created

### Requirement: Server-generated object identity
The system SHALL generate MinIO bucket and object key identifiers for uploads
and MUST NOT accept trusted object paths from clients.

#### Scenario: Server-generated upload key
- **WHEN** an authenticated user initiates an upload
- **THEN** the system stores a server-generated original bucket and object key
- **AND** the object key is namespaced by the owning user and file identifier

#### Scenario: Client object path ignored
- **WHEN** an authenticated user initiates an upload with client-supplied object path data
- **THEN** the system does not use that path as the trusted stored object key

### Requirement: Bucket and key persistence
The system SHALL store bucket/object key identifiers and status fields in
PostgreSQL and MUST NOT store signed URLs or derived access URLs in PostgreSQL.

#### Scenario: Signed URL is derived
- **WHEN** the system returns an upload initiation response
- **THEN** the signed upload URL is derived from the stored bucket/object key
- **AND** the signed upload URL itself is not persisted in PostgreSQL

#### Scenario: Access URL is derived
- **WHEN** the system returns a file response that includes an access URL
- **THEN** the URL is derived from stored bucket/object key fields
- **AND** the URL itself is not persisted in PostgreSQL

### Requirement: Direct MinIO upload path
The system SHALL support uploading file bytes directly to MinIO through the
signed upload URL and MUST NOT require FastAPI to receive the upload bytes.

#### Scenario: Client uploads through signed URL
- **WHEN** a client uploads file bytes using the signed upload URL before it expires
- **THEN** MinIO stores the object at the server-generated bucket/object key

### Requirement: Upload completion confirmation
The system SHALL provide an authenticated completion endpoint for clients to
confirm that direct MinIO upload has finished.

#### Scenario: Completion checks expected object
- **WHEN** the owning user calls the completion endpoint before the signed upload expiration
- **THEN** the system checks that the expected MinIO object exists at the stored bucket/object key

#### Scenario: Missing object rejected
- **WHEN** the owning user calls the completion endpoint and the expected MinIO object does not exist
- **THEN** the system rejects completion
- **AND** processing is not enqueued

#### Scenario: Non-owner completion rejected
- **WHEN** a user calls the completion endpoint for a file owned by another user
- **THEN** the system rejects the request
- **AND** the file status is not changed

### Requirement: Expired upload completion
The system SHALL mark still-pending uploads as `expired` when completion is
requested after the stored signed upload expiration timestamp.

#### Scenario: Pending upload expired on completion
- **WHEN** the owning user calls the completion endpoint after the signed upload expiration timestamp
- **AND** the upload status is `pending`
- **THEN** the system sets upload status to `expired`
- **AND** processing status remains `not_started`
- **AND** processing is not enqueued

#### Scenario: Already queued upload not expired by retry
- **WHEN** the owning user retries completion after the signed upload expiration timestamp
- **AND** processing status is already `queued`, `processing`, or `succeeded`
- **THEN** the system returns the current file status
- **AND** the system does not change upload status to `expired`

### Requirement: Completion-time raster validation
The system SHALL verify that a completed upload is a GeoTIFF-compatible raster
before processing starts.

#### Scenario: Valid raster accepted
- **WHEN** the owning user completes an upload before expiration
- **AND** the expected MinIO object exists and is a GeoTIFF-compatible raster
- **THEN** the system sets upload status to `uploaded`
- **AND** the system makes the file eligible for COG processing

#### Scenario: Invalid raster rejected
- **WHEN** the owning user completes an upload before expiration
- **AND** the expected MinIO object is not a GeoTIFF-compatible raster
- **THEN** the system sets upload status to `rejected`
- **AND** the system sets processing status to `failed`
- **AND** the system records a concise failure reason
- **AND** processing is not enqueued

### Requirement: File status and listing
The system SHALL allow an authenticated user to read status for owned files and
list only their own files.

#### Scenario: Owner reads file status
- **WHEN** an authenticated user requests status for a file they own
- **THEN** the response includes upload status and processing status

#### Scenario: Non-owner status rejected
- **WHEN** an authenticated user requests status for a file owned by another user
- **THEN** the system rejects the request

#### Scenario: User lists own files
- **WHEN** an authenticated user requests their file list
- **THEN** the response contains only files owned by that user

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

