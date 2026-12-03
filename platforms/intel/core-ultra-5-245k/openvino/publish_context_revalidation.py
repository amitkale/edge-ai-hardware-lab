"""Validate a completed matched rerun and copy identity-redacted evidence for publication."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import socket
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CAPACITIES = [256, 512, 768, 1024]


def validate(data, device):
    assert data['arguments']['device'] == device
    assert data['arguments']['capacities'] == CAPACITIES
    assert data['arguments']['generate'] == 128
    assert data['arguments']['repetitions'] == 5
    assert data['model']['sha256'] == data['model']['manifest_digest'].removeprefix('sha256:')
    assert len(data['cases']) == 4
    for case, capacity in zip(data['cases'], CAPACITIES):
        assert case['status'] == 'ok' and case['returncode'] == 0 and not case['timed_out']
        assert case['requested_capacity'] == case['effective_capacity'] == capacity
        assert case['placement']['selected']
        assert set(case['placement']['partitions']) == {'1'}
        assert case['placement']['offloaded_layers'] == [['29', '29']]
        assert any('0 rejected' in line for line in case['placement']['support'])
        bench, = case['benchmarks']
        for key, expected in dict(n_gen=128, n_prompt=0, n_batch=256, n_ubatch=256,
                                  n_threads=14, type_k='f16', type_v='f16', flash_attn=1,
                                  backends='OPENVINO').items():
            assert bench[key] == expected, (device, capacity, key, bench[key])
        assert len(bench['samples_ns']) == 5 and min(bench['samples_ns']) > 0
        log = Path(case['stderr']).read_text()
        assert not re.search(r'ov-supports-op:\s+REJECT', log)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    raw = args.input.resolve()
    out = args.output.resolve()
    if out.exists():
        parser.error('Output already exists; preserve prior published evidence')
    datasets = {d: json.loads((raw/d/'results.json').read_text()) for d in ['CPU', 'GPU', 'NPU']}
    for device, data in datasets.items():
        validate(data, device)
    for key in ['source_commit', 'binary_sha256', 'implementation_sha256', 'runner_sha256']:
        assert len({d[key] for d in datasets.values()}) == 1, key
    assert len({d['model']['sha256'] for d in datasets.values()}) == 1
    assert len({d['host_environment']['packages']['openvino'] for d in datasets.values()}) == 1
    repo = ROOT.parents[3]
    replacements = [(str(raw), '$RAW_RESULTS'), (str(repo), '$REPO'),
                    (str(Path.home()), '$HOME'), (socket.gethostname(), 'REDACTED-HOST')]
    manifest = []
    for path in sorted(raw.rglob('*')):
        if not path.is_file():
            continue
        text = path.read_text()
        original = text
        for old, new in replacements:
            text = text.replace(old, new)
        target = out/'raw'/path.relative_to(raw)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        manifest.append(dict(path=str(target.relative_to(out)),
                             original_sha256=hashlib.sha256(original.encode()).hexdigest(),
                             published_sha256=hashlib.sha256(text.encode()).hexdigest(),
                             identity_redacted=text != original))
    subprocess.run([sys.executable, str(ROOT/'compare_context_devices.py'),
                    '--cpu', str(out/'raw/CPU/results.json'), '--gpu', str(out/'raw/GPU/results.json'),
                    '--npu', str(out/'raw/NPU/results.json'), '--output', str(out), '--fresh-rerun'], check=True)
    # Aggregate source links must stay portable as well.
    aggregate = (out/'results.json').read_text().replace(str(out), '.')
    (out/'results.json').write_text(aggregate)
    old_rows = list(csv.DictReader((ROOT/'results/qwen-context-comparison/results.csv').open()))
    historical = {(r['device'], int(r['capacity'])): float(r['mean_tokens_s']) for r in old_rows}
    rows = list(csv.DictReader((out/'results.csv').open()))
    lines = ['# Revalidation against 25 November 2026', '',
             'All 12 cases passed: verified model payload, matched build/runtime/workload, five positive timing samples, effective capacity, explicit device selection, 29/29 layer offload, one scheduler partition and zero rejected operation kinds.', '',
             '|Device|Capacity|Historical tok/s|Rerun tok/s|Change|', '|---|---:|---:|---:|---:|']
    for row in rows:
        previous = historical[(row['device'], int(row['capacity']))]
        current = float(row['mean_tokens_s'])
        lines.append(f"|{row['device']}|{row['capacity']}|{previous:.3f}|{current:.3f}|{100*(current/previous-1):+.2f}%|")
    lines += ['', 'The comparison reproduces the original sequential device/capacity order. Five within-process repetitions do not establish between-process uncertainty. Numerical agreement is descriptive; no equivalence tolerance was specified in advance. Internal arithmetic may differ across devices; no energy or model-quality measurements were made.', '',
              'The executable and implementation-library hashes and runtime versions are retained in the raw metadata. Compare these with the historical metadata before claiming byte-identical binary reproduction. All three devices in this rerun used the same build.', '',
              'See [matched grid and capacity sensitivity](summary.md), [raw evidence](raw/), and [redaction manifest](redaction-manifest.json). Identity/path substitutions preserve timings, versions, workload and placement evidence. Raw originals remain in ignored local artifacts.']
    (out/'revalidation.md').write_text('\n'.join(lines)+'\n')
    (out/'redaction-manifest.json').write_text(json.dumps(dict(policy='Host identity and local path text only', files=manifest), indent=2)+'\n')
    print(out/'revalidation.md')


if __name__ == '__main__':
    main()
