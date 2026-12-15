# Native builds and downloads

The [Native desktop workflow](../.github/workflows/desktop.yml) tests the Rust application and builds optimized executables on three [GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners). The packaging step checks each archive against its staged files. A successful build does not establish that a particular graphics driver or window manager works.

| Build host | Download | Launch after extraction |
|---|---|---|
| Ubuntu 24.04 x64 | `OpenMLTools-linux-x64.zip` | Run `./openmltools` in a graphical session with OpenGL and X11 or Wayland. |
| macOS 15, Apple silicon | `OpenMLTools-macos-arm64.zip` | Open `OpenMLTools.app`. |
| Windows Server 2025 x64 | `OpenMLTools-windows-x64.zip` | Open `openmltools.exe` on a desktop with OpenGL support. |

Open [Native desktop runs](https://github.com/OpenMotorsportProject/OpenMLTools/actions/workflows/desktop.yml), select a **successful push to main** for the revision you want, then download its platform ZIP. GitHub requires sign-in for [workflow artifacts](https://docs.github.com/en/actions/managing-workflow-runs-and-deployments/managing-workflow-runs/downloading-workflow-artifacts). They expire after 14 days. Each ZIP contains the executable, MIT license and attribution notes.

Before extracting, compare the ZIP's SHA-256 digest with the value printed in the **same run's job summary**. For example, use `shasum -a 256 OpenMLTools-macos-arm64.zip`, `sha256sum OpenMLTools-linux-x64.zip` or PowerShell's `Get-FileHash .\OpenMLTools-windows-x64.zip -Algorithm SHA256`. A digest checks file integrity relative to that run. It cannot independently authenticate the publisher.

The Mac app uses an ad hoc signature and Apple's [hardened runtime](https://developer.apple.com/documentation/security/hardened-runtime). It has no Developer ID or notarization. The Windows and Linux builds are unsigned. System policies can block these downloads. Keep those policies in place and use a trusted local build when appropriate.

## Rebuild from a trusted checkout

Use [Rust](https://rust-lang.org/tools/install/) 1.95.0 and Python 3.10 or later on the target platform. macOS requires the Xcode command-line tools for native linking and signing. Use the MSVC Rust toolchain on Windows. From the repository root, run these commands in a fresh checkout.

```sh
cargo fetch --locked --manifest-path desktop/Cargo.toml
cargo test --locked --offline --manifest-path desktop/Cargo.toml
cargo build --release --locked --offline --manifest-path desktop/Cargo.toml
python3 -B desktop/package.py --self-test
python3 -B desktop/package.py --binary desktop/target/release/openmltools --output desktop/dist
```

On Windows substitute `python` and add `.exe` to the binary path. If you override `CARGO_TARGET_DIR`, pass the executable in its `release` subdirectory. The [packager](package.py) requires a new or empty output directory. It writes a ZIP and `SHA256SUMS.txt`. The self-test packages a disposable Rust program, verifies the receipt, checks that the input binary did not change and rejects a second write to the same directory. Use the application’s default feature set for distribution. The optional `capture` build is for local screenshot tests only.

## Build safeguards

The workflow grants read access to repository contents, disables persisted checkout credentials and pins action revisions. It verifies the SHA-256 digest of the [cargo-audit 0.23.0 release](https://github.com/rustsec/rustsec/releases/tag/cargo-audit%2Fv0.23.0) before checking [Cargo.lock](Cargo.lock) against the current [RustSec database](https://rustsec.org/). Run `cargo audit --file desktop/Cargo.lock --deny warnings` locally with that tool installed. Dependency findings or warnings fail the workflow. This check covers published advisories and may change as the database evolves.

The tests and release build use Cargo's [locked and offline options](https://doc.rust-lang.org/cargo/commands/cargo-build.html) after fetching dependencies. These options restrict Cargo's registry access. They do not sandbox dependency build scripts. Only run build commands on trusted source. Pull requests run the build without uploading executables.

[Using the desktop lab](README.md) · [Project home](../README.md)
