#!/usr/bin/env bash
set -euo pipefail
p="$1"; oldtree="$2"; oldattrs="$3"; shift 3
new="$PWD/trials/verified-$p"; newattrs="$PWD/trials/$p.verified.attrs"
mkdir -p "$new"
EROFS_META_LOG="$newattrs" LD_PRELOAD="$PWD/record_meta.so" tools/usr/bin/fsck.erofs --preserve --xattrs --extract="$new" "lite/$p.img"
python3 verify_retained.py "$oldtree" "$new" "$oldattrs" "$newattrs" "$@"
rm -rf -- "$new"
