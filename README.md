# NeonTide Axe experimental build

This repository builds the **NeonTide Axe v0.1 experimental firmware patch** using
the existing Bitaxe ESP-Miner source and its ESP-IDF build tools. GitHub does the
compilation, so the Mac used to download the result does not need ESP-IDF, Docker,
Node.js, or a compiler installed.

**Status:** focused host checks and the full ESP-IDF firmware build have passed.
[Build #2](https://github.com/neontide-miner/neontide-axe/actions/runs/48139575840)
completed successfully on December 8, 2026, using build-kit commit
`6db74ae180f9e6f328e7b4ef68071063c0556885`. It produced the ESP32-S3 application
`esp-miner.bin`, version `neontide-0.1.0-exp`, with its checksum and build receipt.
Hardware operation and performance improvement have not yet been demonstrated.
The first intended device trial is a **Bitaxe Gamma 602 / BM1370** currently
running AxeOS v2.15.4.

**Download the built candidate:** open
[the successful run's Artifacts section](https://github.com/neontide-miner/neontide-axe/actions/runs/48139575840#artifacts),
then select **NeonTide-Axe-0.1.0-exp-application**. GitHub may require sign-in.
You do not need to build again to try this candidate.

## Build it on GitHub

Repository: [neontide-miner/neontide-axe](https://github.com/neontide-miner/neontide-axe).
The workflow is stored in `.github/workflows/build-neontide-axe.yml` on the default
branch. The source patch, installer, manifest, and build scripts are readable at
the repository root.

To start a build:

1. Open the repository's **Actions** tab.
2. Select **Build NeonTide Axe experimental firmware**.
3. Click **Run workflow**, select the default branch, and confirm **Run workflow**.
4. Open that run. Wait for a green completion result. If it fails, use the failed
   step's log to identify the build error; there should be no candidate artifact.
5. Under **Artifacts**, download **NeonTide-Axe-0.1.0-exp-application** and unzip it.

The download contains exactly:

| File | Purpose |
| --- | --- |
| `esp-miner.bin` | Experimental application image, using the filename required by AxeOS |
| `SHA256SUMS.txt` | Checksum of that image |
| `neontide-build-receipt.json` | Source, patch, toolchain, CI run, and binary identity |

Artifacts are retained for 14 days by this workflow. Download the completed
candidate and its receipt together. A successful build establishes that the
firmware compiles; the single-device trial establishes whether it works properly
on the miner and whether useful mining work improves.

**This workflow only builds.** It does not connect to a miner, change pool or
payout settings, flash or erase hardware, merge a factory image, or publish a
GitHub Release. The `.bin` is an application image, not a full factory recovery
image. Keep the device's current settings and recovery firmware before its trial.

## Try the candidate on one Gamma

This is an experimental trial for the **Gamma 602 / BM1370**. Keep its current
settings and stock firmware available, with a USB data cable for recovery if
needed. Use the same frequency, voltage, cooling, and pool settings for the
comparison.

1. Download the artifact from a successful build and unzip it. Keep
   `esp-miner.bin`, `SHA256SUMS.txt`, and the receipt together. AxeOS requires the
   binary's filename to be exactly **`esp-miner.bin`**; the artifact ZIP and
   receipt identify the experimental version.
2. In Terminal, from the extracted artifact folder, verify the download with
   `shasum -a 256 -c SHA256SUMS.txt`. Continue when it reports `esp-miner.bin: OK`.
3. Open the selected Gamma's AxeOS page on your local network. Select **Update**
   in the menu.
4. Under **Update Firmware**, click **Browse** and choose `esp-miner.bin`.
   **Selecting the file starts the upload immediately.** This image includes the
   AxeOS interface, so a separate web-interface upload is unnecessary.
5. Keep power connected and wait for the success message and automatic page
   reload when the miner returns.
6. Confirm **Current Version** is `neontide-0.1.0-exp`, check the existing pool and
   operating settings, and confirm accepted shares resume. Record rejects,
   errors, temperatures, power, uptime, and the new TX counters during the trial.

The first short run checks operation. A sustained comparison of accepted work
at the same settings is needed before claiming an improvement. If the candidate
is unstable, restore the saved stock application through **Update Firmware**
when the web interface is reachable; USB recovery is the fallback if it is not.

## Source and changes

Upstream source: [bitaxeorg/ESP-Miner](https://github.com/bitaxeorg/ESP-Miner), pinned
to commit
[`d212a0f948cb3ffd90c7ca9572e9b2cf2d865d80`](https://github.com/bitaxeorg/ESP-Miner/tree/d212a0f948cb3ffd90c7ca9572e9b2cf2d865d80).

The patch installer, manifest, and patch are kept at the repository root. Its installer verifies the exact
upstream commit, patch checksum, and affected source files before and after
application. It preserves the upstream commit and applies our changes in the
temporary build checkout.

The first candidate:

- Moves ordinary Stratum V1 submissions to a bounded queue so network writes do
  not normally hold up ASIC-result processing.
- Tracks connection epochs and originating pools to prevent a queued result from
  being sent through a replacement session.
- Handles partial V1 writes with a total timeout.
- Checks potential block results against the exact target and bypasses ordinary
  queue-overflow drops for those candidates. Network, memory, and device failures
  can still lose work.
- Skips CPU midstate calculations that the BM1370 packet path does not use.

The asynchronous-submission approach builds on existing upstream discussion,
including [ESP-Miner PR #2087](https://github.com/bitaxeorg/ESP-Miner/pull/2087).
This is an experimental adaptation to the pinned source; it is not a claim of
upstream acceptance. Frequency, voltage, thermal controls, and payout behavior
are unchanged by this patch. There is no predictive-mining claim.

`VERIFICATION.json` records the host checks and successful firmware build. The workflow
does not repeat the entire host suite: it performs the needed full firmware build
and reuses upstream's certificate-bundle verification.

## What the build reuses

The workflow follows the upstream frontend/firmware split:

1. Node.js **24.14.0** installs the locked frontend dependencies and builds AxeOS.
2. [Espressif's existing GitHub Action](https://github.com/espressif/esp-idf-ci-action)
   supplies **ESP-IDF v6.0.2** for **ESP32-S3**.
3. An isolated `build/neontide-0.1.0-exp/sdkconfig` is generated from upstream
   `sdkconfig.defaults`; the project version is `neontide-0.1.0-exp`.
4. The application target/version, source patch, and upstream submodule pin are
   checked before artifact packaging. The receipt records their identities and
   the GitHub run URL.

There are no required repository secrets. The workflow uses read-only repository
permissions and GitHub-hosted Ubuntu. Repository Actions settings must allow the
referenced checkout, Node, Espressif, and artifact actions.

## Licensing and redistribution

The upstream firmware and this patch kit are provided under **GPL-3.0**; see
`LICENSE`. Preserve upstream notices. This repository contains the patch and exact
base source reference, rather than a second copy of the entire firmware tree.
If you distribute a firmware binary publicly, provide its complete corresponding
source and required build material in accordance with that license. The workflow
does not create a public release or assert that an artifact download alone is a
complete public-release package.

## References

- [Upstream build workflow](https://github.com/bitaxeorg/ESP-Miner/blob/d212a0f948cb3ffd90c7ca9572e9b2cf2d865d80/.github/workflows/build.yml)
- [GitHub: manually running a workflow](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)
- [ESP-IDF v6.0.2 build system](https://docs.espressif.com/projects/esp-idf/en/v6.0.2/esp32s3/api-guides/build-system.html)
