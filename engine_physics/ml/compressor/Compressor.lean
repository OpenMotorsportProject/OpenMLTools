import Std

namespace Compressor

def scale (x lo width : Rat) := (x-lo)/width

theorem undoScale (x lo width : Rat) (h : width ≠ 0) :
    lo + width * scale x lo width = x := by
  have := Rat.div_mul_cancel (a := x-lo) h
  unfold scale
  grind

theorem sharedOffset (x lo width shift : Rat) :
    scale (x+shift) (lo+shift) width = scale x lo width := by
  unfold scale
  congr 1
  grind

-- Two-point check for Cholesky posterior weights, kernel diagonal d, cross term c.
def weight (d c residual : Rat) := residual / (d-c)
def mean (base a b w : Rat) := base + a*w + b*(-w)

theorem solvePair (d c r : Rat) (h : d-c ≠ 0) :
    let w := weight d c r
    d*w + c*(-w) = r ∧ c*w + d*(-w) = -r := by
  have := Rat.div_mul_cancel (a := r) h
  simp only [weight]
  grind

theorem midpoint (base k w : Rat) : mean base k k w = base := by
  unfold mean
  grind

theorem shift (base a b w offset : Rat) :
    mean (base+offset) a b w = mean base a b w + offset := by
  unfold mean
  grind

def points (est obs : Rat) := 100 * (est-obs)

theorem pointError (est obs : Rat) :
    points est obs = 100 * est - 100 * obs := by
  unfold points
  grind

end Compressor
