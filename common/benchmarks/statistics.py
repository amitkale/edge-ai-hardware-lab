"""Standard-library reductions shared by platform runners."""
import math
import statistics


def summarize(samples):
    if not samples or any(not math.isfinite(x) or x <= 0 for x in samples):
        raise ValueError('Expected finite positive timing-derived throughput samples')
    return dict(count=len(samples), mean=statistics.mean(samples), median=statistics.median(samples),
                sample_stdev=statistics.stdev(samples) if len(samples)>1 else None,
                minimum=min(samples), maximum=max(samples))


def decode_samples(row, tokens, repetitions):
    if row.get('n_prompt') != 0 or row.get('n_gen') != tokens:
        raise ValueError('Workload is not the requested decode-only test')
    ns=row.get('samples_ns', [])
    if len(ns) != repetitions or any(x <= 0 for x in ns):
        raise ValueError('Missing or invalid measured timing samples')
    return [tokens*1e9/x for x in ns]
