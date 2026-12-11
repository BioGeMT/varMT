import psycopg2
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def create_database(dbname: str, user: str, password: str, host: str) -> None:
    """
    Creates a PostgreSQL database with the specified name.
    If the database already exists, it will be dropped and recreated.

    Args:
        dbname (str): Name of the database to create.
        user (str): PostgreSQL user name.
        password (str): PostgreSQL user password.
        host (str): PostgreSQL host name.
        
    Returns:
        None
    """
    logger.info("Creating database...")
    conn = psycopg2.connect(dbname='postgres', user=user, password=password, host=host)
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute(f"DROP DATABASE IF EXISTS {dbname}")
    cur.execute(f"CREATE DATABASE {dbname}")
    cur.close()
    conn.close()

    logger.info("Database created correctly")

def create_tables(dbname: str, user: str, password: str, host: str) -> None:
    """
    Create the necessary tables in the PostgreSQL database.

    Args:
        dbname (str): Name of the database.
        user (str): PostgreSQL user name.
        password (str): PostgreSQL user password.
        host (str): PostgreSQL host name.

    Returns:
        None
    """
    logger.info("Creating tables...")
    conn = psycopg2.connect(dbname=dbname, user=user, password=password, host=host)

    cur = conn.cursor()

    cur.execute("""
                CREATE TABLE IF NOT EXISTS variant_locations(
                    id SERIAL PRIMARY KEY,
                    chromosome TEXT NOT NULL,
                    position INTEGER NOT NULL,
                    reference_allele TEXT NOT NULL,
                    genome_version TEXT NOT NULL,
                    UNIQUE (chromosome, position, reference_allele, genome_version)
                );
                """)

    cur.execute("""
            CREATE TABLE IF NOT EXISTS variants(
                id SERIAL PRIMARY KEY,
                variant_location_id INTEGER NOT NULL,
                rs_id TEXT,
                alternate_allele TEXT NOT NULL,
                vrs_id TEXT NOT NULL UNIQUE,
                FOREIGN KEY (variant_location_id) REFERENCES variant_locations (id),
                UNIQUE (variant_location_id, alternate_allele)
            );
            """)
    
    cur.execute("""
            CREATE TABLE IF NOT EXISTS collections(
                id SERIAL PRIMARY KEY,
                sample_count INTEGER NOT NULL
            );
            """)
    
    cur.execute("""
            CREATE TABLE IF NOT EXISTS variant_frequencies(
                id SERIAL PRIMARY KEY,
                variant_id INTEGER NOT NULL,
                collection_id INTEGER NOT NULL,
                alternate_allele_count INTEGER NOT NULL,
                allele_number INTEGER NOT NULL,
                hom_ref_count INTEGER NOT NULL,
                hom_alt_count INTEGER NOT NULL,
                het_count INTEGER NOT NULL,
                missing_count INTEGER NOT NULL,
                FOREIGN KEY (variant_id) REFERENCES variants (id),
                FOREIGN KEY (collection_id) REFERENCES collections (id),
                UNIQUE (variant_id, collection_id)
            );
            """)
    
    cur.execute("""
            CREATE TABLE IF NOT EXISTS genes(
                id SERIAL PRIMARY KEY,
                symbol TEXT NOT NULL,
                UNIQUE (symbol)
            );
            """)
    
    cur.execute("""
            CREATE TABLE IF NOT EXISTS gene_locations(
                id SERIAL PRIMARY KEY,
                gene_id INTEGER NOT NULL,
                variant_location_id INTEGER NOT NULL,
                FOREIGN KEY (gene_id) REFERENCES genes (id),
                FOREIGN KEY (variant_location_id) REFERENCES variant_locations (id),
                UNIQUE (gene_id, variant_location_id)
            );
            """)

    cur.execute("""
            CREATE TABLE IF NOT EXISTS variant_vep_annotations(
                id SERIAL PRIMARY KEY,
                variant_id INTEGER NOT NULL,
                transcript_id TEXT,
                hgvs_c TEXT,
                hgvs_p TEXT,
                consequence TEXT,
                impact TEXT,
                FOREIGN KEY (variant_id) REFERENCES variants (id)
            );
            """)

    cur.execute("""
            CREATE TABLE IF NOT EXISTS query_log(
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                queried_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                user_id TEXT NOT NULL,
                search_type TEXT NOT NULL,
                chromosome TEXT,
                start_position INTEGER,
                end_position INTEGER,
                gene_symbol TEXT,
                vrs_id TEXT,
                allowed BOOLEAN NOT NULL,
                result_count INTEGER
            );
            CREATE INDEX IF NOT EXISTS query_log_user_time ON query_log (user_id, queried_at);
            """)

    conn.commit()
    cur.close()
    conn.close()

    logger.info("Tables created correctly")


def insert_variant() -> str:
    """
    Returns the SQL query string for inserting or updating a variant in the 'variants' table.
    """
    variant_insert_query = """
                            INSERT INTO variants (variant_location_id, rs_id, alternate_allele, vrs_id)
                            VALUES (%s, %s, %s, %s)
                            ON CONFLICT (variant_location_id, alternate_allele)
                            DO UPDATE SET id = variants.id
                            RETURNING id
                        """
    return variant_insert_query

def insert_variant_location() -> str:
    """
    Returns the SQL query string for inserting or updating a variant location in the 'variant_locations' table.
    """
    variant_location_insert_query = """
                            INSERT INTO variant_locations (chromosome, position, reference_allele, genome_version)
                            VALUES (%s, %s, %s, %s)
                            ON CONFLICT (chromosome, position, reference_allele, genome_version)
                            DO UPDATE SET id = variant_locations.id
                            RETURNING id
                        """
    return variant_location_insert_query

def insert_collection() -> str:
    """
    Returns the SQL query string for inserting a new collection in the 'collections' table.
    """
    collection_insert_query = """
                            INSERT INTO collections (sample_count)
                            VALUES (%s)
                            RETURNING id
                        """
    return collection_insert_query

def insert_variant_frequency() -> str:
    """
    Return the SQL query string for inserting or updating a variant frequency in the 'variant_frequencies' table.
    """
    variant_frequency_insert_query = """
                            INSERT INTO variant_frequencies (variant_id, collection_id, alternate_allele_count, 
                                        allele_number, hom_ref_count, hom_alt_count, het_count, missing_count)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        """
    return variant_frequency_insert_query

def insert_gene() -> str:
    """
    Returns the SQL query string for inserting or updating a gene in the 'genes' table.
    """
    gene_insert_query = """
                            INSERT INTO genes (symbol)
                            VALUES (%s)
                            ON CONFLICT (symbol)
                            DO UPDATE SET id = genes.id
                            RETURNING id
                        """
    return gene_insert_query

def insert_gene_location() -> str:
    """
    Returns the SQL query string for inserting or updating a gene location in the 'gene_locations' table.
    """
    gene_location_insert_query = """
                            INSERT INTO gene_locations (gene_id, variant_location_id)
                            VALUES (%s, %s)
                            ON CONFLICT (gene_id, variant_location_id)
                            DO NOTHING
                        """
    return gene_location_insert_query

def insert_variant_vep_annotation() -> str:
    """
    Returns the SQL query string for inserting a variant annotation in the 'variant_vep_annotations' table.
    """
    variant_vep_annotation_insert_query = """
                            INSERT INTO variant_vep_annotations (variant_id, transcript_id, hgvs_c, hgvs_p, consequence, impact)
                            VALUES (%s, %s, %s, %s, %s, %s)
                        """
    return variant_vep_annotation_insert_query

def create_indexes(dbname: str, user: str, password: str, host: str) -> None:
    """
    Create indexes for VarMT database.

    Args:
        dbname (str): Name of the database.
        user (str): PostgreSQL user name.
        password (str): PostgreSQL user password.
        host (str): PostgreSQL host name.

    Returns:
        None
    """

    conn = psycopg2.connect(dbname=dbname, user=user, password=password, host=host)
    cur = conn.cursor()

    logger.info("Creating database indexes...")

    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_variant_locations_chr_pos ON variant_locations (chromosome, position);",
        "CREATE INDEX IF NOT EXISTS idx_variant_locations_position ON variant_locations (position);",
        "CREATE INDEX IF NOT EXISTS idx_genes_symbol ON genes (symbol);",

        # Foreign key indexes for join optimization
        "CREATE INDEX IF NOT EXISTS idx_variants_location_id ON variants (variant_location_id);",
        "CREATE INDEX IF NOT EXISTS idx_variant_frequencies_variant_id ON variant_frequencies (variant_id);",
        "CREATE INDEX IF NOT EXISTS idx_variant_frequencies_collection_id ON variant_frequencies (collection_id);",
        "CREATE INDEX IF NOT EXISTS idx_gene_locations_gene_id ON gene_locations (gene_id);",
        "CREATE INDEX IF NOT EXISTS idx_gene_locations_variant_location_id ON gene_locations (variant_location_id);",
        "CREATE INDEX IF NOT EXISTS idx_variant_vep_annotations_variant_id ON variant_vep_annotations (variant_id);"
    ]

    try:
        for index in indexes:
            logger.info(f"Creating index: {index.split('ON')[1]}")
            cur.execute(index)
        
        conn.commit()
        logger.info("Indexes created successfully.")
    except Exception as e:
        conn.rollback()
        logger.error(f"Error creating indexes: {e}")
        raise
    finally:
        cur.close()
        conn.close()