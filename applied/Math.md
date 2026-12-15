# From the mathematics to the measurement

Use [Jean Gallier and Jocelyn Quaintance’s Penn manuscript](https://www.cis.upenn.edu/~jean/gbooks/geomath.html) as a reference. Section and printed page numbers below refer to the 16 November 2026 edition of *Algebra, Topology, Differential Calculus, and Optimization Theory for Computer Science and Machine Learning*, SHA-256 `ec4878a651583420f955726c32b56cbed89fa2af158827eeb1039bf211c13f2c`, consulted 15 December 2026. Later editions can move the pages. The authors’ page gives their reproduction conditions. The calculations here are independent applications.

| Start in the book | Follow in the code | Test the assumption |
|---|---|---|
| §§12.1–2, pp. 453, 462 · inner products and orthogonality | [Projection residual](math_tools.py) | Can four nonzero errors leave the optimum unchanged? |
| Ch. 13, p. 509 and §23.1, p. 771 · QR and least squares | [Auto MPG fit](efficiency.py) | Which year supplied the responses used to train the curve? |
| §16.6, p. 618 · quaternion interpolation | [Orientation](attitude.py) | Negate one quaternion. Does the inferred orientation change? |
| §§22.4, 23.3, pp. 762, 783 · rectangular SVD and compression | [Document retrieval](search.py) | Does keeping a third direction help the query? |
| §23.4, p. 785 · principal components | [Existing centered PCA](../studies/classical/geometry.py) | Why does a direction and its negative give the same reconstruction? Try [vehicle silhouettes](Research.md#vehicle-silhouettes) next. |
| §30.7, p. 1097 · polynomial interpolation | [Map estimates](engine.py) and [Lagrange check](transfer.py) | Do two constructions agree at every omitted Mazda point? |
| §§39.1–3, pp. 1443–1462 · derivatives and Jacobians | [Polynomial sensitivity](Efficiency.md#differentiate-the-fitted-curve) | How does an hp input scale change the slope? |
| §39.7, p. 1485 · Taylor expansion | [Suspension identification](Suspension.md) | Does a wider difference interval help both acceleration and displacement? |
| §42.1, p. 1547 · positive definite quadratic optimization | [Cholesky solve](../studies/classical/algebra.py) in the [sparse refit](suspension.py) | What happens if none of the sensors moves? |
| §49.6, p. 1728 · gradient descent | [Gradient step](../core/README.md) and [adaptive fits](../studies/classical/linear.py) | Compare updating one reading at a time with fitting the batch. |

## A residual you can verify by hand

Run `python3 -B applied/math_tools.py`. Evaluate $p(x)=2-3x+x^2$ at $x=(-1,0,1,2)$ and add errors $e=(-1,3,-3,1)$. The four noisy responses are $(5,5,-3,1)$. Why does [the solver](math_tools.py) recover the same quadratic?

The dot products of $e$ with the constant, linear and squared columns are all zero. For any coefficient change $d$ and design $A$ formed from those columns,

$$
\|e-Ad\|_2^2=\|e\|_2^2-2e^TAd+\|Ad\|_2^2=20+\|Ad\|_2^2.
$$

Distinct sample locations make these three columns independent, so only $d=0$ minimizes the squared error. The checking code also recovers the slope $2x-3$. A constant predictor duplicated in the design instead triggers a controlled failure. The catalog's [two-column SVD solver](../studies/classical/linear.py) illustrates the different choice of returning a minimum-norm fit.

## Interpolation, fitting and prediction

At a missing speed, three distinct neighbors determine a quadratic exactly. Lagrange interpolation and a square QR solve must give the same value, even though they use different arithmetic. The [Mazda check](Transfer.md) compares them. On the [392 cars](Efficiency.md), a degree-two model usually has a residual. Its QR solve balances errors across the training observations. Neither numerical agreement nor a small training error guarantees performance on future observations.

For a uniformly sampled velocity, the centered difference uses values at $t-h$ and $t+h$. Taylor expansion cancels the even powers and leaves a leading truncation error proportional to $h^2$ for smooth motion. Independent equal-variance velocity errors of standard deviation $s$ would give acceleration noise of standard deviation $s/(\sqrt{2}h)$. Correlated errors change that expression. The [simulation](Suspension.md) shows how derivative error and trajectory error can move in different directions.

Watch Steve Brunton’s UW lectures on [SVD approximation](https://www.youtube.com/watch?v=xy3QyyhiuY4) and [discovering dynamics](https://www.youtube.com/watch?v=gSCa78TIldg). Use the [study template](../Vault/Study-template.md) to turn a theorem or worked exercise into a new measurement with a failing control.
