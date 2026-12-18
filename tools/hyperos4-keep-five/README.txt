HyperOS 4 Lite Keep Five for Redmi A5 / POCO C71 (serenity)
The existing 5120 MiB Lite content is kept and five original components
are restored: Xiaomi Notes, Taiyi AI assets, Xiaomi Media Editor,
Mi Bug Report, and Digital Wellbeing. No new removals. The split comes
from EROFS LZ4HC filesystem recompression, not ZIP compression and not
from changes to the phone's physical partition table.

Offline measured: 5056.0586 MiB occupied including alignment, leaving
63.9414 MiB in stock 5120 MiB super. Device boot was not tested.
This is a modified port image, not a stock OTA or a locked-bootloader image.
No boot or vbmeta images are supplied, changed, or flashed.

Requires an x86-64 Linux environment (Debian 13 tested), Bash, Python 3,
curl, dpkg-deb, a C compiler, internet for EROFS tools, and 32 GiB free.
Alternatively export EROFS_TOOLS_DIR to an absolute directory containing
EROFS 1.9.4 mkfs.erofs, fsck.erofs, and dump.erofs.

Unzip this kit and run:
  bash build-keep-five.sh /absolute/path/to/original-port.zip

Use the ORIGINAL FarrizDesignPro HOTFIX UPDATE ZIP for this exact port,
not the already debloated Lite ZIP. The script also accepts a direct HTTPS
source URL or the original Android sparse super.img. Source:
  https://pixeldrain.net/api/file/XDBsk2f3

The kit verifies all original partition SHA-256 hashes, checks retained
files/permissions/owners/xattrs after repacking, enforces the size limit,
and places the completed sparse image and checksum under the build's lite
directory. The kit contains no ROM payload.
