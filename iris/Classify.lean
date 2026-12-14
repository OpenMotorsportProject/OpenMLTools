/- Lean 4, executable integer classification on the bounded stream from run.py. -/
abbrev Point := Array Int

structure Sample where
  point : Point
  label : Nat

structure Center where
  total : Point
  count : Int
  deriving Inhabited

def fit (train : Array Sample) : Array Center := Id.run do
  let mut centers := #[]
  for c in [:3] do
    let group := train.filter fun row => row.label == c
    let total := Array.ofFn fun j : Fin 4 =>
      group.foldl (fun s row => s + row.point[j.val]!) (0 : Int)
    centers := centers.push ⟨total, Int.ofNat group.size⟩
  return centers

def numerator (q total : Point) (count : Int) : Int := Id.run do
  let mut d := 0
  for j in [:4] do
    d := d + (count * q[j]! - total[j]!) ^ 2
  return d

def predict (centers : Array Center) (train : Array Sample) (q : Point) :
    Nat × Nat × Nat := Id.run do
  -- Compare squared distances with positive denominators by cross multiplication.
  let mut winner := 0
  for c in [1:3] do
    let a := centers[c]!
    let b := centers[winner]!
    if numerator q a.total a.count * b.count ^ 2 <
       numerator q b.total b.count * a.count ^ 2 then
      winner := c

  -- The non-strict comparator keeps the left entry on an equal distance.
  let distances := train.toList.map fun row => (numerator q row.point 1, row.label)
  let ranked := distances.mergeSort fun a b => decide (a.1 ≤ b.1)
  let labels := (ranked.take 3).map Prod.snd
  let mut popular := 0
  for c in [1:3] do
    if labels.count c > labels.count popular then popular := c
  return (winner, labels.head!, popular)

def fields (line : String) (size : Nat) : IO (Array Nat) := do
  let tokens := line.trimAscii.toString.splitOn " "
  unless tokens.length == size do throw (IO.userError "wrong field count")
  tokens.toArray.mapM fun token => do
    let some n := token.toNat? | throw (IO.userError "expected a natural number")
    return n

def point (row : Array Nat) : IO Point := do
  let xs := row.extract 0 4
  if xs.any (· > 255) then throw (IO.userError "invalid feature")
  return xs.map Int.ofNat

def main : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let sizes ← fields line 2
    let n := sizes[0]!
    let tests := sizes[1]!
    unless 3 ≤ n && n ≤ 150 && 1 ≤ tests && tests ≤ 150 do
      throw (IO.userError "invalid batch size")
    let mut training : Array Sample := #[]
    for _ in [:n] do
      let row ← fields (← stdin.getLine) 5
      if row[4]! ≥ 3 then throw (IO.userError "invalid label")
      training := training.push ⟨← point row, row[4]!⟩
    let centers := fit training
    if centers.any (·.count == 0) then throw (IO.userError "missing class")
    for _ in [:tests] do
      let query ← point (← fields (← stdin.getLine) 4)
      let (center, one, three) := predict centers training query
      IO.println s!"{center} {one} {three}"
