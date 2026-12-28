import Std

/- Exact per-step control-volume accounting for exchange.py. -/
namespace Exchange

structure State where
  m : Rat
  u : Rat

structure Stream where
  rate : Rat
  h : Rat

def dm (f : Stream) (dt : Rat) := f.rate * dt
def dh (f : Stream) (dt : Rat) := dm f dt * f.h

def step (s : State) (dt : Rat) (i o : Stream) (q w : Rat) : State :=
  ⟨s.m + dm i dt - dm o dt, s.u + dh i dt - dh o dt + q - w⟩

theorem massBalance (s : State) (dt : Rat) (i o : Stream) (q w : Rat) :
    (step s dt i o q w).m - s.m = dt * (i.rate - o.rate) := by
  simp only [step, dm]
  grind

theorem energyBalance (s : State) (dt : Rat) (i o : Stream) (q w : Rat) :
    (step s dt i o q w).u - s.u + w =
      q + dt * (i.rate * i.h - o.rate * o.h) := by
  simp only [step, dh, dm]
  grind

theorem positiveState (s : State) (dt : Rat) (i o : Stream) (q w : Rat)
    (hm : dm o dt < s.m + dm i dt)
    (hu : dh o dt + w < s.u + dh i dt + q) :
    0 < (step s dt i o q w).m ∧ 0 < (step s dt i o q w).u := by
  simp only [step]
  grind

def closed : Stream := ⟨0, 0⟩

theorem sharedTransfer (a b : State) (dt : Rat) (f : Stream) (qa wa qb wb : Rat) :
    let a' := step a dt closed f qa wa
    let b' := step b dt f closed qb wb
    a'.m + b'.m = a.m + b.m ∧
    a'.u + b'.u = a.u + b.u + qa + qb - wa - wb := by
  simp only [step, closed, dh, dm]
  grind

theorem gasLaw (s : State) (v cv r : Rat) (hm : s.m * cv ≠ 0) (hv : v ≠ 0) :
    let t := s.u / (s.m * cv)
    let p := s.m * r * t / v
    t * (s.m * cv) = s.u ∧ p * v = s.m * r * t := by
  exact ⟨Rat.div_mul_cancel hm, Rat.div_mul_cancel hv⟩

end Exchange
