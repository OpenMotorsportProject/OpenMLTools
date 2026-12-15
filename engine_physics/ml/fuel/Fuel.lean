import Std

/- Reported shares, brake-specific fuel consumption, load interpolation
   and a single output weight in a frozen neural feature map. -/
namespace Fuel

def share (a b c : Rat) := (a + b + c) / 10

-- One-decimal percentage points in Table 4, encoded in tenths.
theorem firstThreeBins :
    share 339 348 183 - share 331 322 157 = 6 := by
  decide +kernel

-- 33.1% ± 0.05 pp means 661/2000 ≤ k/115 ≤ 663/2000.
-- No integer number of equally weighted observations meets those bounds.
theorem countMismatch (k : Nat) :
    2000*k < 661*115 ∨ 663*115 < 2000*k := by
  omega

-- If each displayed bin is within half a tenth, their total is within 0.15 pp.
theorem binRounding (a b c x y z : Rat)
    (ha : -1 ≤ 2*(a-x) ∧ 2*(a-x) ≤ 1)
    (hb : -1 ≤ 2*(b-y) ∧ 2*(b-y) ≤ 1)
    (hc : -1 ≤ 2*(c-z) ∧ 2*(c-z) ≤ 1) :
    -3 ≤ 20 * (share a b c - share x y z) ∧
    20 * (share a b c - share x y z) ≤ 3 := by
  unfold share
  grind

-- p stands for a chosen approximation of π. RPM is per minute,
-- torque is N·m, power is kW, and flow is g/s.
def power (p n t : Rat) := t * (2*p*n / 60) / 1000
def bsfc (p n t q : Rat) := 3600*q / power p n t

theorem fuelBalance (p n t q : Rat) (h : power p n t ≠ 0) :
    bsfc p n t q * power p n t = 3600*q :=
  Rat.div_mul_cancel h

def mix (w a b : Rat) := a + w*(b-a)

theorem powerMix (p n w a b : Rat) :
    power p n (mix w a b) = mix w (power p n a) (power p n b) := by
  unfold power mix
  grind

-- At fixed speed, a model linear in torque for fuel rate is a
-- power-weighted blend of the two endpoint BSFC values.
theorem weightedSpecific (p n w a b qa qb : Rat)
    (ha : power p n a ≠ 0) (hb : power p n b ≠ 0)
    (hm : power p n (mix w a b) ≠ 0) :
    bsfc p n (mix w a b) (mix w qa qb) * power p n (mix w a b) =
      mix w (bsfc p n a qa * power p n a) (bsfc p n b qb * power p n b) := by
  rw [fuelBalance _ _ _ _ hm, fuelBalance _ _ _ _ ha, fuelBalance _ _ _ _ hb]
  unfold mix
  grind

-- A line in torque is recovered exactly at the omitted torque.
theorem affineFlow (s c w a b : Rat) :
    mix w (s*a+c) (s*b+c) = s*mix w a b + c := by
  unfold mix
  grind

-- For each (residual, frozen feature) pair, adding d to the feature's
-- coefficient changes the residual by d*h. Other coefficients stay fixed.
abbrev Rows := List (Rat × Rat)

def error : Rows → Rat → Rat
  | [], _ => 0
  | (e,h) :: xs, d => (e+d*h)*(e+d*h) + error xs d

def slope : Rows → Rat
  | [] => 0
  | (e,h) :: xs => e*h + slope xs

def square : Rows → Rat
  | [] => 0
  | (_,h) :: xs => h*h + square xs

def loss (xs : Rows) (b d : Rat) := error xs d + (b+d)*(b+d)/10

private theorem correction (xs : Rows) (d : Rat) :
    error xs d - error xs 0 = 2*d*slope xs + d*d*square xs := by
  induction xs with
  | nil => simp only [error, slope, square]; grind
  | cons x xs ih =>
    obtain ⟨e,h⟩ := x
    simp only [error, slope, square]
    grind

theorem headUpdate (xs : Rows) (b d : Rat) :
    loss xs b d - loss xs b 0 =
      2*d*(slope xs+b/10) + d*d*(square xs+1/10) := by
  have hx := correction xs d
  unfold loss
  grind

private theorem sqNN (x : Rat) : 0 ≤ x*x := by
  by_cases h : 0 ≤ x
  · exact Rat.mul_nonneg h h
  · have h' : 0 ≤ -x := by grind
    have h'' := Rat.mul_nonneg h' h'
    grind

theorem zeroSlopeMinimum (xs : Rows) (b d : Rat) (stationary : slope xs+b/10 = 0) :
    loss xs b 0 ≤ loss xs b d := by
  have hs : ∀ ys : Rows, 0 ≤ square ys := by
    intro ys
    induction ys with
    | nil => simp [square]
    | cons x ys ih =>
      obtain ⟨e,h⟩ := x
      exact Rat.add_nonneg (sqNN h) ih
  have h := headUpdate xs b d
  have h2 : 0 ≤ square xs+1/10 := Rat.add_nonneg (hs xs) (by decide +kernel)
  have h3 := Rat.mul_nonneg (sqNN d) h2
  rw [stationary] at h
  grind

end Fuel
