import Std

/- The inputs in these identities have already passed the unit boundary.
   A choice of stoichiometric ratio or a statistical model is not proved here. -/
namespace Air

def capacity (p n vd r t : Rat) := p*n*vd / (120*r*t)
def flow (eta cap : Rat) := eta * cap
def inverse (w cap : Rat) := w / cap
def proxy (grams lam afr : Rat) := grams * lam * afr / 1000

theorem fourStroke (p n vd r t : Rat) (h : 120*r*t ≠ 0) :
    capacity p n vd r t * (120*r*t) = p*n*vd := Rat.div_mul_cancel h

theorem roundTrip (w cap : Rat) (h : cap ≠ 0) :
    flow (inverse w cap) cap = w := Rat.div_mul_cancel h

theorem identifiable (a b cap : Rat) (h : cap ≠ 0) (he : flow a cap = flow b cap) :
    a = b := by
  unfold flow at he
  grind

theorem scaleAFR (grams lam afr k : Rat) :
    proxy grams lam (k * afr) = k * proxy grams lam afr := by
  unfold proxy
  grind

theorem errorTransport (a b cap : Rat) :
    flow a cap - flow b cap = (a-b)*cap := by
  unfold flow
  grind

def advance (q inflow n gain sink dt : Rat) :=
  q + dt*(gain*inflow - sink*q*n)

theorem separateGases (q z f e n gain sink dt : Rat) :
    advance q (f+e) n gain sink dt - advance z e n gain sink dt =
      advance (q-z) f n gain sink dt := by
  unfold advance
  grind

theorem fixedPoint (q inflow n gain sink dt : Rat)
    (balance : gain*inflow = sink*q*n) :
    advance q inflow n gain sink dt = q := by
  unfold advance
  grind

theorem downstreamError (q x f n gain sink dt : Rat) :
    advance q f n gain sink dt - advance x f n gain sink dt =
    (1-dt*sink*n)*(q-x) := by
  unfold advance
  grind

end Air
