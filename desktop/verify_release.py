"""Verify downloaded OpenMLTools packages with GitHub CLI before extraction."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess
import sys


REPOSITORY = "OpenMotorsportProject/OpenMLTools"
WORKFLOW = REPOSITORY + "/.github/workflows/desktop.yml"
PLATFORMS = ("linux-x64", "macos-arm64", "windows-x64")
ARCHIVES = {platform: f"OpenMLTools-{platform}.zip" for platform in PLATFORMS}
MANIFEST = "SHA256SUMS.txt"
BUNDLE = "OpenMLTools.sigstore.json"


def file_state(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Expected a regular file, no links allowed: {path}")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def read_manifest(path):
    # Match the entire file, including order, exact basenames, spaces and LF.
    pattern = "".join(r"([0-9a-f]{64})  " + re.escape(name) + "\n"
                      for name in ARCHIVES.values())
    with path.open("rb") as stream:
        data = stream.read(1024)
    match = re.fullmatch(pattern, data.decode("ascii"))
    if not match:
        raise ValueError(f"Expected three canonical SHA-256 lines in {MANIFEST}")
    checksums = dict(zip(ARCHIVES.values(), match.groups()))
    checksums[MANIFEST] = hashlib.sha256(data).hexdigest()
    return checksums


def attest(path, bundle, commit, checksums):
    result = subprocess.run([
        "gh", "attestation", "verify", str(path),
        "--bundle", str(bundle),
        "--repo", REPOSITORY,
        "--signer-workflow", WORKFLOW,
        "--source-ref", "refs/heads/main",
        "--source-digest", commit,
        "--deny-self-hosted-runners",
        "--predicate-type", "https://slsa.dev/provenance/v1",
        "--format", "json",
    ], check=True, timeout=90, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
    # gh verifies artifact digests. Bind each one to its expected filename too.
    try:
        [report] = json.loads(result.stdout)
        subjects = report["verificationResult"]["statement"]["subject"]
        signed = {item["name"]: item["digest"]["sha256"] for item in subjects}
    except (ValueError, TypeError, KeyError) as error:
        raise ValueError(f"Invalid gh verification result for {path.name}") from error
    if len(subjects) != len(checksums) or signed != checksums:
        raise ValueError(f"Signed subjects disagree with {MANIFEST}")


def verify(directory, commit, platform=None):
    if not re.fullmatch("[0-9a-fA-F]{40}", commit):
        raise ValueError("Supply the full 40-digit hexadecimal commit from a trusted source")
    directory = directory.absolute()
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("Expected a downloads directory, no links allowed")
    archives = list(ARCHIVES.values()) if platform is None else [ARCHIVES[platform]]
    names = [MANIFEST, BUNDLE, *archives]
    # Also enforce spelling on case-insensitive filesystems.
    missing = set(names) - {entry.name for entry in directory.iterdir()}
    if missing:
        raise ValueError("Missing download: " + ", ".join(sorted(missing)))
    before = {name: file_state(directory / name) for name in names}
    bundle = directory / BUNDLE
    # gh accepts JSON Lines too. Require a single shared provenance bundle.
    if bundle.stat().st_size > 1_048_576:
        raise ValueError("Unexpectedly large provenance bundle")
    if not isinstance(json.loads(bundle.read_bytes()), dict):
        raise ValueError(f"Expected one JSON object in {BUNDLE}")
    checksums = read_manifest(directory / MANIFEST)
    attest(directory / MANIFEST, bundle, commit.lower(), checksums)
    for name in archives:
        path = directory / name
        checksum = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1 << 20), b""):
                checksum.update(block)
        if checksum.hexdigest() != checksums[name]:
            raise ValueError(f"SHA-256 mismatch for {name}")
        attest(path, bundle, commit.lower(), checksums)
    for name in names:
        if file_state(directory / name) != before[name]:
            raise ValueError(f"{name} changed during verification")
    return archives


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("directory", type=Path, help="directory containing the downloaded files")
    cli.add_argument("--commit", required=True, help="full trusted main commit SHA")
    cli.add_argument("--platform", choices=PLATFORMS, help="verify only this platform's ZIP")
    args = cli.parse_args(argv)
    try:
        archives = verify(args.directory, args.commit, args.platform)
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError) as error:
        print(f"Verification failed: {error}", file=sys.stderr)
        return 1
    print(f"Verified at {args.commit}: " + ", ".join(archives))
    return 0


if __name__ == "__main__":
    sys.exit(main())
