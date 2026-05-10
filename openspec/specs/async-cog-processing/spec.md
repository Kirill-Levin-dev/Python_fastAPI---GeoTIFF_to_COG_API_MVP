# async-cog-processing Specification

## Purpose
TBD - created by archiving change add-geotiff-cog-api-mvp. Update Purpose after archive.
## Requirements
### Requirement: COG processing enqueue
The system SHALL enqueue COG processing through Redis-backed RQ only after upload
completion verifies ownership, expiration, object existence, and raster format.

#### Scenario: Valid completion enqueues processing
- **WHEN** completion succeeds for a valid uploaded raster
- **THEN** the system enqueues an RQ job containing the file identifier
- **AND** the file processing status becomes `queued`

#### Scenario: Invalid completion does not enqueue
- **WHEN** completion fails because the upload is expired, missing, unauthorized, or invalid
- **THEN** the system does not enqueue a COG processing job

### Requirement: RQ worker processing
The system SHALL process queued COG jobs with an RQ worker backed by Redis.

#### Scenario: Worker starts processing
- **WHEN** an RQ worker consumes a queued COG processing job
- **THEN** the system sets the file processing status to `processing`

#### Scenario: Worker reads original object
- **WHEN** an RQ worker processes a file
- **THEN** the worker reads the original upload from the stored original bucket/object key in MinIO

### Requirement: COG generation
The system SHALL convert valid uploaded rasters into Cloud Optimized GeoTIFF
files using rasterio-facing application code.

#### Scenario: COG generation succeeds
- **WHEN** an RQ worker successfully converts an uploaded raster
- **THEN** the generated COG is stored in MinIO at a server-generated COG bucket/object key
- **AND** PostgreSQL stores the generated COG bucket/object key
- **AND** PostgreSQL does not store a generated COG access URL
- **AND** the file processing status becomes `succeeded`

#### Scenario: Direct GDAL command not required
- **WHEN** the system performs raster validation or COG generation
- **THEN** application code uses rasterio-facing interfaces
- **AND** application code does not require direct GDAL command execution

### Requirement: Processing failure status
The system SHALL persist failed processing outcomes in PostgreSQL.

#### Scenario: COG conversion fails
- **WHEN** an RQ worker cannot convert an uploaded raster into a COG
- **THEN** the system sets processing status to `failed`
- **AND** the system stores a concise failure reason

### Requirement: Durable processing status
PostgreSQL SHALL be the authoritative source for user-visible processing status.
Redis progress data SHALL be treated as transient, and status reads MUST work
without Redis progress keys.

#### Scenario: Status available without Redis progress
- **WHEN** a user requests file status and no Redis progress key exists
- **THEN** the system returns the durable processing status from PostgreSQL

#### Scenario: Redis progress does not override durable status
- **WHEN** a user requests file status and Redis progress exists
- **THEN** PostgreSQL status remains authoritative

### Requirement: Idempotent worker jobs
The system SHALL handle duplicate RQ jobs without corrupting durable file state.

#### Scenario: Duplicate job after success
- **WHEN** an RQ worker receives a job for a file whose processing status is already `succeeded`
- **THEN** the worker skips conversion
- **AND** the status remains `succeeded`

#### Scenario: Duplicate active job
- **WHEN** an RQ worker receives a duplicate job for a file that is already being processed
- **THEN** the worker does not start a conflicting conversion for the same file

