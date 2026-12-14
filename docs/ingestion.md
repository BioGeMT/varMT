# Data ingestion

## Input requirements

Input VCFs must be:

- **GRCh38**
- **Normalized** with `bcftools norm -m -any -f GRCh38.fa` (one alternate allele per record, indels left-aligned)
- **Annotated with Ensembl VEP** (a `CSQ` INFO field), after normalization

The FASTA must use the same chromosome names as the VCF (`chr19` or `19`). It is also used to compute a [GA4GH VRS](https://vrs.ga4gh.org/) ID for each variant, so its primary chromosomes must have the GRCh38 lengths. Records on other contigs (alt, decoy) or with non-sequence alleles (`*`, `<DEL>`) are skipped with a warning.

## Ingest a VCF

```bash
./docker/ingest.sh /path/to/your.vcf /path/to/GRCh38.fa
```

The script first checks normalization against the FASTA (a local file with its `.fai` index, or a URL) and refuses files that are not normalized or whose reference alleles do not match it. Files without a VEP `CSQ` annotation are refused at ingestion.

It then runs the ingestion in a temporary `admin` container (`docker compose run --rm admin ...`), with the VCF mounted read-only. Each call adds a new collection, so run it once per VCF file. Collections accumulate over time; adding one needs no container restart and no re-indexing.

## Create indexes

Once, after the first ingestion:

```bash
./docker/indexing.sh
```

Runs in a temporary `admin` container, like ingestion, and creates the indexes that make queries fast on large datasets. PostgreSQL maintains them automatically for later ingestions.

## Sample data

`res/data/subset_grch38.vep.vcf` holds 6 [1000 Genomes](http://www.internationalgenome.org/) samples (GRCh38, region `chr19:400000-500000`), normalized and annotated with Ensembl VEP. Ingest it with:

```bash
./docker/ingest.sh res/data/subset_grch38.vep.vcf http://ftp.1000genomes.ebi.ac.uk/vol1/ftp/technical/reference/GRCh38_reference_genome/GRCh38_full_analysis_set_plus_decoy_hla.fa
```

`./res/make_sample_vcf.sh` rebuilds it and shows the expected order: normalize, then annotate with VEP.
