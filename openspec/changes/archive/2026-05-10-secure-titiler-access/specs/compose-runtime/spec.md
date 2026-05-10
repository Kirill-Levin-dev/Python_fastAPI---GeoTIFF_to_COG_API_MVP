## ADDED Requirements

### Requirement: Internal TiTiler exposure
The Docker Compose runtime SHALL keep TiTiler reachable by the API over the
Compose network and MUST NOT publish TiTiler as a public host-facing service.

#### Scenario: TiTiler has no public host port
- **WHEN** the Docker Compose configuration is inspected
- **THEN** the TiTiler service does not publish a host port

#### Scenario: API can reach internal TiTiler
- **WHEN** the API service starts in Docker Compose
- **THEN** it has configuration to reach TiTiler through the internal Compose service network
