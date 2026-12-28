import Std

/- Rational checks for run.py and the two-example specialization of model.fit.
   Geometry, kernel values, observations and weights are parameters. -/
namespace Burn

-- a = V₀ / (γ−1) − ΔV/2, b = V₁ / (γ−1) + ΔV/2
def advance (p q a b : Rat) := (a * p + q) / b
def blend (x y w : Rat) := (1-w)*x + w*y

theorem stepLaw (p q v₀ v₁ d : Rat) (h : v₁ + d ≠ 0) :
    let next := advance p q (v₀-d) (v₁+d)
    v₁ * next - v₀ * p + d * (p + next) = q := by
  have eq := Rat.div_mul_cancel (a := (v₀-d)*p + q) h
  unfold advance
  grind

-- A shared linear readout commutes with pressure integration.
theorem blendStep (p r q s a b w : Rat) (h : b ≠ 0) :
    advance (blend p r w) (blend q s w) a b =
    blend (advance p q a b) (advance r s a b) w := by
  have h₁ := Rat.div_mul_cancel (a := a*p + q) h
  have h₂ := Rat.div_mul_cancel (a := a*r + s) h
  have h₃ := Rat.div_mul_cancel (a := a*blend p r w + blend q s w) h
  unfold blend at *
  unfold advance
  grind

structure Step where
  a : Rat
  b : Rat
  q : Rat
  s : Rat

theorem blendTrace (p r w : Rat) (grid : List Step)
    (h : ∀ e ∈ grid, e.b ≠ 0) :
    grid.foldl (fun u e => advance u (blend e.q e.s w) e.a e.b) (blend p r w) =
    blend (grid.foldl (fun u e => advance u e.q e.a e.b) p)
          (grid.foldl (fun u e => advance u e.s e.a e.b) r) w := by
  induction grid generalizing p r with
  | nil => rfl
  | cons e es ih =>
    simp only [List.foldl_cons]
    rw [blendStep _ _ _ _ _ _ _ (h e (by simp))]
    exact ih _ _ (by intro x hx; exact h x (by simp [hx]))

def rescale (q heat total : Rat) := q * heat / total

theorem heatBudget (q s heat : Rat) (h : q + s ≠ 0) :
    rescale q heat (q+s) + rescale s heat (q+s) = heat := by
  have h₁ := Rat.div_mul_cancel (a := q*heat) h
  have h₂ := Rat.div_mul_cancel (a := s*heat) h
  unfold rescale
  grind

def crossing (t x y : Rat) := t + 10 * (1/2-x) / (y-x)

theorem halfRelease (t x y : Rat) (h : x < y) :
    blend x y ((crossing t x y - t)/10) = 1/2 := by
  have h₁ := Rat.div_mul_cancel (a := 10 * (1/2-x)) (show y-x ≠ 0 by grind)
  have h₂ := Rat.div_mul_cancel (a := crossing t x y - t) (show (10 : Rat) ≠ 0 by decide)
  unfold blend crossing at *
  grind

def pool (a b : Rat) := (a+b)/2
def cost (a b x y : Rat) := (x-a)*(x-a) + (y-b)*(y-b)

private theorem square (a : Rat) : 0 ≤ a*a := by
  by_cases h : 0 ≤ a
  · exact Rat.mul_nonneg h h
  · have hn : 0 ≤ -a := by grind
    have h' := Rat.mul_nonneg hn hn
    grind

-- One violated equal-weight pair, before clipping to [0,1].
theorem poolBest (a b x y : Rat) (bad : b ≤ a) (ordered : x ≤ y) :
    cost a b (pool a b) (pool a b) ≤ cost a b x y := by
  have h := Rat.mul_nonneg (show 0 ≤ a-b by grind) (show 0 ≤ y-x by grind)
  have hx := square (x-pool a b)
  have hy := square (y-pool a b)
  unfold cost pool at *
  grind

-- For two training inputs, diagonal kernel 1 and cross-kernel rho, the
-- mean-centered GP weights are c and −c. lambda is the ridge correction.
def weight (x y rho lam : Rat) := (x - pool x y) / (1+lam-rho)
def prediction (x y rho lam k₀ k₁ : Rat) :=
  pool x y + (k₀ - k₁) * weight x y rho lam

theorem centeredSystem (x y rho lam : Rat) (h : rho ≤ 1) (hr : 0 < lam) :
    let c := weight x y rho lam
    (1+lam)*c + rho*(-c) = x - pool x y ∧
      rho*c + (1+lam)*(-c) = y - pool x y := by
  have eq := Rat.div_mul_cancel (a := x - pool x y) (show 1+lam-rho ≠ 0 by grind)
  unfold weight pool at *
  grind

theorem translate (x y rho lam k₀ k₁ shift : Rat) :
    prediction (x+shift) (y+shift) rho lam k₀ k₁ =
    prediction x y rho lam k₀ k₁ + shift := by
  have hx : x + shift - pool (x+shift) (y+shift) = x - pool x y := by
    unfold pool
    grind
  unfold prediction weight
  rw [hx]
  unfold pool
  grind

end Burn
