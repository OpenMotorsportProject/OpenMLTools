"""Package an already-built native executable. No uploads or application launch."""

import argparse
import hashlib
from pathlib import Path
import platform
import plistlib
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
PACKAGE = "OpenMLTools"


def target():
    system = {"Darwin": "macos", "Windows": "windows", "Linux": "linux"}
    arch = {"arm64": "arm64", "aarch64": "arm64", "x86_64": "x64", "amd64": "x64"}
    return system[platform.system()] + "-" + arch[platform.machine().lower()]


def digest(path):
    with path.open("rb") as stream:
        checksum = hashlib.sha256()
        for block in iter(lambda: stream.read(1 << 20), b""):
            checksum.update(block)
        return checksum.hexdigest()


def mac_bundle(binary, root):
    app = root / (PACKAGE + ".app")
    contents = app / "Contents"
    executable = contents / "MacOS" / "openmltools"
    resources = contents / "Resources"
    executable.parent.mkdir(parents=True)
    resources.mkdir()
    shutil.copyfile(binary, executable)
    executable.chmod(0o755)
    shutil.copyfile(HERE / "OpenMLTools.icns", resources / "OpenMLTools.icns")
    for filename in ("LICENSE", "NOTICE.md"):
        shutil.copyfile(root / filename, resources / filename)
    manifest = (HERE / "Cargo.toml").read_text(encoding="utf-8")
    version = re.search(r'^version = "([0-9]+\.[0-9]+\.[0-9]+)"$', manifest, re.M)
    if not version:
        raise ValueError("Expected a three-part package version")
    info = {
        "CFBundleExecutable": executable.name,
        "CFBundleIconFile": "OpenMLTools.icns",
        "CFBundleIdentifier": "org.openmotorsportproject.openmltools",
        "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleName": PACKAGE,
        "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": version[1],
        "CFBundleVersion": version[1],
        "NSHighResolutionCapable": True,
    }
    (contents / "Info.plist").write_bytes(plistlib.dumps(info))
    arch = subprocess.check_output(["/usr/bin/lipo", "-archs", executable],
                                   timeout=30, text=True).strip()
    if arch != platform.machine():
        raise ValueError("Expected a native, single-architecture macOS executable")
    subprocess.run(["/usr/bin/codesign", "--force", "--sign", "-", "--timestamp=none",
                    "--options", "runtime", app], check=True, timeout=60)
    subprocess.run(["/usr/bin/codesign", "--verify", "--strict", "--deep", app],
                   check=True, timeout=60)
    return executable


def check_target(binary, host):
    """Reject a wrong-platform binary before labeling the ZIP. mac_bundle uses lipo."""
    os_name, arch = host.split("-")
    with binary.open("rb") as stream:
        header = stream.read(64)
        if os_name == "linux":
            machine = {"x64": 62, "arm64": 183}[arch]
            if (len(header) == 64 and header[:6] == b"\x7fELF\x02\x01"
                    and int.from_bytes(header[16:18], "little") in (2, 3)
                    and int.from_bytes(header[18:20], "little") == machine):
                return
        elif os_name == "windows" and len(header) == 64 and header[:2] == b"MZ":
            machine = {"x64": 0x8664, "arm64": 0xaa64}[arch]
            stream.seek(int.from_bytes(header[60:64], "little"))
            pe = stream.read(26)
            if (len(pe) == 26 and pe[:4] == b"PE\0\0"
                    and int.from_bytes(pe[4:6], "little") == machine
                    and pe[24:26] == b"\x0b\x02"):
                return
    raise ValueError(f"Invalid binary header for {host}")


def package(binary, output):
    if not binary.is_file() or binary.is_symlink() or not binary.stat().st_size:
        raise ValueError("Expected a nonempty regular executable")
    output.mkdir(parents=True, exist_ok=True)
    if output.is_symlink() or any(output.iterdir()):
        raise ValueError("Choose a new or empty output directory")
    host = target()
    with TemporaryDirectory(prefix="openmltools-") as directory:
        root = Path(directory)
        shutil.copyfile(HERE.parent / "LICENSE", root / "LICENSE")
        shutil.copyfile(HERE / "NOTICE.md", root / "NOTICE.md")
        if host.startswith("macos-"):
            executable = mac_bundle(binary, root)
        else:
            executable = root / ("openmltools.exe" if host.startswith("windows-") else "openmltools")
            shutil.copyfile(binary, executable)
            check_target(executable, host)
            executable.chmod(0o755)
        files = sorted(p for p in root.rglob("*") if p.is_file())
        archive = output / f"{PACKAGE}-{host}.zip"
        with ZipFile(archive, "x", compression=ZIP_DEFLATED) as zipped:
            for path in files:
                zipped.write(path, path.relative_to(root).as_posix())
        with ZipFile(archive) as zipped:
            if zipped.testzip() is not None or len(zipped.namelist()) != len(files):
                raise ValueError("ZIP verification failed")
            for path in files:
                info = zipped.getinfo(path.relative_to(root).as_posix())
                if hashlib.sha256(zipped.read(info)).hexdigest() != digest(path):
                    raise ValueError(f"ZIP mismatch for {info.filename}")
                if path == executable and not host.startswith("windows-") and not (
                        (info.external_attr >> 16) & 0o100):
                    raise ValueError("Archive lost the executable permission")
    receipt = f"{digest(archive)}  {archive.name}\n"
    with (output / "SHA256SUMS.txt").open("x", encoding="ascii", newline="\n") as handle:
        handle.write(receipt)
    return archive


def self_test():
    """Exercise the real packaging path without signing any existing program."""
    with TemporaryDirectory(prefix="openmltools-test-") as directory:
        root = Path(directory)
        source = root / "sample.rs"
        source.write_text("fn main() {}\n", encoding="ascii")
        for host in ["windows-x64", "linux-x64"]:
            try:
                check_target(source, host)
            except ValueError:
                continue
            raise ValueError("Accepted a source file as an executable")
        binary = root / ("sample.exe" if platform.system() == "Windows" else "sample")
        subprocess.run(["rustc", source, "-o", binary], cwd=root, check=True, timeout=90)
        before = digest(binary)
        dest = root / "dist"
        archive = package(binary, dest)
        expected = f"{digest(archive)}  OpenMLTools-{target()}.zip\n"
        if digest(binary) != before or (dest / "SHA256SUMS.txt").read_text() != expected:
            raise ValueError("Changed input or incorrect package receipt")
        try:
            package(binary, dest)
        except ValueError:
            return
        raise ValueError("Accepted an occupied output directory")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--binary", type=Path)
    cli.add_argument("--output", type=Path)
    cli.add_argument("--self-test", action="store_true")
    args = cli.parse_args()
    if args.self_test and not (args.binary or args.output):
        self_test()
        print("Packaging self-test passed")
    elif args.binary and args.output and not args.self_test:
        package(args.binary, args.output)
        print((args.output / "SHA256SUMS.txt").read_text(encoding="ascii"), end="")
    else:
        cli.error("supply --binary and --output together or use --self-test")
