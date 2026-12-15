/- Executable binary64 calculations. The product rule propagates a tangent. -/
structure Dual where
  value : Float
  deriv : Float

def mulDual (a b : Dual) : Dual :=
  ⟨a.value*b.value, a.deriv*b.value + a.value*b.deriv⟩

def sq (x : Float) : Float := x*x
def sigmoid (x : Float) : Float := 1/(1 + Float.exp (-x))
def adapt (g s : Float) : Float := 0.1*g/(Float.sqrt s + 0.00000001)

def attend (q : Float) (cache : List (Float × Float)) : Float :=
  let (total, out) := cache.foldl (fun (t, v) (key, value) =>
    let a := Float.exp (q*key)
    (t + a, v + a*value)) ((0 : Float), (0 : Float))
  out/total

def probes (x y z : Float) : List Float :=
  -- Unroll two updates. Bias correction cancels factors of (1 - beta).
  let momentum := z - 0.1*x - 0.1*(0.9*x + y)
  let ada := z - adapt x (x*x) - adapt y (x*x + y*y)
  let rms := z - adapt x (0.1*x*x) - adapt y (0.09*x*x + 0.1*y*y)
  let adam := z - adapt x (x*x) - adapt ((0.9*x+y)/1.9) ((0.99*x*x+y*y)/1.99)
  let schedule := z - 0.1*x - 0.05*y
  let clip (g : Float) := max (-1) (min 1 g)
  let clipped := z - 0.1*(clip x + clip y)
  let delta : Float := 1/1024
  let finite := (sq ((z+delta)*x-y) - sq ((z-delta)*x-y))/(4*delta)
  let prod := mulDual ⟨z,1⟩ ⟨x,0⟩
  let err := { prod with value := prod.value - y }
  let deriv := (mulDual err err).deriv / 2

  let h := Float.tanh (x*z)
  let mean := (x+y+z)/3
  let variance := (sq (x-mean) + sq (y-mean) + sq (z-mean))/3
  let gate := sigmoid (x+y)
  let gru := gate*y + (1-gate)*Float.tanh (x + sigmoid (x-y)*y)
  let cell := sigmoid y*z + sigmoid x*Float.tanh (x-y)
  let encoded := (x+y)/2
  let feature := Float.tanh (x*y)

  let cache := [(x,x), (y + Float.sin 1,y)]
  let masked := attend y cache
  let lastKey := z + Float.sin 2
  let full := [(x,x), (y + Float.sin 1,y), (lastKey,z)]
  let updated := cache ++ [(lastKey,z)]
  [(x+y)/2, momentum, ada, rms, adam, schedule, clipped, finite, deriv,
   z-0.1*(h-y)*(1-h*h)*x, (z-mean)/Float.sqrt (variance+0.00001), if y > 0 then 2*x else 0,
   x+Float.tanh (y*x+z), x-y, 2*y+z, z-0.5*y+0.25*x, gru, gate*Float.tanh cell,
   (sq (x-encoded)+sq (y-encoded))/2, Float.tanh (y + (x+z)/2),
   Float.log (1 + Float.exp (x*(z-y))), sq ((x+z)/2-y), 0.9*x+0.1*y,
   z-0.1*(z*feature-x)*feature, sq (z*(x+y)-x),
   attend z full, attend (-z) full, lastKey, masked, attend z updated,
   (x+y)/2, z/2, x+z*feature, 2*(sigmoid (x/2) - sigmoid (y/2))]

def reader (p n bias q : Float) (events : List Float) : List Float :=
  let head (gain sign : Float) :=
    let (total, out) := events.foldl (fun (t, v) e =>
      if e == 0 then (t, v) else
        let a := if e.abs == q then Float.exp gain else 1
        (t + a, if sign*e > 0 then v + a else v)) (Float.exp 3, (0 : Float))
    out/total
  let score := 10*(head p 1 - head n (-1))
  let label : Float := if score.abs ≤ bias ∨ score = 0 then 0 else if score > 0 then 1 else -1
  [-score, bias, score, label]

def main : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let fields := line.trimAscii.toString.splitOn " "
    let values ← match fields.mapM String.toInt? |>.getD [] with
      | [0, x, y, z] => pure (probes x.toFloat y.toFloat z.toFloat)
      | [1, p, n, b, q, w, x, y, z] =>
        pure (reader (p.toFloat/1000000) (n.toFloat/1000000) (b.toFloat/1000000)
          q.toFloat [w.toFloat, x.toFloat, y.toFloat, z.toFloat])
      | _ => throw (IO.userError "invalid fixture")
    IO.println (String.intercalate " " (values.map fun v => toString v.toBits))
