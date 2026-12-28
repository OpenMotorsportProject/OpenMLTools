import Std

/- Rational algebra for profiles.py and profiles.rs. Inputs in crank degrees
   and inches. The simulator's shape and chosen ramp length are assumptions. -/
namespace Profiles

def start (a advance delta ramp : Rat) := a - advance - delta / 2 - ramp
def finish (b advance delta ramp : Rat) := b - advance + delta / 2 + ramp

theorem durationSweep (a b advance delta ramp : Rat) :
    finish b advance delta ramp - start a advance delta ramp =
      b - a + delta + 2 * ramp := by
  unfold start finish
  grind

theorem phaseSweep (a b advance delta ramp : Rat) :
    (finish b advance delta ramp + start a advance delta ramp) / 2 =
      (a + b) / 2 - advance := by
  unfold start finish
  grind

/-- EVC less IVO, signed. A negative result is a gap. -/
theorem overlapSweep (ivo evc intakeAdvance exhaustAdvance delta ramp : Rat) :
    finish evc exhaustAdvance delta ramp - start ivo intakeAdvance delta ramp =
      evc - ivo + intakeAdvance - exhaustAdvance + delta + 2 * ramp := by
  unfold start finish
  grind

/-- Use after the rocker takes up the lash. The constructors require
    0.006 < threshold < scaled and a positive scale. -/
def threshold (rocker lash : Rat) := (1/20) * rocker - lash
def scaled (lobe rocker lash scale : Rat) := (lobe * rocker - lash) * scale

theorem valveDifference (lobe rocker lash : Rat) :
    scaled lobe rocker lash 1 - threshold rocker lash = (lobe - 1/20) * rocker := by
  unfold threshold scaled
  grind

theorem scaleDifference (lobe rocker lash k h : Rat) :
    scaled lobe rocker lash k - scaled lobe rocker lash h =
      scaled lobe rocker lash (k - h) := by
  unfold scaled
  grind

def linear (a b t : Rat) := a + t * (b - a)

/-- m and n are signed endpoint slopes multiplied by segment width. -/
def curve (a b m n t : Rat) :=
  linear a b (t*t*(3-2*t)) + t*(1-t)*((1-t)*m - t*n)

theorem commonAnchors (a b m n : Rat) :
    curve a b m n 0 = a ∧ curve a b m n 1 = b ∧
    linear a b 0 = a ∧ linear a b 1 = b := by
  unfold curve linear
  grind

/-- This equality allows the floating implementations to evaluate from
    the nearer endpoint, including very close to the seat. -/
theorem reverseSegment (a b m n t : Rat) :
    curve a b m n t = curve b a (-n) (-m) (1-t) ∧
    linear a b t = linear b a (1-t) := by
  unfold curve linear
  grind

theorem flatQuarter (a b : Rat) (different : a ≠ b) :
    curve a b 0 0 (1/4) ≠ linear a b (1/4) := by
  unfold curve linear
  grind

/-- On either branch, divide the signed slope by the signed secant.
    This theorem uses their magnitudes. -/
theorem slopeBound (smaller secant : Rat) (hs : 0 ≤ smaller)
    (hle : smaller ≤ secant) (hp : 0 < secant) :
    0 ≤ smaller / secant ∧ smaller / secant ≤ 1 := by
  have eq := Rat.div_mul_cancel (a := smaller) (b := secant) (by grind)
  constructor
  · apply Rat.le_of_mul_le_mul_right _ hp
    rw [eq]
    grind
  · apply Rat.le_of_mul_le_mul_right _ hp
    rw [eq]
    grind

theorem normalized (a b α β t : Rat) :
    curve a b ((b-a)*α) ((b-a)*β) t = linear a b (curve 0 1 α β t) := by
  unfold curve linear
  grind

/-- Mixed quadratic in the divided difference of the normalized cubic. -/
private def weight (α β u v : Rat) :=
  α*((1-u)*(1-v)) + (3-α-β)*(u*(1-v) + (1-u)*v) + β*(u*v)

private theorem weightNonneg (α β u v : Rat)
    (hα : 0 ≤ α) (hβ : 0 ≤ β) (h : α + β ≤ 3)
    (hu : 0 ≤ u) (hu' : u ≤ 1) (hv : 0 ≤ v) (hv' : v ≤ 1) :
    0 ≤ weight α β u v := by
  have su : 0 ≤ 1-u := by grind
  have sv : 0 ≤ 1-v := by grind
  have mid : 0 ≤ 3-α-β := by grind
  exact Rat.add_nonneg (Rat.add_nonneg
    (Rat.mul_nonneg hα (Rat.mul_nonneg su sv))
    (Rat.mul_nonneg mid (Rat.add_nonneg (Rat.mul_nonneg hu sv) (Rat.mul_nonneg su hv))))
    (Rat.mul_nonneg hβ (Rat.mul_nonneg hu hv))

private theorem dividedDifference (α β u v : Rat) :
    3 * (curve 0 1 α β v - curve 0 1 α β u) =
      (v-u) * (weight α β u u + weight α β u v + weight α β v v) := by
  unfold curve linear weight
  grind

theorem unitMonotone (α β u v : Rat)
    (hα : 0 ≤ α) (hα' : α ≤ 1) (hβ : 0 ≤ β) (hβ' : β ≤ 1)
    (hu : 0 ≤ u) (huv : u ≤ v) (hv : v ≤ 1) :
    curve 0 1 α β u ≤ curve 0 1 α β v := by
  have h : α + β ≤ 3 := by grind
  have hu' : u ≤ 1 := by grind
  have hv' : 0 ≤ v := by grind
  have h1 := weightNonneg α β u u hα hβ h hu hu' hu hu'
  have h2 := weightNonneg α β u v hα hβ h hu hu' hv' hv
  have h3 := weightNonneg α β v v hα hβ h hv' hv hv' hv
  have nonneg := Rat.mul_nonneg (by grind : 0 ≤ v-u)
    (Rat.add_nonneg (Rat.add_nonneg h1 h2) h3)
  rw [← dividedDifference] at nonneg
  grind

theorem noOvershoot (a b α β t : Rat)
    (hα : 0 ≤ α) (hα' : α ≤ 1) (hβ : 0 ≤ β) (hβ' : β ≤ 1)
    (h0 : 0 ≤ t) (h1 : t ≤ 1) :
    let y := curve a b ((b-a)*α) ((b-a)*β) t
    (a ≤ y ∧ y ≤ b) ∨ (b ≤ y ∧ y ≤ a) := by
  have low := unitMonotone α β 0 t hα hα' hβ hβ' (by decide) h0 h1
  have high := unitMonotone α β t 1 hα hα' hβ hβ' h0 h1 (by decide)
  obtain ⟨first, last, _⟩ := commonAnchors 0 1 α β
  rw [first] at low
  rw [last] at high
  dsimp only
  rw [normalized]
  unfold linear
  by_cases hab : a ≤ b
  · have h : 0 ≤ b-a := by grind
    have hl := Rat.mul_nonneg low h
    have hh := Rat.mul_le_mul_of_nonneg_right high h
    grind
  · have h : 0 ≤ a-b := by grind
    have hl := Rat.mul_nonneg low h
    have hh := Rat.mul_le_mul_of_nonneg_right high h
    grind

/-- One valve. Circumference is an input so no rational approximation
    to π is built into the conversion from square inches to square metres. -/
def area (circumference lift cd : Rat) :=
  circumference * lift * cd * ((127 / 5000 : Rat)^2)

theorem seatClosed (c cd : Rat) : area c 0 cd = 0 := by
  unfold area
  grind

theorem diameterScale (c lift cd k : Rat) :
    area (k*c) lift cd = k * area c lift cd := by
  unfold area
  grind

theorem coefficientBlend (c lift a b t : Rat) :
    area c lift (linear a b t) = linear (area c lift a) (area c lift b) t := by
  unfold area linear
  grind

end Profiles
