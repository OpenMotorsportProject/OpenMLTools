/- Integer nearest-centroid classifier. Squared distances avoid square roots.
   A strict win for (2, -3) predicts class 1. Ties go to (-4, 1), class 0. -/
namespace Centroid

theorem distanceGap (x y : Int) :
    ((x + 4)^2 + (y - 1)^2) - ((x - 2)^2 + (y + 3)^2) =
      4 * (3*x - 2*y + 1) := by
  grind

theorem nearerIff (x y : Int) :
    ((x - 2)^2 + (y + 3)^2 < (x + 4)^2 + (y - 1)^2) ↔
      3*x - 2*y + 1 > 0 := by
  have gap := distanceGap x y
  omega

def classify (x y : Int) : Nat :=
  if 3*x - 2*y + 1 > 0 then 1 else 0

theorem tieIsZero (x y : Int)
    (tie : (x - 2)^2 + (y + 3)^2 = (x + 4)^2 + (y - 1)^2) :
    classify x y = 0 := by
  unfold classify
  have gap := distanceGap x y
  split <;> omega

end Centroid
