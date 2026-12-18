"""Check and optionally extract only partitions from the intended port."""
import contextlib
import hashlib
import io
import os
from pathlib import Path
import re
import sys

from inspect_super import Sparse, metadata

class Raw:
    def __init__(self, f):
        self.f = f
        self.b = 4096
        self.size = os.fstat(f.fileno()).st_size
        if self.size % self.b:
            raise ValueError("Raw image size is not 4096-byte aligned.")
        self.n = self.size // self.b

    def read(self, offset, n):
        if offset < 0 or n < 0 or offset + n > self.size:
            raise ValueError("Read outside the raw image.")
        self.f.seek(offset)
        b = self.f.read(n)
        if len(b) != n:
            raise ValueError("Short read from the raw image.")
        return b

def open_image(fp):
    magic = fp.read(4)
    fp.seek(0)
    return Sparse(fp) if magic == b"\x3a\xff\x26\xed" else Raw(fp)

def layout(a, template=False):
    with contextlib.redirect_stdout(io.StringIO()):
        return metadata(a, first_only=not template)[0]

def verify(src, kit, extract=None):
    expected = {}
    for line in (kit / "trusted-partitions.sha256").read_text(encoding="ascii").splitlines():
        digest, name = line.split()
        if not re.fullmatch(r"[a-z0-9_]+", name) or not re.fullmatch(r"[a-f0-9]{64}", digest) or name in expected:
            raise ValueError("Invalid built-in partition manifest.")
        expected[name] = digest
    with (kit / "layout-metadata-only.sparse").open("rb") as f:
        reference = layout(open_image(f), template=True)
    if {n for n, extents in reference.items() if extents} != expected.keys():
        raise ValueError("Built-in manifest and layout disagree.")
    with src.open("rb") as f:
        image = open_image(f)
        candidate = layout(image)
        if set(candidate) != set(reference):
            raise ValueError("Partition list does not match the verified HyperOS port.")
        if extract is not None:
            extract.mkdir(exist_ok=False)
        physical = []
        span = image.n * image.b
        for name, extents in candidate.items():
            length = sum(e[0] for e in extents) * 512
            if length != sum(e[0] for e in reference[name]) * 512:
                raise ValueError(f"Partition {name} has a different size; this is not the verified source.")
            for sectors, typ, first, dev in extents:
                if sectors <= 0 or dev != 0 or typ not in (0, 1):
                    raise ValueError(f"Invalid extent for {name}.")
                if typ == 0:
                    start = first * 512
                    end = start + sectors * 512
                    if start < 1024**2 or end > span:
                        raise ValueError(f"Invalid physical range for {name}.")
                    physical.append((start, end))
        prev = 0
        for start, end in sorted(physical):
            if start < prev:
                raise ValueError("Source extents overlap.")
            prev = end
        for name, digest in expected.items():
            hashobj = hashlib.sha256()
            tmp = extract / (name + ".part") if extract else None
            try:
                with (tmp.open("xb") if tmp else contextlib.nullcontext(None)) as out:
                    for sectors, typ, first, dev in candidate[name]:
                        size = sectors * 512
                        for off in range(0, size, 8*1024**2):
                            n = min(8*1024**2, size-off)
                            b = image.read(first*512+off, n) if typ == 0 else bytes(n)
                            hashobj.update(b)
                            if out is not None:
                                if b.count(0)==len(b):out.seek(len(b),1)
                                else:out.write(b)
                    if out is not None:out.truncate()
                if hashobj.hexdigest() != digest:
                    raise ValueError(f"SHA-256 mismatch for {name}. The input is not byte-identical to the verified port.")
                if tmp:
                    tmp.rename(extract / (name + ".img"))
            finally:
                if tmp:
                    tmp.unlink(missing_ok=True)
            print(f"Verified partition {name}",flush=True)
    print("All nine source partitions match the verified HyperOS 4 port.",flush=True)

if __name__ == "__main__":
    try:
        if sys.flags.optimize:
            raise ValueError("Do not run with python -O; safety assertions must stay enabled.")
        verify(Path(sys.argv[1]), Path(__file__).resolve().parent,
               Path(sys.argv[2]) if len(sys.argv)>2 else None)
    except (AssertionError, IndexError, OSError, KeyError, ValueError) as error:
        sys.exit(f"Partition verification failed: {error or 'invalid sparse image or metadata'}")
