#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
key="$1"; target="$2"; tree="$3"; attrs="$4"; shift 4
export LD_LIBRARY_PATH="$PWD/tools/usr/lib/x86_64-linux-gnu"
mkdir -p lite
python3 image_tar.py "$tree" "$attrs" "$@" > "lite/$target.tar"
tools/usr/bin/mkfs.erofs --quiet --workers=4 -b4096 -C65536 -zlz4hc,level=6 --tar=f "lite/$target.part.img" "lite/$target.tar"
tools/usr/bin/fsck.erofs --extract "lite/$target.part.img"
mv "lite/$target.part.img" "lite/$target.img"
stat -c '%s %n' "lite/$target.img"
rm "lite/$target.tar"
