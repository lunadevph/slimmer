#!/usr/bin/env bash
set -euo pipefail
umask 077
usage() { echo "Usage: bash rebuild-hyperos4-lite.sh [--source-only] <local path or HTTPS source URL>" >&2; }
source_only=0
if [[ ${1:-} == --source-only ]]; then source_only=1; shift; fi
[[ $# == 1 ]] || { usage; exit 2; }
script=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d "$PWD/hyperos4-lite-build.XXXXXX")
echo "Working folder: $work"
python3 "$script/prepare_source.py" "$1" "$work"
if [[ "$source_only" == 1 ]]; then exit 0; fi
cd "$work"
cp "$script"/*.py "$script"/*.c "$script"/*.txt "$script"/pack_fs.sh "$script"/verify_fs.sh .
mkdir -p tools
if [[ -n "${EROFS_TOOLS_DIR:-}" ]]; then
 mkdir -p tools/usr/bin
 for x in fsck.erofs mkfs.erofs dump.erofs; do ln -s "$EROFS_TOOLS_DIR/$x" "tools/usr/bin/$x"; done
else
 curl -fLsS --retry 2 https://deb.debian.org/debian/pool/main/e/erofs-utils/erofs-utils_1.9.4-1_amd64.deb -o tools/erofs.deb
 curl -fLsS --retry 2 'https://deb.debian.org/debian/pool/main/libx/libxml2/libxml2-16_2.15.4+dfsg-1~bpo13+1_amd64.deb' -o tools/libxml.deb
 dpkg-deb -x tools/erofs.deb tools
 dpkg-deb -x tools/libxml.deb tools
fi
export LD_LIBRARY_PATH="$PWD/tools/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
python3 inspect_super.py super.sparse.img --extract vendor_dlkm_a system_dlkm_a uni_custom_a odm_a mi_ext_a system_ext_a system_a vendor_a product_a > source-layout.txt
cc -O2 -fPIC -shared -Wall -Wextra -Wno-unused-parameter -o record_meta.so record_meta.c
for p in product_a mi_ext_a system_ext_a; do
 echo "Rebuilding $p"
 tree="$PWD/tree-$p"
 attrs="$PWD/$p.attrs"
 mkdir -p "$tree"
 EROFS_META_LOG="$attrs" LD_PRELOAD="$PWD/record_meta.so" tools/usr/bin/fsck.erofs --preserve --xattrs --extract="$tree" "parts/$p.img"
 skip=()
 case "$p" in
  product_a) mapfile -t skip < lite-product.txt ;;
  mi_ext_a) mapfile -t skip < lite-mi_ext.txt ;;
 esac
 bash pack_fs.sh "$p" "$p" "$tree" "$attrs" "${skip[@]}"
 bash verify_fs.sh "$p" "$tree" "$attrs" "${skip[@]}"
 rm -rf -- "$tree"
done
python3 make_super.py build product_a=lite/product_a.img mi_ext_a=lite/mi_ext_a.img system_ext_a=lite/system_ext_a.img | tee lite/rebuilt-layout.txt
(cd lite; sha256sum HyperOS4-serenity-Lite-5120MiB.super.sparse.img > image-sha256.txt)
cp lite-product.txt lite-mi_ext.txt lite/
echo "Verified, size-checked super image and SHA-256 in $work/lite"
