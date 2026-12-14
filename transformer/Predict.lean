/- Lean 4. Executable floating-point inference, no theorem about accuracy. -/
structure Event where
  key : Fin 4
  value : Float

def predict (w : Array Float) (q : Fin 4) (events : Array Event) : Float := Id.run do
  let scores := events.map fun e => w[4*q.val + e.key.val]! / 2
  let peak := scores.foldl max scores[0]!
  let weights := scores.map fun s => Float.exp (s - peak)
  let total := weights.foldl (· + ·) 0
  let mut context : Float := 0
  for a in weights, e in events do
    context := context + (a / total) * e.value
  let z := context + w[16 + q.val]!
  let mut logit := z
  for j in [20, 26] do
    let hidden := max 0 (w[j + q.val]! + z * w[j + 4]!)
    logit := logit + w[j + 5]! * hidden
  return logit

def readInts (line : String) (count : Nat) : IO (Array Int) := do
  let fields := line.trimAscii.toString.splitOn " "
  unless fields.length == count do throw (IO.userError "invalid row length")
  fields.toArray.mapM fun token => do
    let some v := token.toInt? | throw (IO.userError "expected integer")
    return v

def channel (k : Int) : IO (Fin 4) := do
  if k < 0 then throw (IO.userError "negative channel")
  if h : k.toNat < 4 then return ⟨k.toNat, h⟩
  throw (IO.userError "invalid channel")

def main : IO Unit := do
  let stdin ← IO.getStdin
  let packed ← readInts (← stdin.getLine) 32
  let w := packed.map fun x => x.toFloat / 1000000
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let row ← readInts line 9
    let q ← channel row[0]!
    let mut events : Array Event := #[]
    for i in [:4] do
      let k ← channel row[2*i+1]!
      let v := row[2*i+2]!
      if (events.any fun e => e.key == k) || (v != 1 && v != -1) then
        throw (IO.userError "invalid event")
      events := events.push ⟨k, v.toFloat⟩
    IO.println (predict w q events)
