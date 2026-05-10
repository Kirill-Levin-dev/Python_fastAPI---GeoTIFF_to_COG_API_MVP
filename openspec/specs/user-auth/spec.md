# user-auth Specification

## Purpose
TBD - created by archiving change add-geotiff-cog-api-mvp. Update Purpose after archive.
## Requirements
### Requirement: User registration
The system SHALL allow a new user to register with a unique login identifier and
password.

#### Scenario: Successful registration
- **WHEN** an unauthenticated client submits a unique login identifier and valid password
- **THEN** the system creates a user account
- **AND** the response does not include the user's password or password hash

#### Scenario: Duplicate registration rejected
- **WHEN** an unauthenticated client submits a login identifier that already belongs to a user
- **THEN** the system rejects the registration
- **AND** no duplicate user account is created

### Requirement: Secure password storage
The system SHALL store password credentials as secure password hashes and MUST
NOT store plaintext passwords.

#### Scenario: Password is hashed
- **WHEN** a user registration succeeds
- **THEN** the persisted credential is a password hash
- **AND** the plaintext password is not persisted

### Requirement: JWT login
The system SHALL allow a registered user to exchange valid credentials for a JWT
access token.

#### Scenario: Successful login
- **WHEN** a registered user submits valid credentials
- **THEN** the system returns a JWT access token

#### Scenario: Invalid login rejected
- **WHEN** a client submits an unknown login identifier or invalid password
- **THEN** the system rejects the login
- **AND** no JWT access token is returned

### Requirement: Protected endpoint authentication
The system SHALL require a valid JWT bearer token for protected API endpoints.

#### Scenario: Missing token rejected
- **WHEN** a client calls a protected endpoint without a bearer token
- **THEN** the system rejects the request

#### Scenario: Invalid token rejected
- **WHEN** a client calls a protected endpoint with an invalid or expired bearer token
- **THEN** the system rejects the request

#### Scenario: Valid token accepted
- **WHEN** a client calls a protected endpoint with a valid JWT bearer token
- **THEN** the system authenticates the request as the token's user

