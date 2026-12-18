#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
p=$1; mode=$2
export LD_LIBRARY_PATH="$PWD/tools/usr/lib/x86_64-linux-gnu"
target="${p}_$mode"
skip=()
case "$p" in
product_a) mapfile -t skip < no-app-cuts/lite-product.txt ;;
mi_ext_a) mapfile -t skip < no-app-cuts/lite-mi_ext.txt ;;
esac
if [ ! -d "tree-$p" ]; then
 mkdir -p "tree-$p"
 EROFS_META_LOG="$PWD/$p.attrs" LD_PRELOAD="$PWD/record_meta.so" tools/usr/bin/fsck.erofs --preserve --xattrs --extract="$PWD/tree-$p" "verified-parts/original/$p.img"
fi
if [ ! -e "no-app-cuts/$p.tar" ]; then
 python3 image_tar.py "$PWD/tree-$p" "$PWD/$p.attrs" "${skip[@]}" > "no-app-cuts/$p.tar.tmp"
 mv "no-app-cuts/$p.tar.tmp" "no-app-cuts/$p.tar"
fi
case $mode in
lz4tight) flags=(-zlz4hc,level=12 -Ededupe,fragments,ztailpacking) ;;
lz4basic) flags=(-zlz4hc,level=12) ;;
lz4default) flags=(-zlz4hc,level=6) ;;
zstd) flags=(-zzstd,level=12) ;;
*) exit 2 ;;
esac
tools/usr/bin/mkfs.erofs --quiet --workers=4 -b4096 -C65536 "${flags[@]}" --tar=f "lite/$target.part.img" "no-app-cuts/$p.tar"
tools/usr/bin/fsck.erofs --extract "lite/$target.part.img"
mv "lite/$target.part.img" "lite/$target.img"
stat -c '%s %n' "lite/$target.img"
