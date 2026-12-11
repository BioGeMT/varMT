"""GA4GH VRS identifiers for variants, computed from a local or remote GRCh38 FASTA."""

import pysam
from ga4gh.core import ga4gh_identify
from ga4gh.vrs import models, normalize
from ga4gh.vrs.dataproxy import _DataProxy

# GRCh38 primary assembly: chromosome -> (GA4GH sequence ID, length), as listed by SeqRepo
GRCH38 = {
    '1': ('SQ.Ya6Rs7DHhDeg7YaOSg1EoNi3U_nQ9SvO', 248956422),
    '2': ('SQ.pnAqCRBrTsUoBghSD1yp_jXWSmlbdh4g', 242193529),
    '3': ('SQ.Zu7h9AggXxhTaGVsy7h_EZSChSZGcmgX', 198295559),
    '4': ('SQ.HxuclGHh0XCDuF8x6yQrpHUBL7ZntAHc', 190214555),
    '5': ('SQ.aUiQCzCPZ2d0csHbMSbh2NzInhonSXwI', 181538259),
    '6': ('SQ.0iKlIQk2oZLoeOG9P1riRU6hvL5Ux8TV', 170805979),
    '7': ('SQ.F-LrLMe1SRpfUZHkQmvkVKFEGaoDeHul', 159345973),
    '8': ('SQ.209Z7zJ-mFypBEWLk4rNC6S_OxY5p7bs', 145138636),
    '9': ('SQ.KEO-4XBcm1cxeo_DIQ8_ofqGUkp4iZhI', 138394717),
    '10': ('SQ.ss8r_wB0-b9r44TQTMmVTI92884QvBiB', 133797422),
    '11': ('SQ.2NkFm8HK88MqeNkCgj78KidCAXgnsfV1', 135086622),
    '12': ('SQ.6wlJpONE3oNb4D69ULmEXhqyDZ4vwNfl', 133275309),
    '13': ('SQ._0wi-qoDrvram155UmcSC-zA5ZK4fpLT', 114364328),
    '14': ('SQ.eK4D2MosgK_ivBkgi6FVPg5UXs1bYESm', 107043718),
    '15': ('SQ.AsXvWL1-2i5U_buw6_niVIxD6zTbAuS6', 101991189),
    '16': ('SQ.yC_0RBj3fgBlvgyAuycbzdubtLxq-rE0', 90338345),
    '17': ('SQ.dLZ15tNO1Ur0IcGjwc3Sdi_0A6Yf4zm7', 83257441),
    '18': ('SQ.vWwFhJ5lQDMhh-czg06YtlWqu0lvFAZV', 80373285),
    '19': ('SQ.IIB53T8CNeJJdUqzn9V_JnRtQadwWCbl', 58617616),
    '20': ('SQ.-A1QmD_MatoqxvgVxBLZTONHz9-c7nQo', 64444167),
    '21': ('SQ.5ZUqxCmDDgN4xTRbaSjN8LwgZironmB8', 46709983),
    '22': ('SQ.7B7SHsmchAR0dFcDCuSFjJAo7tX87krQ', 50818468),
    'X': ('SQ.w0WZEvgJF0zf_P4yyTzjjv9oW1z61HHP', 156040895),
    'Y': ('SQ.8_liLu1aycC0tPQPFmUaGXJLDs5SbPZ5', 57227415),
    'MT': ('SQ.k3grVkjY-hoWcCUojHw6VU6GE3MZ8Sct', 16569),
}
CHROMOSOMES = {f'ga4gh:{sq}': chrom for chrom, (sq, _) in GRCH38.items()}


class FastaDataProxy(_DataProxy):
    """Serve GRCh38 sequence to vrs-python from a FASTA named either 19 or chr19 (MT or chrM)."""

    def __init__(self, fasta: str):
        self.fasta = pysam.FastaFile(fasta)
        self.names = {}
        for chrom, (_, length) in GRCH38.items():
            for name in (chrom, f'chr{chrom}', 'chrM' if chrom == 'MT' else None):
                if name in self.fasta.references:
                    if self.fasta.get_reference_length(name) != length:
                        raise ValueError(f"{fasta}: {name} has length {self.fasta.get_reference_length(name)}, "
                                         f"not the GRCh38 length {length}")
                    self.names[chrom] = name
                    break

    def _chromosome(self, identifier: str) -> str:
        chrom = CHROMOSOMES.get(identifier) or CHROMOSOMES.get(f'ga4gh:{identifier}')
        if chrom is None or chrom not in self.names:
            raise KeyError(identifier)
        return chrom

    def get_sequence(self, identifier: str, start: int | None = None, end: int | None = None) -> str:
        return self.fasta.fetch(self.names[self._chromosome(identifier)], start, end).upper()

    def get_metadata(self, identifier: str) -> dict:
        chrom = self._chromosome(identifier)
        sq, length = GRCH38[chrom]
        return {'aliases': [f'ga4gh:{sq}', f'GRCh38:{chrom}'], 'length': length, 'alphabet': 'ACGTN'}


def vrs_id(data_proxy: FastaDataProxy, chromosome: str, position: int, reference: str, alternate: str) -> str:
    """Return the VRS Allele ID (ga4gh:VA...) of a VCF allele; chromosome must be normalized (e.g. 19, MT)."""
    if chromosome not in data_proxy.names:
        raise ValueError(f"Chromosome {chromosome} is not a GRCh38 chromosome in the FASTA")
    location = models.SequenceLocation(
        sequenceReference=models.SequenceReference(refgetAccession=GRCH38[chromosome][0]),
        start=position - 1,
        end=position - 1 + len(reference),
    )
    allele = models.Allele(location=location, state=models.LiteralSequenceExpression(sequence=alternate))
    return ga4gh_identify(normalize(allele, data_proxy))
