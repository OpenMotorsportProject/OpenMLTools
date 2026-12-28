# OpenMLTools for desktop

Run the native experiments from the repository root with Rust 1.95 or later.

```sh
cargo run --locked --manifest-path desktop/Cargo.toml
cargo test --locked --manifest-path desktop/Cargo.toml
python3 -B desktop/tests/oracle.py
```

The first build downloads pinned dependencies. The executable runs offline. It draws controls with Rust and egui. It embeds the source examples, public data and trained weights at compile time. The application has no Python, Fortran, web server, WebView, USB or external model requirement.

## Try an experiment

- **Automotive.** Hide one entry on the [2018 Toyota ALPHA map](../applied/Engine.md). Click a speed on the plot or use the two sliders. Compare linear interpolation with nearest lookup at fixed torque. **Largest linear error** selects the largest absolute error among all 104 gaps. **Reset** returns to 45.7 N·m near 3,000 rpm. The source is a constructed EPA map. The Python study adds a quadratic fit and [a Mazda comparison](../applied/Transfer.md).

- **Signal lab.** Replay a synthetic 12-second trace. Select a filter and use **Pin current** to save its settings. Changing the noise or waveform feeds the same new readings to both filters. Click a trace to inspect a sample or type a precise value into a numeric control.
- **Attention.** Edit the weights for seed 7 of the [trained reader](../studies/neural/README.md) and check predictions against all 1,920 held-out questions. Select **Conflicting** to see both signs for a single channel. Compare **Zero gains** with **Restore trained**.
- **Tools.** Search the [117 studies](../Vault/Tools.md) and [42 foundations](../core/README.md) by name, ID or family. Search for **reinforcement learning** to find the four decision examples and [six new RL algorithms](../studies/rl/README.md). Press Enter to open the first result. Click the plot to choose an input. **Source** highlights the calculation in each language. Scroll to read the surrounding code, then use **Show calculation** to return. Where a Python example calls another module, expand it below the listing. Rust computes the displayed results. The six-language comparisons run separately.
- **Bench.** Inspect a signed decision and compare the stored [physical observations](../Vault/Board-measurements.md) with the software reference. This view never opens a serial connection.

![Fortran source for a selected scalar Kalman filter, with the state update highlighted](screens/fortran.png)

## Reading the surface

In **Attention → Loss surface**, drag on the mesh to set both gains. The vertical axis measures mean negative log probability of the expected class, in nats. Lower values mean the model assigned more probability to the correct answers. Accuracy can stay constant while this loss changes.

![Attention loss surface over two gains at a fixed unknown bias](screens/attention.png)

The grid spans 0 to 8 on both gain axes and holds the unknown bias at the current setting. The ring marks the trained gain pair at that bias. The trained loss in the header always uses all three original weights. Each grid point groups equivalent questions by the counts of matching and nonmatching events of each sign and their expected class. The headline metrics replay every question. [Tests](src/surface.rs) compare those calculations. Exploring held-out results is an educational exercise. Tuning on these questions would invalidate them as an independent test of a new model.

## Maintaining the explorer

The guides for [foundations](guide/core.tsv), [signals](guide/signals.tsv), [classical methods](guide/classical.tsv), [neural models](guide/neural.tsv) and [deployment](guide/edge.tsv) map each stable tool ID to input roles, an output label and six one-based source lines in the order Rust, Python, Fortran, Lean, C and C++. A dash hides an unused input. When editing an example, check its highlighted statement and update any moved line numbers. The [guide tests](src/guide.rs) check all 918 locations for a nonempty statement inside a recognized declaration and sample the hidden inputs for independence. These structural tests cannot verify the meaning of a highlighted expression. The [independent oracle](tests/oracle.py) checks the numeric results separately.

## Runtime boundaries

The default build reads its example data and program listings from the executable. Source is selectable text. The app provides no code execution, URL launcher, model import, file drop, shell, analytics, updater, device control or network client. Controls use bounded inputs and the search field accepts up to 80 characters. Session settings reset on exit.

The project forbids unsafe Rust in the application crate. The graphics, windowing and clipboard dependencies use system services and can contain unsafe code. The program runs with the user's privileges. The [build and audit notes](BUILD.md) describe the dependency check, packaging, signing limits and test-only screenshot feature. [Third-party notices](NOTICE.md) accompany the binaries.

These are educational examples, unreviewed academically and not for submission. The references are selective.

[Back to the library](../README.md)

[Platform builds and package verification](BUILD.md)
