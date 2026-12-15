import Std

namespace Bridge

def output (base gain s : Rat) := base + gain*s
def infer (base gain target : Rat) := (target-base)/gain

theorem calibration (base gain target : Rat) (h : gain ≠ 0) :
    output base gain (infer base gain target) = target := by
  have := Rat.div_mul_cancel (a := target-base) h
  unfold output infer
  grind

theorem uniqueScale (base gain s t : Rat) (h : gain ≠ 0)
    (same : output base gain s = output base gain t) : s = t := by
  unfold output at same
  grind

-- Allowing the gain to change destroys identifiability of the heat scale.
theorem confounding (base gain scale k : Rat) (hk : k ≠ 0) :
    output base (gain*k) (scale/k) = output base gain scale := by
  have := Rat.div_mul_cancel (a := scale) hk
  unfold output
  grind

def work (power watts n cylinders : Rat) := 120*power*watts/(n*cylinders)
def hp (joules watts n cylinders : Rat) := joules*n*cylinders/(120*watts)

theorem workPower (power watts n cylinders : Rat)
    (h : n*cylinders ≠ 0) (hw : 120*watts ≠ 0) :
    hp (work power watts n cylinders) watts n cylinders = power := by
  have := Rat.div_mul_cancel (a := 120*power*watts) h
  have := Rat.div_mul_cancel (a := work power watts n cylinders*n*cylinders) hw
  unfold work at *
  unfold hp
  grind

theorem gainError (base gain ideal predicted : Rat) :
    output base gain predicted - output base gain ideal = gain*(predicted-ideal) := by
  unfold output
  grind

end Bridge
