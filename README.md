# VarMT

VarMT ingests VEP-annotated VCF files into PostgreSQL and serves aggregated variant frequencies across sample collections through a Streamlit web browser.

- Aggregates allele frequencies per collection; each ingested VCF becomes a new collection
- Searches by genomic window, gene, rsID list (CSV) or [GA4GH VRS](https://vrs.ga4gh.org/) ID
- Shows only frequency bins above a minimum MAF, never exact values
- Keycloak login, per-user search log and rate limits
- Runs with Docker Compose; the web app connects with a read-only database user

**Documentation: <https://biogemt.github.io/varMT/>**

## Quick start

Requires Docker with Compose.

```bash
cp .env.example .env        # then set the passwords and secrets
docker compose up -d --build

# Load the sample data and create the indexes
./docker/ingest.sh res/data/subset_grch38.vep.vcf \
  http://ftp.1000genomes.ebi.ac.uk/vol1/ftp/technical/reference/GRCh38_reference_genome/GRCh38_full_analysis_set_plus_decoy_hla.fa
./docker/indexing.sh
```

Then browse to <http://localhost:8502>.

Your own VCFs must be GRCh38, normalized with `bcftools norm -m -any -f GRCh38.fa`, then annotated with Ensembl VEP. See [Data ingestion](https://biogemt.github.io/varMT/ingestion/).

## Documentation

- [Installation](https://biogemt.github.io/varMT/installation/)
- [Data ingestion](https://biogemt.github.io/varMT/ingestion/)
- [Browser policy](https://biogemt.github.io/varMT/browser-policy/)
- [Authentication](https://biogemt.github.io/varMT/authentication/)
- [Search log & rate limits](https://biogemt.github.io/varMT/search-log/)
- [Manual installation & CLI](https://biogemt.github.io/varMT/manual-install/)
- [Development](https://biogemt.github.io/varMT/development/)
- [Database schema](https://biogemt.github.io/varMT/database/)

The sources are in [`docs/`](docs/).
