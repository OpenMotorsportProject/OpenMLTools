# Dynomation 6 readout audit

At 3,000 rpm, the flywheel produces a reported **275.1 hp**. Dividing 123.2 lb/h by that power gives 0.44784 lb/(hp·h). The table prints **0.426**. What power makes the printed result plausible?

The [runner](run.py) evaluates two denominators on every row. From the repository root run `python3 -B engine_physics/run.py --report "$HOME/Desktop/sim_sample.pdf" --rpm 3000`. Use `--rpm 1800` or `--rpm 4800` to change the worked row.

## The piston force clue

If the column called BASE force is a mean indicated force over one stroke per cylinder, its work per four-stroke engine cycle is force × stroke × cylinders. This gives a second **candidate** for the power basis.

| At 3,000 rpm | Calculation | Result |
|---|---|---:|
| Shaft hp | 481.7 lb·ft × 2π × 3000 / 33000 | 275.1464 hp |
| Brake from reported losses | 304.0 − 12.9 − 15.9 | 275.2 hp |
| Candidate gross | 2621 lbf × 4 in × 8 × 3000 / 792000 | 317.6970 hp |
| Candidate brake | 317.6970 − 12.9 − 15.9 | 288.8970 hp |
| BSFC with candidate brake | 123.2 / 288.8970 | 0.426450 lb/(hp·h) |

At the displayed precision, the conventional calculation agrees at **10 of 28** speeds. The force-based candidate agrees at **28 of 28**. Multiplying the printed IMEP by bore area to reconstruct BASE force agrees only **3 times**. The columns appear to use different intermediate quantities. We have no evidence that identifies a particular smoothing filter, software defect or internal algorithm. A second run changing only one input would test this hypothesis.

## Read from the physical inputs forward

The owner's report is the 3 August 2026 **6.03.43_CD-DL** FE wave-assisted run, with extended integration. Page numbers below follow the PDF itself. The [source register](Sources.md) describes why the atmospheric J1349 preset and a 1.00000 factor are insufficient to infer a certified test or the solver internals.

| Page | Treatment |
|---|---|
| 3 and 6 | Eight cylinders, 4.125 in bore and 4 in stroke imply 427.64930 in³. A 7.116 in rod gives rod/stroke 1.779. Compression 9.50 gives 103.05759 cc clearance and 979.04715 cc at BDC per cylinder. These agree with print. Read the [geometry](Equations.md). |
| 3–5 | Keep the 1.881 in head exhaust diameter distinct from the 1.900 in running value. Requested 0.006 in events give 79° overlap, the reported true events give 84°. [Valve arithmetic](Valves.md) examines both bases and 16 flow coefficients. |
| 3, 6 and 7 | Twin turbos, intercooler, plenum, ports, header dimensions, automatic spark settings and the convergence log describe inputs or numerical settings. Their maps, burn profile, flow boundary conditions and loss models are absent. The solver iteration count supplies no physical equation. |
| 8–10 | Torque to hp, gross minus both positive losses, mechanical efficiency, piston speed, all four MEP conversions and the pressure budget each agree at 28/28 speeds within displayed precision. Spark in degrees BTDC remains an observed output. |
| 11 and 12 | Investigate fuel, charge and loss bases below. Manifold and port psi lack a confirmed absolute/gauge reference in the tables. Preserve both. Exhaust spoilage is separate from the two loss percentages. |
| 13 | Nitrous request is zero. The before and after columns agree with the baseline at every speed. Blank increment fields stay blank. No enabled nitrous case is inferred. |
| 14–17 | The speed plot, 2,400 rpm port pressure and velocity plots and cylinder pressure–volume graph are visual evidence. No curve was digitized. A line on the plot does not supply the missing final numeric row. |

## Air, fuel and mass conventions

- Interpreting the reported retained mass M in lb/min using the printed atmospheric density and four-stroke reference flow recovers all 28 VE percentages. Multiplying the induction CFM by that same atmospheric density fails all 28. The effective M/CFM interval common to the rows is approximately 0.06909883–0.06910041 lb/ft³. It differs from the 0.07221 ambient value. The volume-flow reference is unresolved.
- The effective ratio 60M/fuel rate is consistent with 12.81 on every row. This equals 1.05 × the entered 12.20 AFR. The factor's physical meaning and the composition represented by M remain unknown. Treating M as pure air and using 12.20 directly fails all 28 fuel-rate checks.
- If fuel conversion efficiency and BSFC share a basis, the implied heating value is 100 × 2544.43358/(efficiency percent × BSFC) Btu/lb. All rows admit a common value in about 20,398–20,446 Btu/lb. This inference does not identify the fuel. The separately labeled evaporative cooling value of 134 Btu/lb is unsuitable as chemical combustion energy.
- Reversion plus exhaust loss agrees with total loss wherever both are printed, **27 of 27**. At 4,800 rpm the exhaust cell is blank. The final 1.3% is spoilage. The importer explicitly preserves the missing cell.
- Let x be total loss as a fraction. If M is retained mass on the same basis as lost material, conservation predicts 14000 M x / [N z (1−x)] grains lost per cylinder per cycle. It misses all 28 rows. An empirical alternative uses 14000 × (fuel rate × 12.20 / 60) × x(1+x)/(N z). It fits **28/28**. The 14,000 comes from two revolutions and 7,000 grains/lb. The approximation omits x³/(1−x) relative to the full factor x/(1−x), and changes the mass basis. The [Lean proof](Mechanics.lean) checks the polynomial remainder. This hypothesis was discovered on these rows and needs an independent run.

## Conditional simulation

The [closed cycle](Cycle.md) uses the case geometry, rpm, reference temperature and density, listed AFR and printed VE, PMEP and FMEP. It treats filling as air on the ambient basis, without applying boost again. Synthetic assumptions include 43 MJ/kg chemical energy, 85% release, constant γ = 1.35 and a smooth 50° burn starting 15° before TDC. The [scenario](run.py) gives **385.91 hp at 3,000 rpm**, versus 275.1 printed. That gap is retained. This conditional calculation uses outputs from the report as boundary conditions. It is neither independent validation nor a calibrated prediction. More detailed work needs pressure traces, fresh mass, gas properties and separate loss measurements.

## Reproduction and limits

The [importer](readout.py) accepts only SHA-256 `d15c67c3325766d67f79f02fbe79a87d8a7ddf49f111a3a403a8ae0ebe93a970`. The 17-page print has six speed tables of 28 rows, 1,600 to 7,000 rpm in steps of 200. The configured stop is 7,200 and the table states a 28-point limit. No missing speed is interpolated. Every table must have the same ordered keys and column units. Headers, averages, image samples and empty increase fields are excluded. Keep the original private. No PDF, extracted table, embedded figure, or executable from Motion Software is distributed here.

The 22 comparisons use nominal design settings and exact speed labels. Printed measurements span ±½ of the last shown digit. The interval calculations use floating-point endpoints and propagate the ranges before testing for overlap. The method is a display-resolution check, not a rigorous interval enclosure, statistical confidence interval or validation of physical sensor accuracy. Each test is marginal, and shared columns make outcomes dependent. All reported counts are regression targets set after inspection. The authoritative calculated results can be regenerated from this source and report revision. Local evidence under `local/` belongs to this run until superseded or the private case is retired.
