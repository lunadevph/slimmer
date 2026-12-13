#!/usr/bin/env python3
"""Fetch and validate the exact ROM input before any rebuild."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import urlsplit
from zipfile import ZipFile

EXPECTED_SHA = "97bc5cb66dda0f9eb05c89a408bfbe9b05d9eb43ddb0c37fdfb8578b8570dba4"
IMAGE_SIZE = 6_897_232_360
DOWNLOAD_CAP = 8 * 1024**3
IMAGE = "super.sparse.img"
RUN = re.compile(r"^/([A-Za-z0-9][A-Za-z0-9-]*)/([A-Za-z0-9_.-]+)/actions/runs/([0-9]+)(?:/artifacts/[0-9]+)?/?$")

def source_ref(spec, work):
    if "://" not in spec:
        local = Path(spec).resolve(strict=True)
        if not local.is_file():
            raise ValueError("Use a local ZIP or Android sparse image.")
        return local
    if any(ord(c) < 32 or ord(c) == 127 for c in spec):
        raise ValueError("Invalid characters in source URL.")
    u = urlsplit(spec)
    if u.scheme != "https" or not u.hostname or u.username is not None or u.password is not None:
        raise ValueError("Use an HTTPS download URL without a username or password.")
    m = RUN.fullmatch(u.path) if u.netloc.lower() == "github.com" else None
    if m:
        if shutil.which("gh") is None:
            raise ValueError("Install and sign in to GitHub CLI, or pass a fresh direct artifact URL.")
        directory = work / "github-source"
        directory.mkdir()
        owner, repo, run_id = m.groups()
        print("Downloading compressed-super-5 from the GitHub Actions run...", flush=True)
        r = subprocess.run(["gh", "run", "download", run_id, "--repo", f"{owner}/{repo}",
                           "--name", "compressed-super-5", "--dir", str(directory)])
        if r.returncode:
            raise ValueError("GitHub download failed. Check gh auth status and artifact availability.")
        return directory / IMAGE
    target = work / "source-download.part"
    print("Downloading the source from the supplied HTTPS URL...", flush=True)
    # Deliver the signed URL through stdin instead of embedding it in logs or curl arguments.
    escaped = spec.replace("\\", "\\\\").replace('"', '\\"')
    cfg = f'url = "{escaped}"\n'
    try:
        r = subprocess.run(["curl", "--disable", "--globoff", "--fail", "--show-error",
                            "--location", "--proto", "=https", "--proto-redir", "=https",
                            "--retry", "2", "--connect-timeout", "20", "--max-time", "3600",
                            "--max-filesize", str(DOWNLOAD_CAP), "--output", str(target),
                            "--config", "-"], input=cfg, text=True)
        if r.returncode:
            raise ValueError("Source download failed. If the signed link expired, copy a fresh link.")
        if target.stat().st_size > DOWNLOAD_CAP:
            raise ValueError("Downloaded file exceeded the 8 GiB safety limit.")
        completed = work / "source-download"
        target.rename(completed)
        return completed
    finally:
        target.unlink(missing_ok=True)

def prepare(src, out):
    partial = out.with_suffix(".part")
    h = hashlib.sha256()
    try:
        with src.open("rb") as fin:
            magic = fin.read(4)
        if magic == b"PK\x03\x04":
            with ZipFile(src) as z:
                matches = [i for i in z.infolist() if i.filename == IMAGE]
                if len(matches) != 1 or matches[0].file_size != IMAGE_SIZE:
                    raise ValueError(f"The source ZIP must contain the original {IMAGE} ({IMAGE_SIZE} bytes).")
                with z.open(matches[0]) as stream, partial.open("xb") as dst:
                    for block in iter(lambda: stream.read(8 * 1024**2), b""):
                        h.update(block)
                        dst.write(block)
        elif magic == b"\x3a\xff\x26\xed" and src.stat().st_size == IMAGE_SIZE:
            with src.open("rb") as fin:
                for block in iter(lambda: fin.read(8 * 1024**2), b""):
                    h.update(block)
        else:
            raise ValueError("The source is not the expected ZIP or sparse image. Use the direct file URL, not a preview page.")
        if h.hexdigest() != EXPECTED_SHA:
            raise ValueError("The source image SHA-256 does not match this build. Nothing was repacked.")
        if partial.exists():
            partial.rename(out)
        else:
            out.symlink_to(src.resolve())
    finally:
        partial.unlink(missing_ok=True)
    print(f"Verified source SHA-256: {EXPECTED_SHA}", flush=True)

if __name__ == "__main__":
    try:
        if len(sys.argv) != 3:
            raise ValueError("Usage: prepare_source.py <local path or HTTPS URL> <working directory>")
        wk = Path(sys.argv[2]).resolve(strict=True)
        prepare(source_ref(sys.argv[1], wk), wk / IMAGE)
    except (OSError, ValueError, RuntimeError) as error:
        sys.exit(f"Source check: {error}")
