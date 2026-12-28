# How cam timing and port geometry change cylinder filling

At **3,600 rpm**, advancing both lobes by 4 crank degrees preserves 79° of overlap. It closes the intake earlier. In this example the volume at intake closure rises relative to clearance volume, yet the model traps **5.18 mg less** gas. A larger geometric compression ratio at closure alone cannot establish better filling.

[Valve reconstruction](Profiles.md) · [Python solver](paths.py) · [Rust geometry](../rust/src/paths.rs) · [Rust pressure solver](../rust/src/filling.rs) · [Exact equations](Paths.lean) · [Proof checks](../rust/README.md)

## Reproduce the comparison

Run from the [project root](../../README.md). Each default uses a synthetic engine. The optional report stays local.

```sh
cargo run --offline --locked --manifest-path engine_physics/rust/Cargo.toml
python3 -B engine_physics/hardware/run.py
python3 -B engine_physics/hardware/run.py --report "$HOME/Desktop/sim_sample.pdf"
```

The first command needs Cargo and the pinned Lean. The second runs Python and Rust with separate Lean processes. The last adds [private report checks](../Readout.md) using pypdf and macOS PDFKit. For Python alone, append `--python-only` to either Python command. For the independent private Rust route, append `-- --report "$HOME/Desktop/sim_sample.pdf"` to the Cargo command.

## What the report supplies

The reference case combines requested timing with the filling and emptying (FE) dimensions estimated in the run log. It is conditional on those estimates. The [vendor manual on taper](https://www.motionsoftware.com/UpdaterData/Dynomation6/Dynomation-UsersManual.pdf#page=98), [runner wall temperature](https://www.motionsoftware.com/UpdaterData/Dynomation6/Dynomation-UsersManual.pdf#page=99), [induction flow rating](https://www.motionsoftware.com/UpdaterData/Dynomation6/Dynomation-UsersManual.pdf#page=234) and [cam timing conventions](https://www.motionsoftware.com/UpdaterData/Dynomation6/Dynomation-UsersManual.pdf#page=142) explains the input fields. The flow law and pressure solver below are our own test model.

| Report pages | Meaning and units | Use in this experiment |
|---|---|---|
| 3 | Bore 4.125 in, stroke 4 in, rod 7.116 in, zero pin offset | One cylinder, slider-crank motion. The printed engine has eight. |
| 3 | Common plenum, 1000 CFM rated at 1.500 inHg depression, 120 °F runner wall, 3° FE taper | Take the whole rating as a single inlet restriction. Assume gas temperature equals wall temperature throughout. Test a separate interpretation of taper. |
| 3–4 | Intake running diameter 2.314 in, exhaust 1.881 or 1.900 in. Test diameters 2.420 and 1.900 in. One valve per port. | Use page 4 running values and the two Cd columns at 28 inH₂O. Vary exhaust diameter separately, holding Cd fixed. |
| 5 | 10-point cam. Desired and reported timings at 0.006 in valve and 0.050 in lobe. Rocker 1.6, lobe 0.386 in, zero lash. | Fit either a smooth or linear [candidate lift curve](Profiles.md) through both thresholds and 0.6176 in peak. Use the reported true events only for sensitivity. The acceleration indices have no assigned SI units. |
| 6 | 9.50 compression, 103.1 cc combustion volume, 979.0 cc BDC. Late Hemi chamber. | Derive clearance from displacement and compression. Separately use the rounded clearance, or add 5 cc. Head, gasket, dome, relief and deck entries are unavailable. Many splits have the same sum. |
| 6 | Open FE header. Primary 2.160 in diameter × 31.400 in long, collector 4.320 × 20.625 in. | Keep the page 6 dimensions. Page 7 rounds the collector length to 20.63 in. Treat diameters as internal. |
| 7 | FE estimates of intake minimum and maximum 3.00 and 4.83 in², runner 10.00 in, exhaust minimum 2.63 in² | Use the first FE group. Exclude the separate optimum-area estimates. Blank wave-action fields remain unknown. |

The report also gives twin turbo settings, intercooler limits, a chamber-specific typical advance of 19.5°, automatic spark optimization and 80% vaporization before intake closure. This experiment uses no fuel, spark, turbine map, boost or calibration from the reported torque, VE or pressure columns. The [conditional fired calculation](../Cycle.md) remains separate.

## The four-volume experiment

```text
fixed inlet ⇄ runner ⇄ moving cylinder ⇄ primary ⇄ collector ⇄ fixed outlet
                intake valve       exhaust valve
```

The two ends are fixed at 101325 Pa absolute. Each cell contains one ideal gas with R = 287.05 J/(kg K) and common fixed T in kelvin. Heat exchange sufficient to hold T constant is implicit. Each cycle starts and ends at the assumed zero-lift intake closure, six crank degrees later than the 0.006 in closing event. Time per step is Δθ/(6 rpm) seconds with Δθ in crank degrees.

1. Convert inches to metres. Swept volume is πB²S/4, clearance is swept/(CR−1). With r = S/2 and rod length l, piston travel from firing TDC is r(1−cos θ) + l − √(l²−r²sin²θ). Multiply travel by bore area and add clearance. The IVC ratio is volume at the intake seat closing angle divided by clearance.
2. Approximate runner storage as a circular frustum of length L with end areas a and b. Its volume is L(a+√(ab)+b)/3. The taper experiment substitutes b = π(√(a/π)+L tan(α/2))², assuming included angle α. It never adds taper twice. Primary and collector volumes are πD²L/4.
3. Sample the two valve areas at each step midpoint. Combine each effective curtain area A with its port area B using AB/√(A²+B²). This smooth restriction approximates a smaller opening while allowing both restrictions to matter. The final two connections use the primary and collector cross sections.
4. Put h = 0.65 √(RT) A_link Δt for those four links. The dimensionless 0.65 is an assumed mobility factor in addition to the valve Cd. For the inlet put h = p_ref Q_rated Δt / Δp_rated with Q in m³/s and 3386.389 Pa per inHg. This extends a single rating as a linear pressure-flow relation. All h have units m³.
5. Signed mass transfer from left to right is h(p_left−p_right)/(RT). At **new** pressures solve the four simultaneous equations below. With both valves closed this preserves pV in the cylinder. The common links cancel in the sum, leaving only the two reservoir fluxes.

```text
p_j (V_new,j + h_left + h_right)
    = p_old,j V_old,j + h_left p_left + h_right p_right
W_step = (p_old,cylinder + p_new,cylinder) (V_new,cylinder − V_old,cylinder) / 2
```

Python eliminates the two ends first. Rust solves the tridiagonal equations for deviations from ambient, marching from the inlet. Both require the four pressures to return within 0.00001 Pa in at most 40 cycles. Work is ∮p dV per cylinder per cycle, positive out. Trapped mg includes residual gas. Net intake subtracts reverse flow, and the reverse column gives its positive magnitude.

## What changes at 3,600 rpm

Results below use the local example. Each row changes one assumption from the first row. The mesh is 1° unless specified.

| Change | Overlap at 0.006 in | IVC ratio | Trapped gas (mg) | Work (J) |
|---|---:|---:|---:|---:|
| Requested timing, smooth | 79° | 6.153 | 869.52 | −73.63 |
| Both advanced 4° | 79° | 6.439 | 864.34 | −74.03 |
| Both retarded 4° | 79° | 5.860 | 873.57 | −73.22 |
| Intake alone advanced 4° | 83° | 6.439 | 864.38 | −73.12 |
| Exhaust alone advanced 4° | 75° | 6.153 | 869.49 | −74.51 |
| Both durations increased 8° | 87° | 5.860 | 872.66 | −73.21 |
| Peak lifts increased 5% | 79° | 6.153 | 872.81 | −73.18 |
| Linear lift segments | 79° | 6.153 | 862.02 | −74.37 |
| Reported true timing | 84° | 6.007 | 868.43 | −73.42 |
| Intake minimum area reduced 20% | 79° | 6.153 | 846.94 | −74.09 |
| Clearance increased 5 cc | 79° | 5.914 | 873.60 | −72.84 |
| Quarter-degree mesh | 79° | 6.153 | 870.23 | −74.10 |

The two lift reconstructions share the same timing and peak anchors. Their 7.50 mg difference exceeds the 3.29 mg change from 5% more peak lift. A measured lift history would therefore constrain an assumption large enough to alter interpretation of the sweep. The 1° to 0.25° mesh shift is 0.71 mg and 0.47 J on the reference case. Treat effects of that size or smaller cautiously. Cross-language agreement does not bound model error.

The model omits other cylinders, plenum sharing, pressure-wave propagation, inertia, flow choking, variable gas temperature and heat release. It cannot identify the proprietary solver, predict tuned lengths or establish flywheel power. The most useful next measurements are lift versus crank angle, low-lift and reverse-flow bench data, then simultaneous absolute intake, cylinder and exhaust pressures on a motored engine. Hold out speeds and cam settings when fitting flow coefficients. [Open research and datasets](../Sources.md) · [Machine learning studies](../ml/README.md).
