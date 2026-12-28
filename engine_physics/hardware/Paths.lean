import Std

/- Isothermal paths. Absolute pressure, SI volume, h = Δt conductance R T.
   stored = p_old V_old. The denominator uses the new volume. -/
namespace Paths

def clearance (swept compression : Rat) := swept / (compression - 1)
def pipe (pi diameter length : Rat) := pi * diameter * diameter * length / 4
def frustum (lo mid hi length : Rat) := (lo + mid + hi) * length / 3
def flux (h left right : Rat) := h * (left - right)
def pressure (stored hL pL hR pR volume : Rat) :=
  (stored + hL * pL + hR * pR) / (volume + hL + hR)
def work (p v0 v1 : Rat) := p * (v1 - v0)

theorem clearanceIdentity (swept compression : Rat) (hc : 1 < compression) :
    swept + clearance swept compression = compression * clearance swept compression := by
  have h := Rat.div_mul_cancel (a := swept) (b := compression - 1) (by grind)
  unfold clearance
  grind

theorem clearancePositive (swept compression : Rat)
    (hs : 0 < swept) (hc : 1 < compression) : 0 < clearance swept compression := by
  apply Rat.lt_of_mul_lt_mul_right _ (by grind : 0 ≤ compression - 1)
  unfold clearance
  rw [Rat.div_mul_cancel (by grind)]
  grind

theorem diameterScaling (pi diameter length k : Rat) :
    pipe pi (k * diameter) length = k^2 * pipe pi diameter length := by
  unfold pipe
  grind

theorem pipePositive (pi diameter length : Rat)
    (hp : 0 < pi) (hd : 0 < diameter) (hl : 0 < length) :
    0 < pipe pi diameter length := by
  have h := Rat.mul_pos (Rat.mul_pos (Rat.mul_pos hp hd) hd) hl
  unfold pipe
  grind

/-- lo and hi are end areas and mid is their geometric mean. -/
theorem uniformFrustum (area length : Rat) :
    frustum area area area length = area * length := by
  unfold frustum
  grind

theorem frustumBounds (lo mid hi length : Rat)
    (h1 : lo ≤ mid) (h2 : mid ≤ hi) (hl : 0 ≤ length) :
    lo * length ≤ frustum lo mid hi length ∧
    frustum lo mid hi length ≤ hi * length := by
  have a := Rat.mul_le_mul_of_nonneg_right h1 hl
  have b := Rat.mul_le_mul_of_nonneg_right h2 hl
  unfold frustum
  grind

theorem fluxReversal (h left right : Rat) :
    flux h left right + flux h right left = 0 := by
  unfold flux
  grind

theorem fluxDirection (h left right : Rat) (hh : 0 ≤ h) (hp : right ≤ left) :
    0 ≤ flux h left right :=
  Rat.mul_nonneg hh (by grind)

theorem closedOrEqual (h left right : Rat) : flux 0 left right = 0 ∧ flux h left left = 0 := by
  unfold flux
  grind

theorem denominatorPositive (volume hL hR : Rat)
    (hv : 0 < volume) (hl : 0 ≤ hL) (hr : 0 ≤ hR) : 0 < volume + hL + hR := by
  grind

private theorem pressureEquation (stored hL pL hR pR volume : Rat)
    (hd : 0 < volume + hL + hR) :
    pressure stored hL pL hR pR volume * (volume + hL + hR) =
      stored + hL * pL + hR * pR :=
  Rat.div_mul_cancel (by grind)

theorem pressurePositive (stored hL pL hR pR volume : Rat)
    (hv : 0 < volume) (hl : 0 ≤ hL) (hr : 0 ≤ hR)
    (hs : 0 < stored) (hpl : 0 ≤ pL) (hpr : 0 ≤ pR) :
    0 < pressure stored hL pL hR pR volume := by
  have hd := denominatorPositive volume hL hR hv hl hr
  apply Rat.lt_of_mul_lt_mul_right _ (by grind : 0 ≤ volume + hL + hR)
  rw [pressureEquation stored hL pL hR pR volume hd]
  have a := Rat.mul_nonneg hl hpl
  have b := Rat.mul_nonneg hr hpr
  grind

/-- Bound stored / V_new, which can differ from p_old when the piston moves. -/
theorem pressureBounds (stored hL pL hR pR volume lo hi : Rat)
    (hv : 0 < volume) (hl : 0 ≤ hL) (hr : 0 ≤ hR)
    (hs1 : lo * volume ≤ stored) (hs2 : stored ≤ hi * volume)
    (hl1 : lo ≤ pL) (hl2 : pL ≤ hi) (hr1 : lo ≤ pR) (hr2 : pR ≤ hi) :
    lo ≤ pressure stored hL pL hR pR volume ∧
    pressure stored hL pL hR pR volume ≤ hi := by
  have hd := denominatorPositive volume hL hR hv hl hr
  have eq := pressureEquation stored hL pL hR pR volume hd
  constructor
  · apply Rat.le_of_mul_le_mul_right _ hd
    rw [eq]
    have a := Rat.mul_le_mul_of_nonneg_left hl1 hl
    have b := Rat.mul_le_mul_of_nonneg_left hr1 hr
    grind
  · apply Rat.le_of_mul_le_mul_right _ hd
    rw [eq]
    have a := Rat.mul_le_mul_of_nonneg_left hl2 hl
    have b := Rat.mul_le_mul_of_nonneg_left hr2 hr
    grind

theorem equalPressure (p volume hL hR : Rat)
    (hv : 0 < volume) (hl : 0 ≤ hL) (hr : 0 ≤ hR) :
    pressure (p * volume) hL p hR p volume = p := by
  have h := pressureBounds (p * volume) hL p hR p volume p p hv hl hr
    (by grind) (by grind) (by grind) (by grind) (by grind) (by grind)
  grind

/-- Signed flux is positive from left to right. The face pressures all
    belong to the new time level, including those at the adjacent cells. -/
theorem implicitBalance (stored hL pL hR pR volume p : Rat)
    (hd : 0 < volume + hL + hR)
    (solved : p = pressure stored hL pL hR pR volume) :
    p * volume = stored + flux hL pL p - flux hR p pR := by
  have eq := pressureEquation stored hL pL hR pR volume hd
  rw [← solved] at eq
  unfold flux
  grind

structure Cell where
  stored : Rat
  volume : Rat
  p : Rat

def solved (c : Cell) (hL pL hR pR : Rat) :=
  0 < c.volume + hL + hR ∧ c.p = pressure c.stored hL pL hR pR c.volume

private theorem balance (c : Cell) (hL pL hR pR : Rat) (s : solved c hL pL hR pR) :
    c.p * c.volume = c.stored + flux hL pL c.p - flux hR c.p pR :=
  implicitBalance _ _ _ _ _ _ _ s.1 s.2

/-- Runner, cylinder, primary and collector, in that order. The three
    shared interface terms cancel even when their flow reverses. -/
theorem pathBalance (a b c d : Cell) (h0 h1 h2 h3 h4 pin pout : Rat)
    (ha : solved a h0 pin h1 b.p) (hb : solved b h1 a.p h2 c.p)
    (hc : solved c h2 b.p h3 d.p) (hd : solved d h3 c.p h4 pout) :
    a.p * a.volume + b.p * b.volume + c.p * c.volume + d.p * d.volume =
      a.stored + b.stored + c.stored + d.stored + flux h0 pin a.p - flux h4 d.p pout := by
  rw [balance a _ _ _ _ ha, balance b _ _ _ _ hb,
      balance c _ _ _ _ hc, balance d _ _ _ _ hd]
  grind

/-- With one common positive R T, convert the path inventory and both
    boundary transfers from pressure times volume to kilograms. -/
theorem massConservation (a b c d : Cell) (h0 h1 h2 h3 h4 pin pout rt : Rat)
    (ha : solved a h0 pin h1 b.p) (hb : solved b h1 a.p h2 c.p)
    (hc : solved c h2 b.p h3 d.p) (hd : solved d h3 c.p h4 pout)
    (hrt : 0 < rt) :
    (a.p * a.volume + b.p * b.volume + c.p * c.volume + d.p * d.volume) / rt =
      (a.stored + b.stored + c.stored + d.stored) / rt +
      flux h0 pin a.p / rt - flux h4 d.p pout / rt := by
  rw [pathBalance _ _ _ _ _ _ _ _ _ _ _ ha hb hc hd]
  generalize a.stored + b.stored + c.stored + d.stored = old
  generalize flux h0 pin a.p = fin
  generalize flux h4 d.p pout = fout
  have nz : rt ≠ 0 := by grind
  have a1 := Rat.div_mul_cancel (a := old) nz
  have a2 := Rat.div_mul_cancel (a := fin) nz
  have a3 := Rat.div_mul_cancel (a := fout) nz
  have a4 := Rat.div_mul_cancel (a := old + fin - fout) nz
  have eq : (old + fin - fout) / rt * rt = (old / rt + fin / rt - fout / rt) * rt := by
    grind
  rw [← Rat.mul_div_cancel (a := (old + fin - fout) / rt) nz, eq, Rat.mul_div_cancel nz]

theorem workReversal (p v0 v1 : Rat) : work p v0 v1 = -work p v1 v0 := by
  unfold work
  grind

theorem workSplit (p v0 v1 v2 : Rat) :
    work p v0 v1 + work p v1 v2 = work p v0 v2 := by
  unfold work
  grind


private theorem reductionBound (h diagonal : Rat)
    (hh : 0 ≤ h) (hd : h < diagonal) : h*h / diagonal ≤ h := by
  apply Rat.le_of_mul_le_mul_right _ (by grind : 0 < diagonal)
  rw [Rat.div_mul_cancel (by grind)]
  exact Rat.mul_le_mul_of_nonneg_left (by grind) hh

/-- The denominators in the elimination order of paths.step are positive.
    Closed valves with either internal conductance zero are included. -/
theorem pivotsPositive (vr vc vp vx h0 h1 h2 h3 h4 r x y : Rat)
    (hr : 0 < vr) (hc : 0 < vc) (hp : 0 < vp) (hx : 0 < vx)
    (h0' : 0 ≤ h0) (h1' : 0 ≤ h1) (h2' : 0 ≤ h2) (h3' : 0 ≤ h3) (h4' : 0 ≤ h4)
    (er : r = vr + h0 + h1) (ex : x = vx + h3 + h4)
    (ey : y = vp + h2 + h3 - h3*h3/x) :
    0 < r ∧ 0 < x ∧ 0 < y ∧ 0 < vc + h1 + h2 - h1*h1/r - h2*h2/y := by
  have d1 := reductionBound h1 r h1' (by grind)
  have d3 := reductionBound h3 x h3' (by grind)
  have d2 := reductionBound h2 y h2' (by grind)
  grind

private theorem restoreLink (h pivot rhs p : Rat) :
    h*rhs/pivot + p*(h*h/pivot) = h*((rhs + h*p)/pivot) := by
  simp only [Rat.div_def]
  grind

private theorem solveEquation (p rhs diagonal : Rat) (hd : 0 < diagonal)
    (eq : p * diagonal = rhs) : p = rhs / diagonal := by
  rw [←eq, Rat.mul_div_cancel (by grind)]

/-- Exact back substitution into the four original pressure equations.
    r and x are the runner and collector diagonals. y is the reduced
    primary diagonal. rin, xout and yout are their known numerators. -/
theorem stepSolves (a b c d : Cell) (h0 h1 h2 h3 h4 pin pout r x y rin xout yout : Rat)
    (ha : 0 < a.volume) (hb : 0 < b.volume) (hc : 0 < c.volume) (hd : 0 < d.volume)
    (h0' : 0 ≤ h0) (h1' : 0 ≤ h1) (h2' : 0 ≤ h2) (h3' : 0 ≤ h3) (h4' : 0 ≤ h4)
    (er : r = a.volume + h0 + h1) (ex : x = d.volume + h3 + h4)
    (ey : y = c.volume + h2 + h3 - h3*h3/x)
    (ei : rin = a.stored + h0 * pin) (eo : xout = d.stored + h4 * pout)
    (et : yout = c.stored + h3*xout/x)
    (pc : b.p = (b.stored + h1*rin/r + h2*yout/y) /
      (b.volume + h1 + h2 - h1*h1/r - h2*h2/y))
    (pp : c.p = (yout + h2*b.p)/y)
    (pr : a.p = (rin + h1*b.p)/r)
    (px : d.p = (xout + h3*c.p)/x) :
    solved a h0 pin h1 b.p ∧ solved b h1 a.p h2 c.p ∧
    solved c h2 b.p h3 d.p ∧ solved d h3 c.p h4 pout := by
  obtain ⟨hr, hx, hy, hz⟩ := pivotsPositive _ _ _ _ _ _ _ _ _ _ _ _ ha hb hc hd
    h0' h1' h2' h3' h4' er ex ey
  have diagB := denominatorPositive b.volume h1 h2 hb h1' h2'
  have diagC := denominatorPositive c.volume h2 h3 hc h2' h3'
  refine ⟨⟨by rw [←er]; exact hr, ?_⟩, ⟨diagB, ?_⟩, ⟨diagC, ?_⟩, ⟨by rw [←ex]; exact hx, ?_⟩⟩
  · unfold pressure
    rw [←er, ←ei, pr]
  · unfold pressure
    apply solveEquation _ _ _ diagB
    have reduced : b.p * (b.volume + h1 + h2 - h1*h1/r - h2*h2/y) =
        b.stored + h1*rin/r + h2*yout/y := by
      rw [pc, Rat.div_mul_cancel (by grind)]
    have left := restoreLink h1 r rin b.p
    have right := restoreLink h2 y yout b.p
    rw [←pr] at left
    rw [←pp] at right
    grind
  · unfold pressure
    apply solveEquation _ _ _ diagC
    have reduced : c.p * y = yout + h2*b.p := by
      rw [pp, Rat.div_mul_cancel (by grind)]
    have right := restoreLink h3 x xout c.p
    rw [←px] at right
    rw [ey] at reduced
    grind
  · unfold pressure
    rw [←ex, px, eo]
    congr 1
    grind

end Paths
