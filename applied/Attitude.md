# Which way was the car pointing at the event?

An inertial measurement unit (IMU) reports yaw of +179° and then −179° a tenth of a second later. A camera frame lands halfway between them. Averaging the signed angles points the car at 0°. A steady turn through the wrap puts it at **180°**, facing the other way.

Run the [offline study](attitude.py) from the repository root. Change the event time from 0 to 100 ms.

```sh
python3 -B applied/attitude.py --ms 50
python3 -B applied/attitude.py --ms 75
```

| Event | Linear signed yaw | Spherical interpolation | Linear angular error |
|---:|---:|---:|---:|
| 25 ms | +89.5° | 179.5° | 90° |
| 50 ms | 0° | 180° | 180° |
| 75 ms | −89.5° | 180.5° | 90° |

For yaw alone, unwrapping the angles first would also solve this example. The advantage of spherical linear interpolation (SLERP) is that it can interpolate the entire orientation in three dimensions.

## Match a timestamp

Use active rotations from vehicle to world coordinates in a right-handed frame, with positive yaw about the upward axis. Each sample holds a time and a unit quaternion in scalar-first order *(w, x, y, z)*. The clocks must be synchronized. The example starts with orientation estimates and does no sensor fusion.

1. Find the two timestamps bracketing the event. Divide elapsed time from the earlier one by the gap to obtain the fraction *u*. Reject unordered, duplicate or nonfinite times and requests outside the recording.
2. The quaternions *q* and *−q* describe the same orientation. If the endpoint dot product is negative, negate the second quaternion. This selects the shorter arc. An exact relative half-turn has two equally short paths, so the code rejects interior queries within a dot product tolerance of 10⁻¹⁴ of that tie.
3. Let θ be the arccosine of the corrected dot product. Interpolate with the sine weights below. For a dot product within 10⁻¹² of one, use a normalized linear blend to avoid division by a tiny sine.

$$
q(u)=\frac{\sin((1-u)\theta)}{\sin\theta}q_0+
      \frac{\sin(u\theta)}{\sin\theta}q_1.
$$

## Test beyond yaw

Generate a known rotation of 15° + 60°/s × *t* around the tilted unit axis (1, 2, 2)/3. Keep only samples at 0, 2 and 2.5 s. At 0.5 s a normalized linear blend is **2.204228°** off because it travels along the arc at a varying speed.

The checks compare SLERP against the analytic rotation at 251 evenly spaced times, repeat after reversing the middle quaternion’s sign, and test 101 yaw timestamps. Angular errors must stay below 10⁻¹⁰ degrees. They also exercise coincident and nearly coincident attitudes, opposite quaternion signs, invalid norms and the half-turn ambiguity.

These synthetic motions assume a fixed axis and constant angular speed per interval. For a deliberate counterexample, let the car turn +270° between observations. The same endpoints also allow −90°. SLERP chooses the shorter turn and misses the actual midpoint by 180°. No interpolation can infer the missing revolution count from those endpoints alone.

## Sources and reuse

[Gallier and Quaintance, Penn, §16.6, pp. 618–620](https://www.cis.upenn.edu/~jean/math-deep.pdf#page=618) derives Shoemake’s interpolation formula. Section 16.2 explains the two quaternion signs. Page references use the 16 November 2026 edition. The vehicle events, conventions and tests here are original applications.

For an open-source comparison see [SciPy Slerp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.transform.Slerp.html) and [Rotation.from_quat](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.transform.Rotation.from_quat.html). Use `scalar_first=True` with these tuples. SciPy is neither required nor bundled. Sources checked 15 December 2026. [Project license](../LICENSE).
