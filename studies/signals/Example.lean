/- Executable Float examples for four readings in [0, 7]. -/

def sq (x : Float) := x*x
def flag (yes : Bool) : Float := if yes then 1 else 0

def middle (x : Array Float) : Float :=
  let sorted := x.qsort
  (sorted[1]! + sorted[2]!)/2

def compensated (x : Array Float) : Float := Id.run do
  let mut total : Float := 0
  let mut correction : Float := 0
  for v in (#[1e18] ++ x ++ #[-1e18]) do
    let next := total + v
    correction := correction + (if total.abs ≥ v.abs then (total-next)+v else (v-next)+total)
    total := next
  return total + correction

def warp (x : Array Float) : Float := Id.run do
  -- At most five terms of cost at most seven. 36 represents an unreachable path.
  let mut costs : Array Float := #[0, 36, 36, 36]
  for i in [:3] do
    let mut next : Array Float := #[36]
    for j in [1:4] do
      let best := min costs[j-1]! (min costs[j]! next[j-1]!)
      next := next.push (best + (x[i]! - x[j]!).abs)
    costs := next
  return costs[3]!

def evaluate (na nb nc nd : Nat) : Array Float := Id.run do
  let raw := #[na, nb, nc, nd]
  let x := raw.map Nat.toFloat
  let a := x[0]!
  let b := x[1]!
  let c := x[2]!
  let d := x[3]!
  let mut mean : Float := 0
  let mut m2 : Float := 0
  let mut cov : Float := 0
  let mut high : Float := 0.5
  let mut correct : Float := 0
  let mut residuals : Array Float := #[0, 0]
  let mut bins : Array Float := Array.replicate 8 0
  let mut count1 : Float := 0
  let mut count2 : Float := 0
  let hot := (Array.range 8).map (fun j => flag (na == j))
  for i in [:4] do
    let v := x[i]!
    let delta := v-mean
    mean := mean+delta/(i+1).toFloat
    m2 := m2+delta*(v-mean)
    cov := cov+delta*i.toFloat/2
    bins := bins.modify raw[i]! (· + 1)
    count1 := count1 + flag (raw[i]! % 3 == na % 3)
    count2 := count2 + flag (raw[i]! / 3 == na / 3)
    let bit := if v ≥ 4 then 1 else 0
    correct := correct + flag (bit == i % 2)
    residuals := residuals.modify bit (fun r => r+v/7-(i%2).toFloat)
    let prior := 0.25+high/2
    let yes := prior*(if bit == 1 then 3 else 1)
    let no := (1-prior)*(if bit == 1 then 1 else 3)
    high := yes/(yes+no)
  let center := middle x
  let mad := middle (x.map (fun v => (v-center).abs))
  let lo := min a (min b c)
  let hi := max a (max b c)
  let scaled := if hi > lo then (d-lo)/(hi-lo) else d/7
  let span := max b (max c d) - min b (min c d)
  let inner := (2*b-c-d).abs+(2*c-b-d).abs+(2*d-b-c).abs
  let observed := (a+b-c-d).abs
  let extreme := 1 + flag ((a+c-b-d).abs ≥ observed) + flag ((a+d-b-c).abs ≥ observed)
  let mut ap : Float := 0
  let mut auc : Float := 0
  for pos in #[b,d] do
    let top := x.filter (fun v => v ≥ pos)
    ap := ap + (flag (b ≥ pos) + flag (d ≥ pos))/top.size.toFloat
    for neg in #[a,c] do
      auc := auc + flag (pos > neg) + 0.5*flag (pos == neg)
  let ece := (residuals[0]!.abs+residuals[1]!.abs)/4

  let mx := (a+b+c)/3
  let my := (b+c+d)/3
  let mut xx : Float := 0
  let mut xy : Float := 0
  let mut innov : Float := 0
  let mut state := a
  let mut p : Float := 1
  let mut mass : Float := 0
  let mut weighted : Float := 0
  let mut left : Float := 0
  let mut best : Float := -1
  let mut split : Float := 0
  for i in [:3] do
    let v := x[i]!
    let y := x[i+1]!
    xx := xx + sq (v-mx)
    xy := xy + (v-mx)*(y-my)
    innov := y-v-innov/2
    let gain := (p+1)/(p+2)
    state := state + gain*(y-state)
    p := gain
    let weight := 1/(1+sq (v-d))
    mass := mass+weight
    weighted := weighted+v*weight
    let k := (i+1).toFloat
    left := left+v
    let score := sq (4*left-k*(a+b+c+d))/(k*(4-k))
    if score > best then
      best := score
      split := k
  let ar := if xx > 0 then my+xy/xx*(d-mx) else my
  let mut level := (a+b)/2
  let mut trend : Float := 0
  let mut season := #[a-level, b-level]
  for i in [:2] do
    let prev := level
    level := (x[i+2]! - season[i]! + prev + trend)/2
    trend := (level-prev+trend)/2
    season := season.set! i ((x[i+2]! - level + season[i]!)/2)
  return #[
    m2/4, compensated x, mad, span, cov/4, bins[na]!, min count1 count2,
    bins[7]!, hot[nb]!, scaled, b+2*c, c-b, sq (a-c)+sq (d-b), (a+b-c-d)/2,
    (c-d)/Float.sqrt 2, (c+d)/2, if inner < 2*(b+c+d) then my else 0,
    ((c-b).abs+(d-c).abs)/2, sq (a-b)/8, extreme/3, correct, ap/2, auc/4,
    ece, d+(a+b+c-lo-hi), ar, d+innov/2, level+trend+season[0]!, state,
    weighted/mass, high, split, warp x]

def main : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let fields := line.trimAscii.toString.splitOn " "
    let [a,b,c,d] := fields.mapM String.toNat? |>.getD []
      | throw (IO.userError "expected four readings")
    if [a,b,c,d].any (· > 7) then throw (IO.userError "reading above seven")
    let values := evaluate a b c d
    IO.println (String.intercalate " " (values.toList.map fun v => toString v.toBits))
