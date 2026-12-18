#!/bin/bash
set -euo pipefail
umask 077
base=$(cd "$(dirname "$0")" && pwd)
[[ $# == 1 ]] || { echo "Usage: bash build-keep-five.sh ORIGINAL_PORT_ZIP_OR_DIRECT_HTTPS_URL" >&2; exit 2; }
source_ref=$1
if [[ "$source_ref" != https://* ]]; then source_ref=$(realpath -- "$source_ref"); fi
work=$(mktemp -d "$PWD/hos4-keep-five.XXXXXX")
printf 'Build directory: %s\n' "$work"
cd "$work"
cp "$base"/{prepare_source.py,inspect_super.py,make_super.py,verify_source_partitions.py,verify_retained.py,image_tar.py,verify_fs.sh,record_meta.c,layout-metadata-only.sparse.gz.b64,trusted-partitions.sha256} .
cp -r "$base/no-app-cuts" .
base64 -d layout-metadata-only.sparse.gz.b64 | gzip -dc > layout-metadata-only.sparse
printf '%s  %s\n' '5bfa3a5740f3826fee99a6f85f5a1d94d5aa4dbb876c24e408ce1252efda1d45' layout-metadata-only.sparse | sha256sum -c -
mkdir -p tools/usr/bin verified-parts lite
if [[ -n "${EROFS_TOOLS_DIR:-}" ]]; then
  for t in fsck.erofs dump.erofs mkfs.erofs; do ln -s "$EROFS_TOOLS_DIR/$t" "tools/usr/bin/$t"; done
else
  curl -fsSL --retry 2 https://deb.debian.org/debian/pool/main/e/erofs-utils/erofs-utils_1.9.4-1_amd64.deb -o tools/erofs.deb
  curl -fsSL --retry 2 'https://deb.debian.org/debian/pool/main/libx/libxml2/libxml2-16_2.15.4+dfsg-1~bpo13+1_amd64.deb' -o tools/libxml.deb
  dpkg-deb -x tools/erofs.deb tools
  dpkg-deb -x tools/libxml.deb tools
fi
export LD_LIBRARY_PATH="$PWD/tools/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
tools/usr/bin/mkfs.erofs -V
cc -O2 -fPIC -shared -o record_meta.so record_meta.c
python3 prepare_source.py "$source_ref" "$PWD"
python3 verify_source_partitions.py super.sparse.img verified-parts/original
rm -f -- super.sparse.img source-download
ln -s verified-parts/original parts
replace=()
while read -r p mode; do
  [[ "$p" =~ ^(product_a|mi_ext_a|system_ext_a|system_a|vendor_a)$ ]]
  bash no-app-cuts/repack.sh "$p" "$mode"
  rm -f "no-app-cuts/$p.tar"
  target="${p}_$mode"
  skip=()
  case "$p" in
    product_a) mapfile -t skip < no-app-cuts/lite-product.txt ;;
    mi_ext_a) mapfile -t skip < no-app-cuts/lite-mi_ext.txt ;;
  esac
  bash verify_fs.sh "$target" "$PWD/tree-$p" "$PWD/$p.attrs" "${skip[@]}"
  replace+=("$p=lite/$target.img")
  rm -rf "tree-$p" "no-app-cuts/$p.tar"
done < no-app-cuts/recipe.txt
python3 make_super.py plan "${replace[@]}" | tee lite/layout-plan.txt
python3 make_super.py build "${replace[@]}" | tee lite/verified-layout.txt
mv lite/HyperOS4-serenity-Lite-5120MiB.super.sparse.img lite/HyperOS4-serenity-Lite-KeepFive-5120MiB.super.sparse.img
(cd lite; sha256sum HyperOS4-serenity-Lite-KeepFive-5120MiB.super.sparse.img > SHA256SUMS.txt)
echo "Done. See $work/lite"
