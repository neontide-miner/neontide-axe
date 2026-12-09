#!/usr/bin/env bash
# Invoked inside espressif/esp-idf-ci-action, with firmware/ as the working directory.
# Builds an application only. There are no device or publication operations here.
set -euo pipefail

neontide_root="$(pwd -P)"
interval="${1:-500}"
case "$interval" in 500|750|1000) ;; *) echo 'Invalid interval' >&2; exit 1;; esac
version="neontide-0.2.0-j${interval}"
neontide_build="$neontide_root/build/$version"
neontide_idf_version="$(idf.py --version)"
if [ "$neontide_idf_version" != 'ESP-IDF v6.0.2' ]; then
    printf 'BUILD STOPPED: Expected ESP-IDF v6.0.2; found %s\n' "$neontide_idf_version" >&2
    exit 1
fi

mkdir -p "$neontide_build"
printf '%s\n' "$neontide_idf_version" > "$neontide_build/neontide-idf-version.txt"
export GITHUB_ACTIONS=true
idf.py -B "$neontide_build" \
    -D "SDKCONFIG=$neontide_build/sdkconfig" \
    -D "SDKCONFIG_DEFAULTS=$neontide_root/sdkconfig.defaults" \
    -D IDF_TARGET=esp32s3 \
    -D "PROJECT_VER=$version" -D "NEONTIDE_JOB_INTERVAL_MS=$interval" build

# Reuse the upstream build's check of the certificate bundle embedded in the binary.
python3 tools/test_ca_bundle.py --build-dir "$neontide_build"
