# api-code-architecture Specification

## Purpose
TBD - created by archiving change simplify-geotiff-api-architecture. Update Purpose after archive.
## Requirements
### Requirement: Behavior-preserving refactor
The system SHALL preserve the existing MVP API behavior while simplifying the
internal implementation.

#### Scenario: Existing MVP flow still works
- **WHEN** a client completes registration, login, signed upload initiation, direct MinIO upload, upload completion, asynchronous COG processing, status reads, file listing, and COG access
- **THEN** the flow succeeds with the same endpoint paths and response fields as before the refactor

#### Scenario: Existing authorization behavior still works
- **WHEN** a user attempts to access upload, status, listing, processing, or COG data owned by another user
- **THEN** the system rejects the request as it did before the refactor

#### Scenario: Existing authentication behavior still works
- **WHEN** a user registers, logs in, and calls protected endpoints with a valid JWT bearer token
- **THEN** the system authenticates the user with the same password hashing and token validation behavior as before the refactor

### Requirement: Whole-project source refactor
All handwritten project source files SHALL be reviewed and refactored where
needed to reduce complexity while preserving behavior.

#### Scenario: Application modules are reviewed
- **WHEN** the refactor is implemented
- **THEN** all handwritten modules under `app/` are reviewed for responsibility boundaries, concise functions, direct imports, and unnecessary exception handling

#### Scenario: Supporting project files are reviewed
- **WHEN** the refactor is implemented
- **THEN** tests, Docker Compose configuration, environment examples, and project configuration are updated where needed to match the simplified architecture

### Requirement: Thin HTTP handlers
FastAPI route handlers SHALL be limited to HTTP concerns and delegate business
workflows to focused application services.

#### Scenario: Route delegates upload completion
- **WHEN** the upload completion route is inspected
- **THEN** the route resolves dependencies and calls an application service for ownership checks, expiration handling, object checks, raster validation, status transitions, and queueing

#### Scenario: Route delegates COG access
- **WHEN** the COG access route is inspected
- **THEN** the route resolves dependencies and calls an application service for ownership checks, status gating, TiTiler target derivation, and TiTiler-backed response handling

### Requirement: Focused service responsibilities
Application services SHALL have focused responsibilities and explicit
dependencies for database sessions, storage, queueing, raster work, and TiTiler
access.

#### Scenario: Upload service owns upload workflow
- **WHEN** upload initiation or completion behavior changes
- **THEN** the primary business rules are located in upload service code rather than in FastAPI route functions

#### Scenario: Worker service owns processing workflow
- **WHEN** COG processing behavior changes
- **THEN** the primary processing rules are located in worker service code rather than in the RQ entrypoint

### Requirement: Declared dependencies import directly
Runtime modules SHALL import declared project dependencies directly and MUST NOT
hide missing required packages behind optional import fallbacks.

#### Scenario: Required dependency is missing
- **WHEN** a declared runtime dependency such as MinIO, Redis, RQ, or rasterio is missing
- **THEN** application startup or the relevant command fails clearly with the import error instead of using placeholder classes

### Requirement: Narrow exception handling
The implementation SHALL catch exceptions only at boundaries where it can add
domain meaning, update durable state, or translate an infrastructure error into
an HTTP response.

#### Scenario: Storage object missing
- **WHEN** MinIO reports that an expected object is missing
- **THEN** storage code translates that condition into a domain-specific missing-object error

#### Scenario: Unexpected programming error
- **WHEN** an unexpected programming error occurs outside a defined infrastructure boundary
- **THEN** the code does not suppress it with a broad generic handler

### Requirement: Concise function decomposition
Functions SHALL be decomposed so each function handles one workflow step,
decision, or side effect at the level of the MVP.

#### Scenario: Completion workflow is inspected
- **WHEN** the upload completion implementation is inspected
- **THEN** expiration handling, object metadata loading, raster validation, persistence, and queueing are separated into named functions or methods

#### Scenario: Processing workflow is inspected
- **WHEN** the COG processing implementation is inspected
- **THEN** job eligibility, status transition, COG generation, success persistence, and failure persistence are separated into named functions or methods

