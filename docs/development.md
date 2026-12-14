# Development

## Running tests

The tests need a PostgreSQL server where they can create and drop a test database. Use a throwaway container (separate from the Compose `db`), with the [Python environment](manual-install.md#environment) active:

```bash
docker run --rm -d --name varmt-test-db -p 127.0.0.1:5433:5432 -e POSTGRES_PASSWORD=test postgres:17
TEST_DB_PASSWORD=test PGPORT=5433 python -m pytest tests/
docker stop varmt-test-db
```

`TEST_DB_NAME`, `TEST_DB_USER` and `TEST_DB_HOST` default to `varmt_test`, `postgres` and `localhost`.

## Project layout

| Path | Contents |
|---|---|
| `src/vcf2db.py`, `src/vcf2db_cli.py` | Ingestion CLI |
| `src/streamlit_app.py`, `src/pages/` | Web interface |
| `src/queries/` | Centralized SQL (variant queries, search log) |
| `src/utils/` | Database, auth, VEP parsing, VRS IDs, frequency bins, rate limits, logging |
| `docker/` | Container scripts (`ingest.sh`, `indexing.sh`, startup, reader role) and the Keycloak realm |
| `config/` | `browser_policy.yml` (tracked), `db_connection.yml` (local, not tracked) |
| `res/` | Sample VCF and the script that rebuilds it, Ensembl gene mapping |
| `tests/` | Pytest suite |
| `docs/` | This documentation |

## Documentation

The docs are built with [MkDocs Material](https://squidfunk.github.io/mkdocs-material/) from `docs/` and published to GitHub Pages on every push to `main`. To preview locally:

```bash
pip install mkdocs-material
mkdocs serve
```
