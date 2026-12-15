-- Appended after a single source module by the Cargo verifier.
open Lean Elab Command in
run_cmd do
  let mut count := 0
  for (name, decl) in (← getEnv).constants.map₂.toList do
    if decl.isAxiom then
      throwError "local axiom {name}"
    if decl.isTheorem then
      for a in ← collectAxioms name do
        unless [``propext, ``Quot.sound, ``Classical.choice].contains a do
          throwError "unexpected axiom {a} in {name}"
      if !isPrivateName name && (← findDeclarationRanges? name).isSome then
        count := count + 1
  IO.println s!"checked {count}"

def emitProbe (index : Nat) (x : Rat) : IO Unit :=
  IO.println s!"probe {index} {x.num} {x.den}"
