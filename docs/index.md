# VarMT

VarMT ingests VEP-annotated VCF files into PostgreSQL and serves aggregated variant frequencies across sample collections through a Streamlit web browser with login, query limits and frequency binning.

## Architecture

Docker Compose runs five containers:

| Service | Role |
|---|---|
| `db` | PostgreSQL holding the variant database (`varmt`) |
| `admin` | One-off: creates tables and the read-only `varmt_reader` user, runs ingestion and indexing |
| `app` | Streamlit UI, connected as `varmt_reader` (read-only except for adding rows to `query_log`) |
| `keycloak` | User accounts and login |
| `keycloak-db` | Keycloak's own PostgreSQL |

## Contents

- [Installation](installation.md): configure `.env`, start the containers, reach the UI
- [Data ingestion](ingestion.md): input requirements, importing collections, indexes, sample data
- [Browser policy](browser-policy.md): query window, MAF threshold, frequency bins
- [Authentication](authentication.md): Keycloak realm, login flow, email
- [Search log & rate limits](search-log.md): what is logged and how searches are limited
- [Manual installation & CLI](manual-install.md): running without Docker, `vcf2db.py` reference
- [Development](development.md): tests and project layout
- [Database schema](database.md): tables, relationships, sample queries
