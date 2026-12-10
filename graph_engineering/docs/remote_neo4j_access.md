
# Remote Neo4j Access Setup

## 1. Objective

Enable Member 4's FastAPI backend to access the live AtmoGraph Neo4j database hosted on Member 1's laptop through a private Tailscale network.

The database remains hosted on Member 1's machine. FastAPI retrieves graph data remotely rather than depending on a static graph JSON export.

## 2. Network Architecture

- Database host: Member 1's Windows laptop
- Database: `amtograph`
- Neo4j edition: Enterprise
- Neo4j version: 2026.10.2
- Protocol: Bolt
- Bolt port: `7687`
- Private network: Tailscale

Connection format:

`bolt://<NEO4J_TAILSCALE_IP>:7687`

## 3. Neo4j Network Configuration

The following settings were added to the active DBMS `neo4j.conf`:

```properties
server.bolt.enabled=true
server.bolt.additional_listen_addresses=<NEO4J_TAILSCALE_IP>:7687
server.bolt.advertised_address=<NEO4J_TAILSCALE_IP>:7687
```

The DBMS was restarted to load the configuration.

The active configuration was verified using Neo4j Browser.

Both local and Tailscale Bolt listeners were verified on port 7687.

## 4. Network Security

- Tailscale device sharing was accepted by Member 4.
- A Windows Defender Firewall inbound rule was created.
- The rule allows TCP traffic to Bolt port 7687 from Member 4's specified Tailscale IP and to the Neo4j host's Tailscale IP.
- No router port forwarding is required.

## 5. Database Access Control

A dedicated Neo4j account was created:

`atmo_api`

A custom role was created:

`amtograph_api_readonly`

The role was granted access to the `amtograph` database and read privileges for nodes and relationships.

The API account is intended for graph retrieval only.

Neo4j administrator credentials are not shared with the frontend team.

## 6. FastAPI Environment Configuration

Member 4's backend uses the following environment variables:

```env
NEO4J_URI=bolt://<NEO4J_TAILSCALE_IP>:7687
NEO4J_USERNAME=atmo_api
NEO4J_PASSWORD=<PRIVATE_PASSWORD>
NEO4J_DATABASE=amtograph
```

The actual password must be stored privately in the local `.env` file and excluded from Git.

## 7. Remaining Integration Tasks

The following tasks remain pending verification:

1. Verify TCP connectivity from Member 4's laptop.
2. Verify authentication using the `atmo_api` account.
3. Connect FastAPI using the official Neo4j Python driver.
4. Replace static graph retrieval with live Neo4j queries.
5. Verify live graph rendering in React Flow.

## 8. Expected Data Flow

Member 1's Neo4j Database
→ Tailscale Private Network
→ Member 4's FastAPI Backend
→ React Flow Frontend

## 9. Security Notes

- Never commit `.env` files or database passwords.
- Use the dedicated read-only API account.
- Keep Neo4j administrator credentials private.
- Do not expose the Bolt port directly to the public internet.
