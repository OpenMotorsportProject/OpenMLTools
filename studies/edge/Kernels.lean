def evaluate (a b c d : Int) : List Int := Id.run do
  let x := #[a,b,c,d]
  let weights : Array Int := #[65,27,127,75]
  let fixed := (a*b).sign * ((Int.ofNat (a*b).natAbs + 8) / 16)
  let peak := x.foldl (fun p u => max p u.natAbs) 0
  let mut cut := -161
  let mut sparse := -161
  let mut tiled := -161
  for i in [:4] do
    if weights[i]! >= 32 then cut := cut + x[i]! * weights[i]!
  for i in [0,2,3] do
    sparse := sparse + x[i]! * weights[i]!
  for offset in [0,3] do
    for i in [offset:min (offset+3) 4] do
      tiled := tiled + x[i]! * weights[i]!
  let products := x.zipWith (· * ·) weights
  let target := c + max b d
  return [fixed, 65*a+27*b+127*c+75*d-161, Int.ofNat peak, cut, sparse,
          tiled, products.foldl (· + ·) (-161), a+b, a+target, target,
          if a >= 0 then 4*b else 0]

def main : IO Unit := do
  let input ← IO.getStdin
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let fields := (line.trimAscii.toString.splitOn " ").mapM String.toInt?
    let some [a,b,c,d] := fields | throw (IO.userError "expected four integers")
    if [a,b,c,d].any (fun n => n < -128 || n > 127) then
      throw (IO.userError "signed bytes only")
    IO.println (String.intercalate " " ((evaluate a b c d).map toString))
