"""Inspect four existing Ollama GGUF files without loading tensor payloads."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct

TYPES = {0: 'F32', 1: 'F16', 2: 'Q4_0', 3: 'Q4_1', 6: 'Q5_0', 7: 'Q5_1',
         8: 'Q8_0', 9: 'Q8_1', 10: 'Q2_K', 11: 'Q3_K', 12: 'Q4_K',
         13: 'Q5_K', 14: 'Q6_K', 15: 'Q8_K', 30: 'BF16'}
SCALARS = {0: 'B', 1: 'b', 2: 'H', 3: 'h', 4: 'I', 5: 'i', 6: 'f', 7: '?',
           10: 'Q', 11: 'q', 12: 'd'}


def read(f, fmt):
    size = struct.calcsize('<'+fmt)
    data = f.read(size)
    if len(data) != size:
        raise ValueError('Truncated GGUF')
    return struct.unpack('<'+fmt, data)[0]


def string(f, retain=True):
    n = read(f, 'Q')
    if n > 128*1024*1024:
        raise ValueError('Unreasonable GGUF string length')
    if retain:
        data = f.read(n)
        if len(data) != n:
            raise ValueError('Truncated GGUF string')
        return data.decode('utf-8')
    f.seek(n, 1)


def value(f, typ, retain=False):
    if typ in SCALARS:
        result = read(f, SCALARS[typ])
        return result if retain else None
    if typ == 8:
        return string(f, retain)
    if typ == 9:
        element_type, count = read(f, 'I'), read(f, 'Q')
        if count > 10_000_000:
            raise ValueError('Unreasonable GGUF array length')
        if element_type in SCALARS:
            f.seek(count*struct.calcsize('<'+SCALARS[element_type]), 1)
        else:
            for _ in range(count):
                value(f, element_type)
        return {'element_type': element_type, 'count': count} if retain else None
    raise ValueError(f'Unknown metadata type {typ}')


def inspect(path):
    with path.open('rb') as f:
        if f.read(4) != b'GGUF':
            raise ValueError('Not GGUF')
        version, tensors, fields = read(f, 'I'), read(f, 'Q'), read(f, 'Q')
        if version != 3:
            raise ValueError(f'Unsupported GGUF version {version}')
        metadata = {}
        for _ in range(fields):
            key, typ = string(f), read(f, 'I')
            keep = key.startswith('general.') or key.endswith('.context_length')
            result = value(f, typ, keep)
            if keep:
                metadata[key] = result
        counts, elements = Counter(), Counter()
        for _ in range(tensors):
            string(f, False)
            dimensions = [read(f, 'Q') for _ in range(read(f, 'I'))]
            typ, offset = read(f, 'I'), read(f, 'Q')
            name = TYPES.get(typ, f'UNKNOWN_TYPE_{typ}')
            counts[name] += 1
            n = 1
            for d in dimensions:
                n *= d
            elements[name] += n
        return dict(gguf_version=version, tensor_count=tensors, metadata=metadata,
                    tensor_types=dict(counts), elements_by_type=dict(elements),
                    header_end_offset=f.tell(), tensor_data_read=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('/usr/share/ollama/.ollama/models'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for tag in ['0.5b', '1.5b', '3b-instruct-q4_K_M', '7b']:
        manifest = args.root/'manifests/registry.ollama.ai/library/qwen2.5'/tag
        layers = json.loads(manifest.read_text())['layers']
        layer = next(x for x in layers if x['mediaType'] == 'application/vnd.ollama.image.model')
        blob = args.root/'blobs'/layer['digest'].replace(':', '-')
        row = dict(model=f'qwen2.5:{tag}', blob=str(blob), manifest=str(manifest),
                   manifest_digest=layer['digest'], size_bytes=blob.stat().st_size, **inspect(blob))
        # The manifest digest is the existing content identifier, not a new full-file hash check.
        row['blob_digest_recomputed'] = False
        rows.append(row)
        print(row['model'], row['tensor_types'], row['metadata'].get('general.architecture'))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rows, indent=2)+'\n')


if __name__ == '__main__':
    main()
