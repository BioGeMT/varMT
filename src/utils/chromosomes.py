def normalize_chromosome(chromosome: str) -> str:
    """Return the chromosome name without the 'chr' prefix, e.g. chr19 -> 19 and chrM -> MT."""
    chromosome = str(chromosome).strip()
    if chromosome[:3].lower() == 'chr':
        chromosome = chromosome[3:]
    return 'MT' if chromosome.upper() == 'M' else chromosome
