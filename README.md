# HyperOS 4 Lite

Rebuild the Serenity slot A super image to an expanded size of 5120 MiB. The
workflow runs manually on a GitHub-hosted Ubuntu runner. Only the kit is in Git.

## Run a build

1. Open [Rebuild HyperOS 4 Lite](https://github.com/lunadevph/slimmer/actions/workflows/rebuild.yml) and choose **Run workflow** on `main`.
2. Supply a source using one of the options below.
3. Leave **Only download and verify the input image** unchecked to build the image.
   Check it to test the input without producing an artifact.
4. On the completed run, download **HyperOS4-serenity-Lite-5120MiB** under
   **Artifacts**. The download is available for seven days.

| Source | Setup |
| --- | --- |
| Public direct HTTPS link to the ZIP or sparse image | Paste the link in `source_url`. |
| Signed or confidential download link | Save the complete URL as an [Actions repository secret](https://github.com/lunadevph/slimmer/settings/secrets/actions) named `SOURCE_URL`. Leave `source_url` blank. Refresh the secret when the link expires. |
| GitHub Actions artifact | Paste the run URL (`https://github.com/OWNER/REPO/actions/runs/RUN_ID`) in `source_url`. The run must contain an unexpired artifact named `compressed-super-5`. For another private repository, set `SOURCE_TOKEN` to a fine-grained token with **Actions read** access to that source repository. |

Workflow inputs are visible in run metadata. Keep credentials and signed URLs
in secrets. An explicit `source_url` takes precedence over `SOURCE_URL`.

## Verify the result

The kit accepts only the original `super.sparse.img` (6,897,232,360 bytes) with
SHA-256 `97bc5cb66dda0f9eb05c89a408bfbe9b05d9eb43ddb0c37fdfb8578b8570dba4`.
If supplied as a ZIP, the image must be at the archive root.

The workflow checks retained files, metadata, partition sizes and the final
image checksum. The artifact contains the sparse image, `image-sha256.txt`,
`rebuilt-layout.txt` and both removal lists. After unzipping, run
`sha256sum -c image-sha256.txt` in the extracted directory.

These are offline checks. Boot compatibility and AVB verification on a device
remain untested. See the [original kit notes](README.txt) for the partition
changes and local Linux instructions.
