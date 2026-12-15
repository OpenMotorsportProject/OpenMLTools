/- One scalar example per index.json entry. IO uses binary64 bits for full precision. -/
def vote (x : Float) : Float := if x > 0 then 1 else 0
def bell (x : Float) : Float := Float.exp (-0.5*x*x)
def power2 (x : Float) : Float := Float.exp (x * Float.log 2)

def evaluate (x y z : Float) : Array Float :=
  let ax : Float := (Float.abs (x))
  let ay : Float := (Float.abs (y))
  let az : Float := (Float.abs (z))
  let wx : Float := 1.0 / (max (1.0) (ax))
  let wy : Float := 1.0 / (max (1.0) (ay))
  let wz : Float := 1.0 / (max (1.0) (az))
  let minimum : Float := (min (x) ((min (y) (z))))
  let maximum : Float := (max (x) ((max (y) (z))))
  let r : Float := z - x*y
  let qr : Float := (z - x) / 2.0
  let svd : Float := 2.0*(x + y + z) / 15.0
  let elastic_net : Float := ((max (z - x - 1.0) (0.0)) - (max (x - z - 1.0) (0.0))) / 3.0
  let irls : Float := (wx*x + wy*y + wz*z) / (wx + wy + wz)
  let quantile_regression : Float := x + y + z - minimum - maximum
  let rls : Float := y + x*r / (0.85 + x*x)
  let lms : Float := y + 0.2*x*r
  let robust_regression : Float := (min (1.0) ((max (-1.0) (r))))

  let vx : Float := (vote (x))
  let vy : Float := (vote (y))
  let vz : Float := (vote (z))
  let plus : Float := (bell (x - 1.0))
  let minus : Float := (bell (x + 1.0))
  let bern_count : Float := vx + vy + vz
  let bernoulli_nb : Float := (bern_count + 1.0) / 5.0
  let multinomial_nb : Float := (ax + 1.0) / (ax + ay + az + 3.0)
  let bayesian_regression : Float := z*x*y / (1.0 + x*x)
  let gmm : Float := (plus + minus) / (2.0*(Float.sqrt (6.283185307179586)))
  let em : Float := plus / (plus + minus)
  let gaussian_process : Float := y*(bell (z - x)) / 1.25
  let kde : Float := ((bell (z - x)) + (bell (z - y))) / (2.0*(Float.sqrt (6.283185307179586)))

  let delta : Float := 2.0*x - y - z
  let cart : Float := delta*delta / 6.0
  let pruning_tree : Float := (vote (cart - 0.5))
  let bagging : Float := (3.0*x + 4.0*y + 2.0*z) / 9.0
  let random_forest : Float := (vote (bern_count - 1.0))
  let adaboost : Float := 4.0*vx + 2.0*vy + 2.0*vz - 4.0
  let gradient_boosting : Float := x + 0.25*((y + z)/2.0 - x)
  let stacking : Float := 0.25*x + 0.75*y

  let pca : Float := (3.0*x + 4.0*y) / 5.0
  let whitening : Float := pca / 2.0
  let ica : Float := x*x*x*y
  let nmf : Float := (ax + 2.0*ay) / 5.0
  let sparse_coding : Float := (max (0.0) (x - 0.2)) - (max (0.0) (-x - 0.2))
  let kernel_pca : Float := (plus - minus) / (Float.sqrt (2.0*(1.0 - (bell (2.0)))))
  let manifold : Float := (min (ax) (ay + az))

  let cx : Float := 1.0 - (vote (x - 0.5))
  let cy : Float := 1.0 - (vote (y - 0.5))
  let cz : Float := 1.0 - (vote (z - 0.5))
  let lloyd : Float := (cx*x + cy*y + cz*z) / (max (1.0) (cx + cy + cz))
  let kmedoids : Float := maximum - minimum
  let hierarchical : Float := (min ((Float.abs (x - y))) ((Float.abs (x - z))))
  let dbscan : Float := 3.0 - (vote ((Float.abs (x - y)) - 1.0)) - (vote ((Float.abs (x - z)) - 1.0))
  let isolation_forest : Float := (power2 (-6.0*(1.0 + ax) / 13.0))
  let one_class_svm : Float := (plus + minus - 1.0 - (bell (2.0))) / 2.0
  let lof : Float := (1.0 + ax)*(1.0/(1.0 + ay) + 1.0/(1.0 + az)) / 2.0

  #[qr, svd, elastic_net, irls,
    quantile_regression, rls, lms, robust_regression,
    bernoulli_nb, multinomial_nb, bayesian_regression, gmm,
    em, gaussian_process, kde, cart,
    pruning_tree, bagging, random_forest, adaboost,
    gradient_boosting, stacking, pca, whitening,
    ica, nmf, sparse_coding, kernel_pca,
    manifold, lloyd, kmedoids, hierarchical,
    dbscan, isolation_forest, one_class_svm, lof]

def main : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let fields := line.trimAscii.toString.splitOn " "
    let [x, y, z] := fields.mapM String.toInt? |>.getD []
      | throw (IO.userError "expected three integers")
    let values := evaluate x.toFloat y.toFloat z.toFloat
    IO.println (String.intercalate " " (values.toList.map fun v => toString v.toBits))
