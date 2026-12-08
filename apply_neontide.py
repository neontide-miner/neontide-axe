#!/usr/bin/env python3
"""Apply the exact reviewed candidate to an existing v2.15.4 checkout."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def stop(message):
    raise SystemExit('PATCH STOPPED: ' + message)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, default=Path.home() / 'Downloads/NeonTide-Axe')
    p.add_argument('--check-only', action='store_true')
    args = p.parse_args()
    kit = Path(__file__).resolve().parent
    source = args.source.expanduser().resolve()
    manifest = json.loads((kit / 'MANIFEST.json').read_text())
    patch = kit / 'neontide-v01.patch'
    if digest(patch) != manifest['patch_sha256']:
        stop('The patch checksum does not match this package.')
    if not source.is_dir():
        stop('Original checkout not found at ' + str(source))

    def git(*arguments, capture=True):
        return subprocess.run(['git', '-C', str(source), *arguments],
            text=True, capture_output=capture, check=False)

    head = git('rev-parse', 'HEAD')
    top = git('rev-parse', '--show-toplevel')
    if head.returncode or top.returncode:
        stop('Use the original Git clone; an extracted ZIP lacks its submodule pin.')
    if Path(top.stdout.strip()).resolve() != source:
        stop('The source must be the root of the original Git checkout.')
    if head.stdout.strip() != manifest['base_commit']:
        stop('The checkout is not at the expected v2.15.4 base commit.')

    before, after, mismatches = True, True, []
    for name, values in manifest['files'].items():
        relative = Path(name)
        if relative.is_absolute() or '..' in relative.parts:
            stop('Invalid path in package manifest.')
        path = source / relative
        if path.is_symlink() or not path.resolve().is_relative_to(source):
            stop('Unexpected symlink at ' + name)
        if path.exists() and not path.is_file():
            stop('Expected a source file at ' + name)
        actual = digest(path)
        before &= actual == values['before_sha256']
        after &= actual == values['after_sha256']
        if actual not in (values['before_sha256'], values['after_sha256']):
            mismatches.append(name)
    if after:
        print('NeonTide v0.1 patch is already applied and matches this package.')
        return
    if not before:
        details = ', '.join(mismatches[:8]) or 'partial application or mixed source versions'
        stop('Source differs from the expected original: ' + details + '. No files changed.')
    checked = git('apply', '--check', str(patch))
    if checked.returncode:
        stop('Git could not apply the patch cleanly.\n' + checked.stderr)
    if args.check_only:
        print('Source checks passed; no files changed.')
        return
    applied = git('apply', str(patch))
    if applied.returncode:
        stop('Git reported an application failure; inspect the checkout.\n' + applied.stderr)
    for name, values in manifest['files'].items():
        if digest(source / name) != values['after_sha256']:
            stop('Post-application checksum mismatch at ' + name)
    print('Applied NeonTide Axe v0.1 to ' + str(source))
    print('Source checks passed. No miner was contacted.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        stop(str(error))
