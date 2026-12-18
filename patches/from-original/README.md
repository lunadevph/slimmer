# HyperOS 4 Lite: original port to Keep Seven DSU

This is a reconstructed, cumulative **build-recipe** patch series. It begins with no recipe and uses the original, unmodified HyperOS 4 port as the firmware input. It does not contain or directly patch any firmware image. It preserves the verified source and partition checks.

| Order | Change |
| --- | --- |
| 00 | Original Lite recipe: the original 30 app/component cuts, EROFS rebuild and stock 5,120 MiB super layout. All source images were already EROFS; there is no ext4 conversion. |
| 01 | Recompress system and vendor with LZ4HC level 12 and 64 KiB clusters, without deleting their contents. |
| 02 | Restore Xiaomi Notes, Taiyi AI assets, Xiaomi Media Editor, Mi Bug Report, and Digital Wellbeing. |
| 03 | Restore Lock Screen Gallery and Xiaomi Calendar; keep Clock and Sound Recorder. |
| 04 | Remove the standalone Google Personal Safety app. |
| 05 | Remove the two UniView init service definitions; retain diagnostics binaries. |
| 06 | Package the verified super's nine populated partitions as raw, unsuffixed images in a stored DSU ZIP. |

Save the seven patch files externally, then apply in a new empty recipe directory (not over an existing Slimmer recipe):

```sh
git init
for p in /absolute/path/to/from-original/[0-9][0-9]-*.patch; do
  git apply --check "$p" && git apply "$p" || exit 1
done
mkdir work
cd work
bash ../tools/hyperos4-keep-five/build-keep-five.sh /absolute/path/to/original-port.zip
```

The retained builder's historical filenames say KeepFive even after all patches are applied. In the generated build's `lite/` folder, use the generated SHA-256 from `SHA256SUMS.txt`:

```sh
sha=$(cut -d ' ' -f 1 SHA256SUMS.txt)
python3 /absolute/path/to/recipe/tools/hyperos4-keep-five/package-dsu.py \
  HyperOS4-serenity-Lite-KeepFive-5120MiB.super.sparse.img \
  HyperOS4-serenity-Lite-KeepSeven-DSU-Experimental.zip \
  --expected-sha256 "$sha"
```

Requires Linux, Python 3.11+, Bash, curl, dpkg-deb, a C compiler, and adequate disk space. The original port is [FarrizDesignPro's HyperOS 4 hotfix](https://pixeldrain.com/u/XDBsk2f3). Patch replay and recipe syntax were verified. Historical steps were reconstructed from the original manifests and verified firmware paths, not from archived Git commits. No phone boot test or locked-device signature. The running Slimmer workflow is unchanged.
