import CamTiming.Extraction
open Aeneas Std RustM
set_option maxHeartbeats 1000000

namespace cam_timing

@[step] theorem advance_exact (a d : I16) :
    advance a d ⦃ r => r.val = a.val - d.val ⦄ := by
  unfold advance
  step with IScalar.cast_inBounds_spec
  step with IScalar.cast_inBounds_spec
  step
  all_goals scalar_tac

theorem duration_invariant (a b d : I16) :
    duration a b d ⦃ r => r.val = b.val - a.val ⦄ := by
  unfold duration
  step
  step
  step
  all_goals scalar_tac

theorem overlap_exact (a b i e : I16) :
    overlap a b i e ⦃ r => r.val = b.val - a.val + i.val - e.val ⦄ := by
  unfold overlap
  step
  step
  step
  all_goals scalar_tac

#print axioms advance_exact
#print axioms duration_invariant
#print axioms overlap_exact

end cam_timing
