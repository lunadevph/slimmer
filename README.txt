HyperOS 4 Lite rebuild kit (not a ROM image)
-------------------------------------------
Input: exactly the compressed-super-5.zip used in chat, or its super.sparse.img
with SHA-256 97bc5cb66dda0f9eb05c89a408bfbe9b05d9eb43ddb0c37fdfb8578b8570dba4.
This kit rejects other releases, even if their filenames are the same.

Use Linux x86-64 or Debian 13 under WSL. Have gcc, Python 3, curl, unzip, dpkg-deb
and at least 35 GiB available in a Linux filesystem (e.g. your WSL home, not the
Windows mount). No sudo, mounted filesystem or phone connection is needed.
The script uses erofs-utils 1.9.4. If using another compatible Linux
distribution, set EROFS_TOOLS_DIR to the directory with those three binaries.

Choose one input:
  bash rebuild-hyperos4-lite.sh 'https://DIRECT-DOWNLOAD-URL'
  bash rebuild-hyperos4-lite.sh 'https://github.com/OWNER/REPO/actions/runs/RUN_ID'
  bash rebuild-hyperos4-lite.sh /path/to/compressed-super-5.zip

Keep URLs in quotes so their query parameters are not interpreted by the shell.
The direct URL must return the ZIP (or exact sparse image), not a preview page.
GitHub's copied download URL can expire quickly. For a reusable command, use
the Actions run page URL instead. This calls an installed, already signed-in
GitHub CLI to fetch the artifact named compressed-super-5 from that run.
The artifact must still exist and your GitHub account must have access.
Use --source-only before the input to fetch and verify it without rebuilding.
No old signed link is embedded in this kit.

Output is a 5120 MiB expanded sparse super image in the fresh build folder's
lite directory. A smaller download is not the reason it fits. The rebuild script
stops if the source is wrong or the extents exceed the physical size or group
cap. The output checksum can differ from the original build because of UUIDs
and build timestamps. The source ZIP and connected devices are not modified.

Scope: Slot A images, as in the supplied port. No boot, vendor_boot, vbmeta or
physical repartition files. The original vendor and base system are reused
byte-for-byte. Product and mi_ext are trimmed; system_ext is only recompressed.
See the removal lists. Files and filesystem structure are checked offline only;
this is not boot-tested and modified partitions may not match existing AVB hashes.
