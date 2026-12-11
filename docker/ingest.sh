#!/bin/bash

set -e

if [ -z "$1" ] || [ -z "$2" ]; then
    echo "Usage: $0 <path-to-vcf-file> <GRCh38 FASTA: local path or URL, indexed with .fai>"
    exit 1
fi

VCF_PATH=$(realpath "$1")
VCF_NAME=$(basename "$VCF_PATH")

# A local FASTA (and its .fai) is mounted read-only; a URL is read remotely
REFERENCE_MOUNT=()
REFERENCE="$2"
if [ -f "$2" ]; then
    REFERENCE_MOUNT=(-v "$(dirname "$(realpath "$2")")":/ref:ro)
    REFERENCE=/ref/$(basename "$2")
fi

# Input VCFs must be normalized before VEP annotation; check it without changing the file
echo "Checking that $VCF_NAME is normalized against $2 ..."
if ! SUMMARY=$(docker run --rm -v "$VCF_PATH":/in/"$VCF_NAME":ro "${REFERENCE_MOUNT[@]}" -w /tmp staphb/bcftools:1.21 \
        bcftools norm -m -any --check-ref e -f "$REFERENCE" /in/"$VCF_NAME" -Ou -o /dev/null 2>&1); then
    echo "$SUMMARY" | tail -5
    echo "Error: normalization check failed. Check that the VCF and FASTA use the same GRCh38 reference and chromosome names."
    exit 1
fi

# bcftools reports: total/split/joined/realigned/removed/skipped
IFS=/ read -r TOTAL SPLIT _ REALIGNED _ _ <<< "$(echo "$SUMMARY" | awk -F'\t' '/^Lines/ {print $2}')"
if [ -z "$TOTAL" ]; then
    echo "$SUMMARY" | tail -5
    echo "Error: could not read the bcftools norm summary."
    exit 1
fi
if [ "$SPLIT" -ne 0 ] || [ "$REALIGNED" -ne 0 ]; then
    echo "Error: $VCF_NAME is not normalized: $SPLIT multiallelic records to split, $REALIGNED records to left-align or trim."
    echo "Run 'bcftools norm -m -any -f <GRCh38 FASTA>' before VEP annotation, then ingest the annotated file."
    exit 1
fi
echo "OK: $TOTAL records already normalized."

docker compose -f "$(dirname "$0")/../docker-compose.yml" run --rm \
    -v "$VCF_PATH":/tmp/"$VCF_NAME":ro "${REFERENCE_MOUNT[@]}" admin \
    python3 /app/src/vcf2db.py -d varmt -u postgres -l db -i -v /tmp/"$VCF_NAME" -f "$REFERENCE"
