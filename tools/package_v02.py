#!/usr/bin/env python3
"""Validate a completed CI build before creating the three downloadable artifacts."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


BASE_COMMIT = 'd212a0f948cb3ffd90c7ca9572e9b2cf2d865d80'
TARGET = 'esp32s3'
IDF_VERSION = 'ESP-IDF v6.0.2'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(source, *arguments):
    return subprocess.check_output(
        ['git', '-C', str(source), *arguments], text=True
    ).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--kit', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--interval', type=int, choices=[500, 750, 1000], required=True)
    args = parser.parse_args()
    VERSION = f'neontide-0.2.0-j{args.interval}'
    BINARY_NAME = f'NeonTide-Axe-0.2.0-j{args.interval}.bin'
    source, kit, output = (
        path.resolve() for path in (args.source, args.kit, args.output)
    )
    build = source / 'build' / VERSION
    patch_kit = kit
    manifest_path = patch_kit / 'MANIFEST.json'
    manifest = json.loads(manifest_path.read_text())
    require(manifest['base_commit'] == BASE_COMMIT, 'Unexpected manifest base commit.')
    require(git(source, 'rev-parse', 'HEAD') == BASE_COMMIT, 'Upstream HEAD changed.')
    require(sha256(patch_kit / 'neontide-v01.patch') == manifest['patch_sha256'],
            'Patch checksum mismatch.')
    for name, values in manifest['files'].items():
        relative = Path(name)
        require(not relative.is_absolute() and '..' not in relative.parts,
                'Invalid source path in the manifest.')
        path = source / relative
        require(not path.is_symlink() and path.resolve().is_relative_to(source),
                'Unexpected source symlink: ' + name)
        require(path.is_file() and sha256(path) == values['after_sha256'],
                'Patched source changed before packaging: ' + name)

    hash_patch = kit / 'patch-kit-v02' / 'hash-engine-only.patch'
    require(sha256(hash_patch) == '6780649dbca76f19ab0d14735dca7b847cb14de108bdf7a449f5b92e94e6aaea', 'Hash-engine patch checksum mismatch.')
    hash_files = {
        "components/asic/CMakeLists.txt": "d836cf2a77d37dd3deab57976c47dd0e73612a1b6c7cb99e2cbe6956504f4ae7",
        "components/asic/asic.c": "a00de097ed2c4b41db49fd1d24c487a40188bf6bb16331749a72ec73fd73bdc2",
        "components/asic/bm1370.c": "94dc9a68a88de9519c2498e665b149b6088ec285af86e36c7766c1c191909f95",
        "components/asic/include/neontide_hash_schedule.h": "290d001b90eb8e5cea14bedd878a6781929152a6b544ec62b614d4ddef0e8fc1"
    }
    for name, expected in hash_files.items():
        require(sha256(source / name) == expected, 'Hash-engine source mismatch: ' + name)

    submodule = 'components/libsecp256k1/libsecp256k1'
    entry = git(source, 'ls-tree', BASE_COMMIT, '--', submodule).split()
    require(len(entry) >= 3 and entry[0] == '160000', 'Missing submodule pin.')
    submodule_head = git(source / submodule, 'rev-parse', 'HEAD')
    require(submodule_head == entry[2], 'secp256k1 differs from its upstream pin.')
    require(not git(source / submodule, 'status', '--porcelain', '--untracked-files=no'),
            'secp256k1 contains tracked modifications.')

    description = json.loads((build / 'project_description.json').read_text())
    require(description.get('target') == TARGET, 'Unexpected build target.')
    require(description.get('project_version') == VERSION, 'Unexpected firmware version.')
    require((build / 'neontide-idf-version.txt').read_text().strip() == IDF_VERSION,
            'Unexpected recorded ESP-IDF version.')
    commands = json.loads((build / 'compile_commands.json').read_text())
    for filename in ('asic.c', 'bm1370.c'):
        entries = [x for x in commands if x['file'].replace('\\', '/').endswith('/components/asic/' + filename)]
        require(len(entries) == 1, 'Missing or ambiguous ASIC compile command: ' + filename)
        command = entries[0].get('command', ' '.join(entries[0].get('arguments', [])))
        require(re.search(r'(?<!\S)-DNEONTIDE_JOB_INTERVAL_MS=' + str(args.interval) + r'(?!\S)', command),
                'ASIC interval does not match build request: ' + filename)
    binary = build / 'esp-miner.bin'
    require(binary.is_file() and binary.stat().st_size > 0, 'Application binary missing.')
    sdkconfig = build / 'sdkconfig'
    require(sdkconfig.is_file(), 'Build configuration missing.')

    ci_commit = os.environ.get('GITHUB_SHA', '')
    ci_repo = os.environ.get('GITHUB_REPOSITORY', '')
    run_id = os.environ.get('GITHUB_RUN_ID', '')
    require(re.fullmatch(r'[0-9a-fA-F]{40}', ci_commit), 'Missing CI commit SHA.')
    require(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', ci_repo),
            'Missing CI repository identity.')
    require(run_id.isdecimal(), 'Missing CI run ID.')
    require(git(kit, 'rev-parse', 'HEAD') == ci_commit, 'Build-kit HEAD differs from CI SHA.')
    run_url = (
        os.environ.get('GITHUB_SERVER_URL', 'https://github.com').rstrip('/')
        + '/' + ci_repo + '/actions/runs/' + run_id
    )
    digest = sha256(binary)
    receipt = {
        'project_version': VERSION,
        'target': TARGET,
        'gamma602_job_interval_ms': args.interval,
        'hash_engine_patch_sha256': sha256(hash_patch),
        'hash_engine_files_sha256': hash_files,
        'esp_idf_version': '6.0.2',
        'upstream_repository': 'https://github.com/bitaxeorg/ESP-Miner',
        'upstream_commit': BASE_COMMIT,
        'secp256k1_commit': submodule_head,
        'patch_sha256': manifest['patch_sha256'],
        'manifest_sha256': sha256(manifest_path),
        'patched_files_sha256': {
            name: values['after_sha256'] for name, values in manifest['files'].items()
        },
        'ci_repository': ci_repo,
        'ci_commit': ci_commit,
        'ci_run_url': run_url,
        'ci_run_attempt': os.environ.get('GITHUB_RUN_ATTEMPT', '1'),
        'built_at_utc': datetime.now(timezone.utc).isoformat(),
        'binary': BINARY_NAME,
        'bytes': binary.stat().st_size,
        'sha256': digest,
        'sdkconfig_sha256': sha256(sdkconfig),
        'dependencies_lock_sha256': (
            sha256(source / 'dependencies.lock')
            if (source / 'dependencies.lock').is_file() else None
        ),
        'frontend_package_lock_sha256': sha256(
            source / 'main/http_server/axe-os/package-lock.json'
        ),
        'scope': 'Experimental application image; compilation only. No hardware performance claim.',
    }
    # A fresh output directory prevents a failed validation from uploading old output.
    require(not output.exists(), 'Artifact output already exists; use a fresh output directory.')
    output.mkdir(parents=True)
    shutil.copyfile(binary, output / BINARY_NAME)
    (output / 'SHA256SUMS.txt').write_text(digest + '  ' + BINARY_NAME + '\n')
    (output / 'neontide-build-receipt.json').write_text(
        json.dumps(receipt, indent=2) + '\n'
    )
    print('Validated application artifact:', output / BINARY_NAME)
    print('No device was contacted. CI run:', run_url)


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        raise SystemExit('PACKAGING STOPPED: ' + str(error))
