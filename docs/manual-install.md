# Manual installation & CLI

Use this only if you don't want to run Docker. It requires a PostgreSQL server you manage yourself.

## Environment

Requires Python 3.12, for example with conda:

```bash
conda create -n varMTenv python=3.12
conda activate varMTenv
pip install -r environment.txt
```

## Database authentication

A [.pgpass](https://www.postgresql.org/docs/current/libpq-pgpass.html) file is recommended. You can also pass the password directly with `-p`.

## Ingestion

```bash
python3 src/vcf2db.py -d database_name -u username -l host -c -t -i -x -v path/to/vcf -f path/to/GRCh38.fa
```

Or step by step:

```bash
# Create database and tables
python3 src/vcf2db.py -d myvariantdb -u postgres -l localhost -c -t -v data/
# Insert VCF files
python3 src/vcf2db.py -d myvariantdb -u postgres -l localhost -i -v data/ -f path/to/GRCh38.fa
# Create indexes, after loading data
python3 src/vcf2db.py -d myvariantdb -u postgres -l localhost -x
```

The same [input requirements](ingestion.md#input-requirements) apply as with Docker.

!!! warning
    `-c` deletes and recreates the target database. Use it only against disposable data.

## CLI reference

These arguments apply both here and to `vcf2db.py` calls via `docker compose run --rm admin`.

**Database connection**

- `-d, --database`: PostgreSQL database name (required)
- `-u, --username`: PostgreSQL username (required)
- `-p, --password`: PostgreSQL password (optional if using `.pgpass`)
- `-l, --host`: PostgreSQL host name (required)

**Database operations**

- `-c, --create`: Delete and recreate database if existing
- `-t, --tables`: Create the database tables
- `-i, --insert`: Insert VCF data into tables
- `-x, --indexes`: Create indexes on tables

**Data input**

- `-v, --vcf`: Path to VCF file or directory containing VCF files
- `-f, --fasta`: GRCh38 FASTA (local path or URL, indexed with `.fai`) used to compute VRS IDs (required with `-i`)
- `-r, --reference_genome`: Reference genome version (optional, default `GRCh38`; only GRCh38 is supported)

## Web interface

Create `config/db_connection.yml` with the database connection parameters (omit the password to use `.pgpass`), then:

```bash
streamlit run src/streamlit_app.py
```

For login, also create `.streamlit/secrets.toml` (not tracked by Git) pointing to a running Keycloak with the `varmt` realm:

```toml
[auth]
redirect_uri = "http://localhost:8501/oauth2callback"
cookie_secret = "<random string>"
client_id = "varmt"
client_secret = "<secret of the varmt client>"
server_metadata_url = "http://localhost:8180/realms/varmt/.well-known/openid-configuration"
```

The `redirect_uri` must be one of the `varmt` client's valid redirect URIs in Keycloak.
