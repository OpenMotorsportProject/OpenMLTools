# Native builds and downloads

The [Native desktop workflow](../.github/workflows/desktop.yml) tests the Rust application and builds optimized executables on three [GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners). The packaging step checks each archive against its staged files. A successful build does not establish that a particular graphics driver or window manager works.

| Build host | Download | Launch after extraction |
|---|---|---|
| Ubuntu 24.04 x64 | `OpenMLTools-linux-x64.zip` | Run `./openmltools` in a graphical session with OpenGL and X11 or Wayland. |
| macOS 26, Apple silicon | `OpenMLTools-macos-arm64.zip` | Open `OpenMLTools.app`. |
| Windows Server 2025 x64 | `OpenMLTools-windows-x64.zip` | Open `openmltools.exe` on a desktop with OpenGL support. |

## Verify before opening

For version 0.1.1 and later, download your ZIP, `SHA256SUMS.txt` and `OpenMLTools.sigstore.json` from the same [desktop release](https://github.com/OpenMotorsportProject/OpenMLTools/releases). Keep the original filenames and line endings in one directory. The earlier 0.1.0 release has checksums only. Do not use its files with a new bundle.

Use a trusted checkout of the release tag, Python 3.10+ and a recent [GitHub CLI with attestation verification](https://cli.github.com/manual/gh_attestation_verify). Confirm the full commit against the intended release and the [successful main workflow](https://github.com/OpenMotorsportProject/OpenMLTools/actions/workflows/desktop.yml). Run the [verifier](verify_release.py) from that checkout, outside the downloads directory. In these examples the downloads are in `../downloads`.

```sh
# Apple silicon
python3 -B desktop/verify_release.py ../downloads --commit "$(git rev-parse HEAD)" --platform macos-arm64

# Linux
python3 -B desktop/verify_release.py ../downloads --commit "$(git rev-parse HEAD)" --platform linux-x64
```

```powershell
# Windows
python -B desktop/verify_release.py ../downloads --commit (git rev-parse HEAD) --platform windows-x64
```

Omit `--platform` to verify all three ZIPs. The CLI can require network access to refresh its trust roots. If verification fails or required files are missing, stop before extraction. Only open the files you verified.

The [GitHub attestation](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations) signs the provenance of the three exact archives and the checksum list. The verifier checks the repository, workflow, hosted runner, main branch and trusted commit. It also checks the signed filenames, the full manifest and the requested ZIP digests. The [unit tests](tests/test_verify_release.py) simulate the CLI response. The workflow separately verifies the real bundle.

**Platform signing is separate.** The Mac app has an ad hoc signature and Apple's [hardened runtime](https://developer.apple.com/documentation/security/hardened-runtime). Apple Developer ID signing and notarization are pending. Windows Authenticode is pending. Linux uses the archive attestation. Operating systems can still block execution. Keep protections enabled and build from trusted source if needed.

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

The test and build jobs have read-only repository access. Checkout credentials are not persisted and action revisions are pinned. It verifies the SHA-256 digest of the [cargo-audit 0.23.0 release](https://github.com/rustsec/rustsec/releases/tag/cargo-audit%2Fv0.23.0) before checking [Cargo.lock](Cargo.lock) against the current [RustSec database](https://rustsec.org/). Run `cargo audit --file desktop/Cargo.lock --deny warnings` locally with that tool installed. Dependency findings or warnings fail the workflow. This check covers published advisories and may change as the database evolves.

Only a push to the project’s main branch can enter the separate signing job after all target builds pass. This job checks the names, source commit, run ID and SHA-256 digests of the raw workflow artifacts. It does not check out code, extract the archives or execute their contents. Only this job can request the OIDC token and write attestations. The original build artifacts and verification files have a 14-day workflow retention period. Release assets are separate copies.

The tests and release build use Cargo's [locked and offline options](https://doc.rust-lang.org/cargo/commands/cargo-build.html) after fetching dependencies. These options restrict Cargo's registry access. They do not sandbox dependency build scripts. Only run build commands on trusted source. Pull requests run the build without uploading executables.

[Using the desktop lab](README.md) · [Project home](../README.md)
