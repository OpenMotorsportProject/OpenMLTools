import Std

/- Per-component identities for interpolation and residual learning.
   s and t are fractions of a horizontal and vertical span respectively. -/
namespace Flow

def line (a b t : Rat) := a + t * (b - a)

def baseline (l r u d s t : Rat) : Rat :=
  (line l r s + line u d t) / 2

def centered (sample ringMean : Rat) := sample - ringMean

def gain (target estimate correction : Rat) :=
  (target - estimate)^2 - (target - (estimate + correction))^2

theorem endpoints (a b : Rat) : line a b 0 = a ∧ line a b 1 = b := by
  simp only [line]
  grind

theorem planeExact (a b c s t : Rat) :
    baseline (a + c*t) (a + b + c*t) (a + b*s) (a + b*s + c) s t =
      a + b*s + c*t := by
  simp only [baseline, line]
  grind

theorem offset (l r u d s t w : Rat) :
    baseline (l+w) (r+w) (u+w) (d+w) s t = baseline l r u d s t + w := by
  simp only [baseline, line]
  grind

theorem centeredOffset (sample ringMean w : Rat) :
    centered (sample+w) (ringMean+w) = centered sample ringMean := by
  simp only [centered]
  grind

theorem gainIdentity (target estimate correction : Rat) :
    gain target estimate correction =
      correction * (2 * (target - estimate) - correction) := by
  simp only [gain]
  grind

end Flow
