#!/usr/bin/env python3
"""Package the verified serenity Keep Seven super as a ZIP_STORED DSU."""
import argparse
import hashlib
from pathlib import Path
import zipfile
from inspect_super import Sparse, metadata

M = 1024**2
EXPECTED = '53f9de78508bef1870c28fcc586697477ddc318abe4c72f80cebaae05e0158e3'
NAMES = ('system', 'system_ext', 'product', 'mi_ext', 'vendor',
         'odm', 'system_dlkm', 'vendor_dlkm', 'uni_custom')
TOTAL = None

def package(source, output, expected_sha256):
    tmp = output.with_name(output.name + '.partial')
    if output.exists() or tmp.exists():
        raise ValueError('Choose an unused output filename.')
    try:
        with source.open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != expected_sha256:
                raise ValueError('Input is not the verified Keep Seven sparse super.')
            f.seek(0)
            image = Sparse(f)
            slots = metadata(image)
            layout = slots[0]
            if image.n * image.b != 5120*M or any(x != layout for x in slots):
                raise ValueError('Unexpected Keep Seven layout or metadata.')
            expected = {name + '_a' for name in NAMES}
            if {name for name, ext in layout.items() if ext} != expected:
                raise ValueError('Unexpected populated partitions.')
            entries = {}
            ranges = []
            for name in NAMES:
                (sectors, typ, start, dev), = layout[name + '_a']
                lo, size = start * 512, sectors * 512
                hi = lo + size
                if typ != 0 or dev != 0 or not size or size % 4096 or lo < M or hi > 5120*M:
                    raise ValueError('Invalid extent for ' + name)
                if image.read(lo+1024, 4) != b'\xe2\xe1\xf5\xe0':
                    raise ValueError('Expected raw EROFS image for ' + name)
                ranges.append((lo, hi))
                entries[name + '.img'] = (lo, size)
                print(name, size, 'AVB footer:', image.read(hi-64, 4)==b'AVBf', flush=True)
            ranges.sort()
            if any(a[1] > b[0] for a, b in zip(ranges, ranges[1:])) or (TOTAL is not None and sum(n for _, n in entries.values()) != TOTAL):
                raise ValueError('Invalid partition ranges or total size.')
            digests = {}
            with zipfile.ZipFile(tmp, 'x', compression=zipfile.ZIP_STORED, allowZip64=True) as z:
                for name, (start, size) in entries.items():
                    digest = hashlib.sha256()
                    entry = zipfile.ZipInfo(name)
                    entry.file_size = size
                    with z.open(entry, 'w') as dst:
                        for off in range(0, size, 8*M):
                            data = image.read(start+off, min(8*M, size-off))
                            dst.write(data)
                            digest.update(data)
                    digests[name] = digest.hexdigest()
        with zipfile.ZipFile(tmp) as z:
            if z.namelist() != list(entries):
                raise ValueError('Unexpected ZIP entries.')
            for info in z.infolist():
                if info.compress_type != zipfile.ZIP_STORED or info.file_size != entries[info.filename][1]:
                    raise ValueError('Unexpected ZIP size or compression.')
                with z.open(info) as src:
                    if hashlib.file_digest(src, 'sha256').hexdigest() != digests[info.filename]:
                        raise ValueError('ZIP readback mismatch for ' + info.filename)
                print(digests[info.filename], info.filename, flush=True)
        tmp.rename(output)
        with output.open('rb') as f:
            print(hashlib.file_digest(f, 'sha256').hexdigest(), output.name, flush=True)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise

if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without Python optimization.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Keep Seven sparse super image')
    parser.add_argument('output', type=Path, help='output ZIP, new path')
    parser.add_argument('--expected-sha256', required=True, help='SHA-256 from a trusted input manifest')
    args = parser.parse_args()
    if len(args.expected_sha256) != 64 or set(args.expected_sha256) - set('0123456789abcdef'):
        parser.error('Expected lowercase SHA-256 hex')
    package(args.source, args.output, args.expected_sha256)
