import Std

/- Exact algebra for cycle.py. Volumes and normalized burn coordinates are
   inputs here. See Cycle.md for the numerical and physical boundaries. -/
namespace Cycle

-- offset is the transverse crank displacement, axial the rod projection.
theorem rodShortening (rod axial offset : Rat)
    (h : axial*axial + offset*offset = rod*rod) (hn : rod + axial ≠ 0) :
    offset*offset / (rod + axial) = rod - axial := by
  have h' := Rat.div_mul_cancel (a := offset*offset) hn
  grind

def swept (area stroke : Rat) := area * stroke
def volume (clearance area travel : Rat) := clearance + area * travel

theorem deadCenters (clearance area stroke : Rat) :
    volume clearance area stroke - volume clearance area 0 = swept area stroke := by
  unfold volume swept
  grind

theorem compression (area stroke cr : Rat) (h : cr - 1 ≠ 0) :
    let clearance := swept area stroke / (cr - 1)
    volume clearance area stroke = cr * volume clearance area 0 := by
  have h' := Rat.div_mul_cancel (a := swept area stroke) h
  unfold volume swept at *
  grind

def air (p v ve r t : Rat) := p / (r * t) * v * ve
def fuel (mass afr : Rat) := mass / afr
def released (mass lhv fraction : Rat) := mass * lhv * fraction

theorem charge (p v ve r t : Rat) (h : r * t ≠ 0) :
    air p v ve r t * (r * t) = p * v * ve := by
  have h' := Rat.div_mul_cancel (a := p) h
  unfold air
  grind

theorem fuelHeat (mass afr lhv fraction : Rat) (h : afr ≠ 0) :
    released (fuel mass afr) lhv fraction * afr = mass * lhv * fraction := by
  have h' := Rat.div_mul_cancel (a := mass) h
  unfold released fuel
  grind

def smooth (x : Rat) := x*x*(3 - 2*x)

theorem burnEnds : smooth 0 = 0 ∧ smooth 1 = 1 := by unfold smooth; grind

theorem burnMonotone (x y : Rat) (hx : 0 ≤ x) (h : x ≤ y) (hy : y ≤ 1) :
    smooth x ≤ smooth y := by
  have h1 := Rat.mul_nonneg hx (show 0 ≤ 1 - x from by grind)
  have h2 := Rat.mul_nonneg (show 0 ≤ y from by grind) (show 0 ≤ 1 - y from by grind)
  have h3 := Rat.mul_nonneg hx (show 0 ≤ 1 - y from by grind)
  have h4 := Rat.mul_nonneg (show 0 ≤ y from by grind) (show 0 ≤ 1 - x from by grind)
  have h5 := Rat.mul_nonneg (show 0 ≤ y-x from by grind)
    (show 0 ≤ 2*(x*(1-x)+y*(1-y))+x*(1-y)+y*(1-x) from by grind)
  unfold smooth
  grind

-- k = γ - 1, u in joules, v in cubic metres.
def initial (m r t k : Rat) := m * r * t / k
def pressure (u k v : Rat) := k / v * u

theorem initialGasLaw (m r t k v : Rat) (hk : k ≠ 0) (hv : v ≠ 0) :
    pressure (initial m r t k) k v * v = m * r * t := by
  have h1 := Rat.div_mul_cancel (a := m*r*t) hk
  have h2 := Rat.div_mul_cancel (a := k) hv
  unfold pressure initial
  grind

-- a and b are the two pressure coefficients multiplied by ΔV/2.
def advance (u q a b : Rat) := ((1 - a) * u + q) / (1 + b)
def work (u u' a b : Rat) := a*u + b*u'

theorem trapezoid (u u' k v v' : Rat) :
    let d := (v' - v) / 2
    work u u' (k / v * d) (k / v' * d) =
      (pressure u k v + pressure u' k v') * d := by
  unfold work pressure
  grind

theorem firstLaw (u q a b : Rat) (hb : 1 + b ≠ 0) :
    advance u q a b - u + work u (advance u q a b) a b = q := by
  have h : advance u q a b * (1+b) = (1-a)*u + q := Rat.div_mul_cancel hb
  unfold work
  grind

theorem positiveEnergy (u q a b : Rat) (hu : 0 < u) (hq : 0 ≤ q)
    (ha : 0 < 1 - a) (hb : 0 < 1 + b) : 0 < advance u q a b := by
  have h : advance u q a b * (1+b) = (1-a)*u + q := Rat.div_mul_cancel (by grind)
  have ht := Rat.mul_pos ha hu
  apply Classical.byContradiction
  intro hn
  have hz := Rat.mul_nonneg (show 0 ≤ -advance u q a b by grind) (show 0 ≤ 1+b by grind)
  grind

theorem reverseUnheated (u a b : Rat) (hb : 1 + b ≠ 0) (ha : 1 - a ≠ 0) :
    advance (advance u 0 a b) 0 (-b) (-a) = u := by
  have h := firstLaw u 0 a b hb
  have h' := firstLaw (advance u 0 a b) 0 (-b) (-a) (by grind)
  unfold work at *
  grind

-- One edge of the grid. x is the normalized burn coordinate at its end.
structure Edge where
  a : Rat
  b : Rat
  x : Rat

structure State where
  energy : Rat
  gross : Rat
  burned : Rat

def step (heat : Rat) (s : State) (e : Edge) : State :=
  let u := advance s.energy (heat * (smooth e.x - s.burned)) e.a e.b
  ⟨u, s.gross + work s.energy u e.a e.b, smooth e.x⟩

def balance (heat : Rat) (s : State) := s.energy + s.gross - heat * s.burned

theorem stepBalance (heat : Rat) (s : State) (e : Edge) (h : 1 + e.b ≠ 0) :
    balance heat (step heat s e) = balance heat s := by
  have law := firstLaw s.energy (heat * (smooth e.x - s.burned)) e.a e.b h
  simp only [balance, step]
  grind

theorem gridBalance (heat : Rat) (s : State) (grid : List Edge)
    (h : ∀ e ∈ grid, 1 + e.b ≠ 0) :
    balance heat (grid.foldl (step heat) s) = balance heat s := by
  induction grid generalizing s with
  | nil => rfl
  | cons e es ih =>
    simp only [List.foldl_cons]
    rw [ih _ (by intro f hf; exact h f (by simp [hf])), stepBalance heat s e (h e (by simp))]

def brake (gross v pmep fmep : Rat) := gross - pmep*v - fmep*v
def power (w n rpm : Rat) := w*n*(rpm / 120)
def torque (w n pi : Rat) := w*n / (4*pi)

theorem lossBudget (gross v pmep fmep : Rat) :
    gross - brake gross v pmep fmep = (pmep + fmep)*v := by
  unfold brake
  grind

theorem shaft (w n rpm pi : Rat) (h : 4*pi ≠ 0) :
    torque w n pi * (2*pi*rpm / 60) = power w n rpm := by
  have h' := Rat.div_mul_cancel (a := w*n) h
  unfold torque power
  grind

end Cycle
