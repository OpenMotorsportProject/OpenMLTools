# OpenMLTools for desktop

Run the native experiments from the repository root with Rust 1.95 or later.

```sh
cargo run --locked --manifest-path desktop/Cargo.toml
cargo test --locked --manifest-path desktop/Cargo.toml
python3 -B desktop/tests/oracle.py
```

The first build downloads pinned dependencies. The executable runs offline. It draws controls with Rust and egui. It embeds the source examples, public data and trained weights at compile time. The application has no Python, Fortran, web server, WebView, USB or external model requirement.

## Try an experiment

- **Signal lab.** Replay a synthetic 12-second trace, compare tracking error and change the filter. A pinned filter processes the same readings.
- **Attention.** Edit the weights for seed 7 of the [trained reader](../studies/neural/README.md) and check predictions against all 1,920 held-out questions.
- **Tools.** Search the [111 studies](../Vault/Tools.md) and [42 foundations](../core/README.md), edit inputs and inspect the corresponding source. Rust computes the displayed results. The six-language comparisons run separately.
- **Bench.** Inspect a signed decision and compare the stored [physical observations](../Vault/Board-measurements.md) with the software reference. This view never opens a serial connection.

These are educational examples, unreviewed academically and not for submission. The references are selective.

[Back to the library](../README.md)
