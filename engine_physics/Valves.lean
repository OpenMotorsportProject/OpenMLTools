import Std

/- Exact algebra for valves.py. Angles are crank degrees except the cam separation.
   The reference area and velocity are supplied in consistent units. -/
namespace Valves

def grossLift (lobe rocker : Rat) := lobe * rocker
def netLift (lobe rocker lash : Rat) := max (grossLift lobe rocker - lash) 0

theorem lashTakenUp (l r h : Rat) (ok : h ≤ grossLift l r) :
    netLift l r h + h = l * r := by
  unfold netLift grossLift
  unfold grossLift at ok
  grind

theorem lashCloses (l r h : Rat) (ok : grossLift l r ≤ h) :
    netLift l r h = 0 := by
  unfold netLift
  grind

/-- Signed offsets BTDC, ABDC, BBDC, ATDC respectively. -/
structure Events where
  ivo : Rat
  ivc : Rat
  evo : Rat
  evc : Rat

/-- Unwrapped crank coordinates. Exhaust/intake TDC is 360 degrees. -/
def cycle (e : Events) : Events :=
  ⟨360 - e.ivo, 540 + e.ivc, 180 - e.evo, 360 + e.evc⟩

def offsets (a : Events) : Events :=
  ⟨360 - a.ivo, a.ivc - 540, 180 - a.evo, a.evc - 360⟩

theorem cycleRoundTrip (e : Events) : offsets (cycle e) = e := by
  cases e
  simp [cycle, offsets]
  grind

def intakeDuration (e : Events) := 180 + e.ivo + e.ivc
def exhaustDuration (e : Events) := 180 + e.evo + e.evc
def overlap (e : Events) := e.ivo + e.evc
def intakeCenter (e : Events) := (180 + e.ivc - e.ivo) / 2
def exhaustCenter (e : Events) := (180 + e.evo - e.evc) / 2
def separation (e : Events) := (intakeCenter e + exhaustCenter e) / 2

theorem windowLengths (e : Events) :
    (cycle e).ivc - (cycle e).ivo = intakeDuration e ∧
    (cycle e).evc - (cycle e).evo = exhaustDuration e ∧
    (cycle e).evc - (cycle e).ivo = overlap e := by
  simp [cycle, intakeDuration, exhaustDuration, overlap]
  grind

theorem windowMidpoints (e : Events) :
    ((cycle e).ivo + (cycle e).ivc) / 2 - 360 = intakeCenter e ∧
    360 - ((cycle e).evo + (cycle e).evc) / 2 = exhaustCenter e := by
  simp [cycle, intakeCenter, exhaustCenter]
  grind

theorem durationSeparation (e : Events) :
    (intakeDuration e + exhaustDuration e) / 2 - 2 * separation e = overlap e := by
  unfold intakeDuration exhaustDuration separation intakeCenter exhaustCenter overlap
  grind

/-- One valve. Supply the circumference as an input to avoid approximating π. -/
def idealFlow (circumference lift speed : Rat) := circumference * lift * speed
def flow (cd ideal : Rat) := cd * ideal
def coefficient (q ideal : Rat) := q / ideal

theorem benchRoundTrip (cd ideal : Rat) (ok : ideal ≠ 0) :
    coefficient (flow cd ideal) ideal = cd :=
  Rat.mul_div_cancel ok

theorem benchReconstruction (q ideal : Rat) (ok : ideal ≠ 0) :
    flow (coefficient q ideal) ideal = q :=
  Rat.div_mul_cancel ok

/-- Conditional on the incompressible head equation and a fixed coefficient. -/
theorem pressureScaling (density speed dp k c l cd : Rat)
    (head : density * speed^2 = 2 * dp) :
    density * (k * speed)^2 = 2 * (k^2 * dp) ∧
    flow cd (idealFlow c l (k * speed)) = k * flow cd (idealFlow c l speed) := by
  unfold flow idealFlow
  grind

def blend (a b t : Rat) := a + t * (b - a)

theorem blendEndpoints (a b : Rat) : blend a b 0 = a ∧ blend a b 1 = b := by
  unfold blend
  grind

theorem blendBounds (a b t : Rat) (hab : a ≤ b) (h0 : 0 ≤ t) (h1 : t ≤ 1) :
    a ≤ blend a b t ∧ blend a b t ≤ b := by
  have h : 0 ≤ b-a := by grind
  have hl := Rat.mul_nonneg h0 h
  have hu := Rat.mul_le_mul_of_nonneg_right h1 h
  unfold blend
  grind

private theorem quotientUpper (q d x : Rat) (hd : 0 < d) :
    q / d ≤ x ↔ q ≤ x * d := by
  have eq := Rat.div_mul_cancel (a := q) (b := d) (by grind)
  constructor
  · intro h
    have hu := Rat.mul_le_mul_of_nonneg_right h (by grind : 0 ≤ d)
    exact eq ▸ hu
  · intro h
    apply Rat.le_of_mul_le_mul_right _ hd
    rw [eq]
    exact h

private theorem quotientLower (q d x : Rat) (hd : 0 < d) :
    x ≤ q / d ↔ x * d ≤ q := by
  have eq := Rat.div_mul_cancel (a := q) (b := d) (by grind)
  constructor
  · intro h
    have hu := Rat.mul_le_mul_of_nonneg_right h (by grind : 0 ≤ d)
    exact eq ▸ hu
  · intro h
    apply Rat.le_of_mul_le_mul_right _ hd
    rw [eq]
    exact h

/-- With f = Q / curtain area, a rounded CD interval becomes a speed interval. -/
theorem coefficientInterval (f u lo hi : Rat) (hu : 0 < u) (hl : 0 < lo) (hh : 0 < hi) :
    (lo ≤ coefficient f u ∧ coefficient f u ≤ hi) ↔ (f / hi ≤ u ∧ u ≤ f / lo) := by
  unfold coefficient
  rw [quotientLower f u lo hu, quotientUpper f u hi hu, quotientUpper f hi u hh,
      quotientLower f lo u hl, Rat.mul_comm u hi, Rat.mul_comm u lo, and_comm]

end Valves
