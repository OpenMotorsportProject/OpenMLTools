/- Floating-point examples. Centroid.lean proves the integer reduction separately. -/
def positive (v : Float) : Float := if v > 0 then 1 else 0

def evaluate (x y z : Float) : Array Float :=
  let total : Float := x + y + z
  let dot : Float := x - 2*y + z
  let energy : Float := x*x + y*y + z*z
  let mean : Float := total / 3
  let variance : Float := (((x-mean)*(x-mean) + (y-mean)*(y-mean) + (z-mean)*(z-mean))) / 3
  let low : Float := (min (x) ((min (y) (z))))
  let high : Float := (max (x) ((max (y) (z))))
  let median : Float := total - low - high
  let minmax : Float := if high > low then (z-low) / (high-low) else 0
  let standard : Float := if variance > 0 then (z-mean) / (Float.sqrt (variance)) else 0
  let ema : Float := (((x+y) / 2 + z)) / 2

  let mae : Float := (((Float.abs (x)) + (Float.abs (y)) + (Float.abs (z)))) / 3
  let rmse : Float := (Float.sqrt (energy / 3))
  let huber : Float := if (Float.abs (z)) ≤ 1 then z*z / 2 else (Float.abs (z)) - 0.5
  let hinge : Float := (max (0) (1-z))
  let relu : Float := (max (0) (z))
  let sigmoid : Float := 1 / ((1 + (Float.exp (-z))))
  let softmax : Float := (Float.exp (z-high)) / (((Float.exp (x-high)) + (Float.exp (y-high)) + (Float.exp (z-high))))
  let cross_entropy : Float := (high-z) + (Float.log ((Float.exp (x-high)) + (Float.exp (y-high)) + (Float.exp (z-high))))

  let ols : Float := (z-x) / 2
  let ridge : Float := (z-x) / 3
  let lasso : Float := (((max (0) (z-x-1)) - (max (0) (x-z-1)))) / 2
  let gradient_step : Float := x - 0.125*(x*y-z)*y
  let hinge_step : Float := if x*y < 1 then x + 0.125*y else x
  let perceptron : Float := if x*y ≤ 0 then x+y else x

  let logistic : Float := 1 / ((1 + (Float.exp (-(x - 2*y + 1)))))
  let centroid : Float := if 3*x - 2*y + 1 > 0 then 1 else 0
  let rbf : Float := (Float.exp (-0.5*(((x-y)*(x-y) + (y-z)*(y-z)))))
  let knn : Float := if (Float.abs (x+2)) ≤ (Float.abs (x-1)) then 0 else 1
  let naive_bayes : Float := 1 / ((1 + (Float.exp (-(2*x + 2*y)))))
  let kernel_svm : Float := (Float.exp (-0.5*(x-1)*(x-1))) - (Float.exp (-0.5*(x+1)*(x+1)))
  let pca : Float := (x+y) / (Float.sqrt (2))

  let stump : Float := if x > 0 then 1 else 0
  let tree : Float := if x > 0 then (positive (y)) else (positive (z))
  let forest : Float := (positive (stump + (positive (y)) + (positive (z)) - 1))
  let boost : Float := (positive (2*stump + (positive (y)) + (positive (z)) - 2))
  let kmeans : Float := if x ≤ 0 then (-2+x) / 2 else -2

  let neuron : Float := (max (0) (x - 2*y + 1))
  let mlp : Float := (max (0) (x-y)) + (max (0) (y-x))
  let convolution : Float := (x + 2*y + z) / 4
  let rnn : Float := (Float.tanh (z + 0.5*(Float.tanh (y + 0.5*(Float.tanh (x))))))
  let attention : Float := ((x*(Float.exp (x-high)) + y*(Float.exp (y-high)) + z*(Float.exp (z-high)))) / (((Float.exp (x-high)) + (Float.exp (y-high)) + (Float.exp (z-high))))

  #[total, dot, energy, mean, variance, low,
    high, median, minmax, standard, ema, mae,
    rmse, huber, hinge, relu, sigmoid, softmax,
    cross_entropy, ols, ridge, lasso, gradient_step, hinge_step,
    perceptron, logistic, centroid, rbf, knn, naive_bayes,
    kernel_svm, pca, stump, tree, forest, boost,
    kmeans, neuron, mlp, convolution, rnn, attention]

def main : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let fields := line.trimAscii.toString.splitOn " "
    let [x, y, z] := fields.mapM String.toInt? |>.getD []
      | throw (IO.userError "expected three integer half-units")
    let values := evaluate (x.toFloat / 2) (y.toFloat / 2) (z.toFloat / 2)
    IO.println (String.intercalate " " (values.toList.map fun v => toString v.toBits))
