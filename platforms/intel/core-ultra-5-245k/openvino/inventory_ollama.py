"""Read local manifests and GGUF headers without loading or copying model weights."""
import argparse
import json
from pathlib import Path
import struct


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, default=Path('/usr/share/ollama/.ollama/models'))
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    rows = []
    for path in sorted((args.root/'manifests').rglob('*')):
        if not path.is_file():
            continue
        manifest = json.loads(path.read_text())
        for layer in manifest.get('layers', []):
            if layer.get('mediaType') != 'application/vnd.ollama.image.model':
                continue
            blob = args.root/'blobs'/layer['digest'].replace(':', '-')
            row = dict(model=str(path.relative_to(args.root/'manifests')), blob=str(blob), digest=layer['digest'])
            try:
                with blob.open('rb') as f:
                    header = f.read(24)
                row.update(size_bytes=blob.stat().st_size, magic=header[:4].decode('ascii', errors='replace'))
                if header[:4] == b'GGUF' and len(header) == 24:
                    version, tensors, metadata = struct.unpack('<IQQ', header[4:])
                    row.update(gguf_version=version, tensor_count=tensors, metadata_count=metadata)
                row['compatibility'] = 'Header only; tensor quantization and backend compatibility not yet verified.'
            except OSError as exc:
                row['error'] = str(exc)
            rows.append(row)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rows, indent=2)+'\n')
    print(f'Inventoried {len(rows)} model blobs; no model weights loaded.')


if __name__ == '__main__':
    main()
