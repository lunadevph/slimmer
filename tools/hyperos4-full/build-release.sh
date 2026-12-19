#!/usr/bin/env bash
set -euo pipefail
umask 077
base=$(realpath tools/hyperos4-keep-five)
full=$(realpath tools/hyperos4-full)
work=$(mktemp -d "${GITHUB_WORKSPACE:-$PWD}/full-rom.XXXXXX")
dist="${GITHUB_WORKSPACE:-$PWD}/dist"
mkdir -p "$dist" "$work"/{tools,verified-parts,lite}
cd "$work"
cp "$base"/{prepare_source.py,inspect_super.py,make_super.py,verify_source_partitions.py,image_tar.py,record_meta.c,layout-metadata-only.sparse.gz.b64,trusted-partitions.sha256} .
base64 -d layout-metadata-only.sparse.gz.b64 | gzip -dc > layout-metadata-only.sparse
echo '5bfa3a5740f3826fee99a6f85f5a1d94d5aa4dbb876c24e408ce1252efda1d45  layout-metadata-only.sparse' | sha256sum -c -
curl -fsSL --retry 2 https://deb.debian.org/debian/pool/main/e/erofs-utils/erofs-utils_1.9.4-1_amd64.deb -o tools/erofs.deb
curl -fsSL --retry 2 'https://deb.debian.org/debian/pool/main/libx/libxml2/libxml2-16_2.15.4+dfsg-1~bpo13+1_amd64.deb' -o tools/libxml.deb
dpkg-deb -x tools/erofs.deb tools
dpkg-deb -x tools/libxml.deb tools
export LD_LIBRARY_PATH="$PWD/tools/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
cc -O2 -fPIC -shared -o record_meta.so record_meta.c
python3 prepare_source.py "$HYPEROS_SOURCE" "$PWD"
python3 verify_source_partitions.py super.sparse.img verified-parts/original
rm -f -- super.sparse.img source-download
ln -s verified-parts/original parts
opts=()
while read -r p ts id; do
 tree="$work/tree-$p"
 attrs="$work/$p.attrs"
 mkdir "$tree"
 EROFS_META_LOG="$attrs" LD_PRELOAD="$work/record_meta.so" tools/usr/bin/fsck.erofs --preserve --xattrs --extract="$tree" "parts/$p.img"
 LC_ALL=C python3 "$full/manifest.py" "$tree" "$attrs" | LC_ALL=C sort > "$p.before"
 python3 image_tar.py "$tree" "$attrs" > "$p.tar"
 rm -rf -- "$tree"
 tools/usr/bin/mkfs.erofs --quiet --workers=6 --tar=f --preserve-mtime --mkfs-time -T "$ts" -U "$id" -zzstd,level=9 -C262144 -Eztailpacking "lite/$p.img" "$p.tar"
 rm -- "$p.tar"
 mkdir "$tree"
 EROFS_META_LOG="$attrs" LD_PRELOAD="$work/record_meta.so" tools/usr/bin/fsck.erofs --preserve --xattrs --extract="$tree" "lite/$p.img"
 LC_ALL=C python3 "$full/manifest.py" "$tree" "$attrs" | LC_ALL=C sort > "$p.after"
 cmp "$p.before" "$p.after"
 printf 'Verified all files and metadata in %s\n' "$p"
 rm -rf -- "$tree"
 opts+=("$p=lite/$p.img")
done <<'PARTITIONS'
product_a 1797655318 8e7a6f44-1650-4ea5-a386-ca496f26f3d3
vendor_a 1797655499 6968e62c-f265-4c1a-854f-af59be2a4814
system_a 1797655583 5b7c500c-795e-4822-bb81-a5d4997cf3aa
system_ext_a 1797655665 d655e38f-2c10-4c0d-9e91-ef769ae2576f
PARTITIONS
python3 make_super.py build "${opts[@]}" | tee fit-plan.txt
img=HyperOS4-serenity-Full-5120MiB.experimental.super.sparse.img
mv lite/HyperOS4-serenity-Lite-5120MiB.super.sparse.img "$img"
sha256sum "$img" > "$dist/SUPER-SHA256.txt"
zip -q -1 - "$img" | split -b 1900M -d -a 3 --numeric-suffixes=1 - "$dist/HyperOS4-serenity-Full-5120MiB.experimental.zip."
slack=$(awk '/bytes_remaining/{print $4}' fit-plan.txt)
test "$slack" -gt 0
printf 'Verified fit: %s bytes free of 5120 MiB. Sparse size: %s bytes.\n' "$slack" "$(stat -c %s "$img")" > "$dist/FIT.txt"
(cd "$dist"; test "$(find . -maxdepth 1 -name '*.zip.*' | wc -l)" -eq 3; sha256sum *.zip.* > SHA256SUMS.txt)
cat "$dist/FIT.txt" "$dist/SUPER-SHA256.txt"
chmod -R a+rX "$dist"
