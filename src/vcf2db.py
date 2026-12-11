import os.path
import glob

from vcf2db_cli import setup_args
from utils.db_utils import *
from utils.setup_logging import setup_logging
from utils.chromosomes import normalize_chromosome
from utils.vrs import FastaDataProxy, GRCH38, vrs_id
from utils.vep_utils import parse_csq_header, extract_gene_symbols_from_csq, extract_rsid_from_csq, extract_annotations_from_csq

import pysam
import psycopg2

logger = setup_logging()

def process_data(vcf_path: str, db_name: str, db_user: str, db_password: str, db_host: str, ref_genome: str, fasta: str) -> None:
    """
    Process VCF files and insert data into the database.
    """
    if ref_genome != 'GRCh38':
        raise ValueError(f"Only GRCh38 is supported, not {ref_genome}")
    data_proxy = FastaDataProxy(fasta)

    logging.info("Trying to process data")
    conn = psycopg2.connect(dbname=db_name, user=db_user, password=db_password, host=db_host)
    logging.info("Connected to the database")

    try:
        if os.path.isdir(vcf_path):
            vcf_files = sorted(glob.glob(os.path.join(vcf_path, "*.vcf")))
        else:
            vcf_files = [vcf_path]

        logging.info(f"Found {len(vcf_files)} VCF files to process: {vcf_files}")

        for vcf_file in vcf_files:
            cur = conn.cursor()

            try:
                logging.info(f"Processing {vcf_file}")
                vcf = pysam.VariantFile(vcf_file, 'r')

                # Parse CSQ header once per file
                csq_index = parse_csq_header(vcf.header) if 'CSQ' in vcf.header.info else None
                if csq_index is None:
                    raise ValueError(f"{vcf_file} has no VEP CSQ annotation; annotate it with VEP before ingestion")

                sample_count = len(vcf.header.samples)
                cur.execute(insert_collection(), (sample_count,))
                collection_id = cur.fetchone()[0]

                processed = skipped = 0
                for record in vcf:
                    chromosome = normalize_chromosome(record.chrom)
                    # VRS covers only sequence alleles on the primary chromosomes (no *, <DEL>, alt contigs)
                    if chromosome not in GRCH38 or not record.alts or any(set(alt) - set('ACGTN') for alt in record.alts):
                        skipped += 1
                        continue
                    position = record.pos
                    reference = record.ref

                    cur.execute(insert_variant_location(), (chromosome, position, reference, ref_genome))
                    var_location_id = cur.fetchone()[0]

                    csq_annotations = record.info.get("CSQ") if csq_index else None

                    if csq_annotations and csq_index:
                        gene_symbols = extract_gene_symbols_from_csq(csq_annotations, csq_index)

                        for symbol in gene_symbols: # a single variant can be associated with multiple genes
                            cur.execute(insert_gene(), (symbol,))
                            gene_id = cur.fetchone()[0]
                            cur.execute(insert_gene_location(), (gene_id, var_location_id))

                    an_info = record.info.get('AN', None)
                    for i, alt_allele in enumerate(record.alts):
                        rs_id = None
                        if csq_annotations and csq_index:
                            rs_id = extract_rsid_from_csq(csq_annotations, csq_index)
                        if not rs_id: #fall back to VCF ID column if not in CSQ
                            rs_id = record.id if record.id and record.id != '.' else None

                        cur.execute(insert_variant(), (var_location_id, rs_id, alt_allele, vrs_id(data_proxy, chromosome, position, reference, alt_allele)))
                        variant_id = cur.fetchone()[0]

                        if csq_annotations and csq_index:
                            annotations = extract_annotations_from_csq(csq_annotations, csq_index)
                            for ann in annotations:
                                cur.execute(insert_variant_vep_annotation(), (
                                    variant_id,
                                    ann['transcript_id'],
                                    ann['hgvs_c'],
                                    ann['hgvs_p'],
                                    ann['consequence'],
                                    ann['impact']
                                ))

                        ac_info = record.info['AC']
                        if isinstance(ac_info, tuple):
                            allele_count = ac_info[i]
                        else:
                            allele_count = ac_info
                        
                        genotypes = [sample['GT'] for sample in record.samples.values()]
                        hom_ref_count = het_count = hom_alt_count = missing_count = 0
                        for gt in genotypes:
                            if gt is None or None in gt: # ./., 0/., ...missing genotypes
                                missing_count += 1
                            elif gt == (0, 0):
                                hom_ref_count += 1
                            elif gt == (i+1, i+1):
                                hom_alt_count += 1
                            elif (i+1) in gt and 0 in gt:
                                het_count += 1

                        cur.execute(insert_variant_frequency(), (variant_id, collection_id, allele_count, an_info, hom_ref_count, hom_alt_count, het_count, missing_count))
                    
                    processed += 1
                    if processed % 10000 == 0: # log and commit every 10,000 records
                        logging.info(f"Processed {processed} records from {vcf_file}")
                        conn.commit()

                vcf.close()
                conn.commit()
                if skipped:
                    logging.warning(f"Skipped {skipped} records of {vcf_file} outside the GRCh38 primary chromosomes or with non-sequence alleles")
                logging.info(f"Successfully processed {vcf_file} with {processed} records.")

            except Exception as e:
                conn.rollback()
                logging.error(f"Error processing {vcf_file}: {e}")
                raise
            finally:
                cur.close()
    finally:
        conn.close()

def main() -> None:
    args = setup_args()

    if args.create:
        create_database(dbname=args.database, user=args.username, password=args.password, host=args.host)

    if args.tables:
        create_tables(dbname=args.database, user=args.username, password=args.password, host=args.host)

    if args.insert:
        process_data(
            vcf_path=args.vcf,
            db_name=args.database,
            db_user=args.username,
            db_password=args.password,
            db_host=args.host,
            ref_genome=args.reference_genome,
            fasta=args.fasta
        )

    if args.indexes:
        create_indexes(dbname=args.database, user=args.username, password=args.password, host=args.host)

if __name__ == '__main__':
    main()