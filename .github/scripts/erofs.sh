#!/usr/bin/env bash
set -euo pipefail

# Build against the runner's libc and compression libraries.
sudo apt-get update -qq
sudo apt-get install -y --no-install-recommends \
  autoconf automake build-essential libtool pkg-config uuid-dev \
  liblz4-dev liblzma-dev libzstd-dev libxxhash-dev zlib1g-dev

cd "${RUNNER_TEMP:?}"
curl -fsSL --retry 3 https://deb.debian.org/debian/pool/main/e/erofs-utils/erofs-utils_1.9.4.orig.tar.gz -o erofs.tar.gz
echo '7d135aa2550326a5acf20f53c518aea5a8900015ce50700044e40f818c31dd80  erofs.tar.gz' | sha256sum -c -
tar -xzf erofs.tar.gz
cd erofs-utils-1.9.4
sh autogen.sh
./configure --prefix="$RUNNER_TEMP/erofs" --enable-lz4 --disable-fuse --disable-oci --disable-s3
make -j"$(nproc)"
make install
for tool in fsck.erofs mkfs.erofs dump.erofs; do
  test -x "$RUNNER_TEMP/erofs/bin/$tool"
done
