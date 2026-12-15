# OpenMLTools security

For downloaded builds, use the [attested package instructions](desktop/BUILD.md) and a trusted release revision. Version 0.1.0 predates the signing workflow. Each archive contains the program, license and notices. Release provenance establishes the origin of specific bytes. It cannot guarantee a defect-free program or replace operating system checks.

## What the checks cover

| Control | Scope |
|---|---|
| [CodeQL](https://github.com/OpenMotorsportProject/OpenMLTools/security/code-scanning) | GitHub's default static checks for Actions, C/C++, Python and Rust. Lean, assembly and Fortran are outside that suite. |
| [Dependency alerts](https://github.com/OpenMotorsportProject/OpenMLTools/security/dependabot) and RustSec | GitHub dependency alerts plus an audit of the locked Cargo graph on each workflow run. Known advisories and warnings fail the native build. |
| Secret scanning and push protection | GitHub checks for supported secret patterns. Keep private material out of the project and reports. |
| [Native workflow](.github/workflows/desktop.yml) | A clean signing job checks the output of the platform matrix and binds all ZIPs and the checksum list to one source revision. |
| [Reference tests](verify/README.md) | Numerical comparisons, invalid input checks and embedded instruction replays. These measure correctness on the tested cases. |

The default desktop executable uses embedded examples, bounded controls and read-only source listings. It runs with your user privileges. Its Rust crate forbids unsafe code. Dependencies can use native code and system services, including the clipboard. The build and verification tools are separate programs. Run them only from trusted checkouts.

## Maintainer checks

Run the [platform checks](desktop/BUILD.md) and the following commands before distributing a new version. Use an up-to-date RustSec database. After publishing, fetch the public ZIPs, checksum list and signature bundle again and verify the complete set against the release commit.

```sh
python3 -B verify/check.py
python3 -B verify/fortran.py --mutate
python3 -B -m unittest discover -s desktop/tests -p 'test_*.py'
cargo audit --file desktop/Cargo.lock --deny warnings
cargo clippy --locked --manifest-path desktop/Cargo.toml --all-targets --no-deps -- -D warnings
```

## Reporting

Use a private reporting channel listed on the [repository Security page](https://github.com/OpenMotorsportProject/OpenMLTools/security) if available. Otherwise request private contact from the maintainers without sharing sensitive details in a public issue. Include the release tag, platform and observed behavior. Omit credentials and personal information.
