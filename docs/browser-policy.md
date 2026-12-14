# Browser policy

## Search window

Every variant search requires a chromosome and an inclusive start/end interval of at most 5,000 bases (`end - start + 1`). Gene symbols and CSV rsIDs only narrow that interval. CSV rows must all fit within one 5 kb window on the same chromosome; unbounded gene searches and searches spanning multiple windows are rejected.

A single variant can also be looked up by its GA4GH VRS Allele ID (`ga4gh:VA...`), without a window.

## Frequency threshold and bins

Only variants with a minor allele frequency of at least `min_maf` (5%) are shown. Their alternate allele frequency is shown as a bin (for example `20% to <30%`), never as an exact value, and the *Alt Frequency* filter selects whole bins. The bins mirror around 50%, so `90% to 95%` for the alternate allele corresponds to a minor allele frequency of 5% to 10%.

## Configuration

These settings are in `config/browser_policy.yml`:

```yaml
query:
  max_interval_bases: 5000
  min_maf: 0.05
  frequency_bins: [0.05, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 0.95]
```

`frequency_bins` lists the bin edges; the first must equal `min_maf` and the last `1 - min_maf`.

The same file holds the [rate limits](search-log.md#rate-limits).

Restart Streamlit after changing it. For Docker, run `docker compose up -d --build`; the database volume is kept.
