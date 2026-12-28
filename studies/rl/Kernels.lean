def evaluate (a b c d : Int) : List Int :=
  let ratio := Int.ofNat a.natAbs
  let clipped := max 8 (min 12 ratio)
  [a+c+b, c+max b d, min (ratio*b) (clipped*b), d*(c+b-a),
   c+min b d-a, c+min b d]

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
