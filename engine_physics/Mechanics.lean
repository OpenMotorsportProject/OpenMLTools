import Std

/- Work, pressure, and rate accounting. Rat models exact algebra on supplied
   values, including a parameter for π. No transcendental or floating-point
   identity is assumed. Displacement d is for the whole engine unless noted. -/
namespace Mechanics

def area (pi bore : Rat) := pi * bore * bore / 4
def displacement (a stroke count : Rat) := a * stroke * count
def clearance (swept cr : Rat) := swept / (cr - 1)

theorem doubleBore (p b s z : Rat) :
    displacement (area p (2*b)) s z = 4 * displacement (area p b) s z := by
  unfold displacement area
  grind

theorem compression (v cr : Rat) (h : cr - 1 ≠ 0) :
    cr * clearance v cr = v + clearance v cr := by
  have hx := Rat.div_mul_cancel (a := v) h
  unfold clearance
  grind

-- Slider crank with projection t satisfying the rod-length constraint.
def travel (r c lateral rod t : Rat) :=
  r * (1 - c) + lateral*lateral / (rod + t)

theorem rationalize (r c x l t : Rat) (h : l + t ≠ 0) (ht : t*t + x*x = l*l) :
    travel r c x l t = r*(1-c) + l - t := by
  have hx := Rat.div_mul_cancel (a := x*x) h
  unfold travel
  grind

theorem deadCenters (r l : Rat) :
    travel r 1 0 l l = 0 ∧ travel r (-1) 0 l l = 2*r := by
  unfold travel
  grind

def meanSpeed (s rpm : Rat) := 2*s*rpm/12

theorem distancePerCycle (s n : Rat) : meanSpeed s n * 12 * 2 = (4*s)*n := by
  unfold meanSpeed
  grind

def shaftHP (p torque rpm : Rat) := torque * rpm * 2*p / 33000
def hpMEP (hp d rpm : Rat) := hp * 792000 / (d * rpm)
def fromMEP (m d rpm : Rat) := m*d*rpm/792000
def brake (i f p : Rat) := i - f - p
def pct (b i : Rat) := b * 100 / i

theorem cycleUnits (m d rpm : Rat) :
    fromMEP m d rpm * 33000 * 12 = m * d * (rpm/2) := by
  unfold fromMEP
  grind

theorem recoverPower (hp d n : Rat) (h : d*n ≠ 0) :
    fromMEP (hpMEP hp d n) d n = hp := by
  unfold hpMEP fromMEP
  have hx := Rat.div_mul_cancel (a := hp * 792000) h
  grind

theorem torqueMEP (p t d n : Rat) (h : d*n ≠ 0) :
    hpMEP (shaftHP p t n) d n * d = 48*p*t := by
  have hx := recoverPower (shaftHP p t n) d n h
  unfold fromMEP shaftHP at *
  grind

theorem pressureBudget (i f p d n : Rat) :
    hpMEP (brake i f p) d n = brake (hpMEP i d n) (hpMEP f d n) (hpMEP p d n) := by
  unfold hpMEP brake
  grind

theorem mechanicalEfficiency (i f p : Rat) (h : i ≠ 0) :
    pct (brake i f p) i * i + 100*(f+p) = i*100 := by
  unfold pct brake
  grind

-- With shaft output alone an increment of indicated work can hide an equal loss.
theorem lossesNotUnique (i f p delta : Rat) :
    brake (i + delta) (f + delta) p = brake i f p := by
  unfold brake
  grind

def forceBrake (force s z n f p : Rat) := brake (force*s*z*n / 792000) f p

theorem forceToWork (force area s z n f p : Rat) (h : area ≠ 0) :
    forceBrake force s z n f p =
    brake (fromMEP (force/area) (displacement area s z) n) f p := by
  have hx := Rat.div_mul_cancel (a := force) h
  unfold forceBrake fromMEP displacement
  grind

def bsfc (fuel hp : Rat) := fuel / hp

theorem restoreFuel (fuel hp : Rat) (h : hp ≠ 0) :
    bsfc fuel hp * hp = fuel := Rat.div_mul_cancel h

theorem alternativeFuel (force s z n f p fuel : Rat)
    (h : forceBrake force s z n f p ≠ 0) :
    bsfc fuel (forceBrake force s z n f p) *
    (force*s*z*n - (f+p)*792000) = fuel * 792000 := by
  have hx := restoreFuel fuel _ h
  unfold forceBrake brake at *
  grind

def charge (density d rpm ve : Rat) := density*d*rpm/3456 * ve/100
def flowRatio (mass fuel : Rat) := mass*60/fuel
def airMass (p r t v ve : Rat) := p / (r*t) * v * ve
def heat (mass afr lhv fraction : Rat) := mass/afr * lhv * fraction

theorem fillRate (rho d n ve : Rat) :
    charge rho d n ve * 1728 * 100 = rho * d * (n/2) * ve := by
  unfold charge
  grind

theorem recoverVE (rho d n ve : Rat) (h : rho*d*n/3456 ≠ 0) :
    pct (charge rho d n ve) (rho*d*n/3456) = ve := by
  unfold pct charge
  grind

theorem flowUnits (m f : Rat) (h : f ≠ 0) : flowRatio m f * f = 60*m := by
  unfold flowRatio
  grind

theorem idealCharge (p r t v ve : Rat) (h : r*t ≠ 0) :
    airMass p r t v ve * (r*t) = p*v*ve := by
  have hx := Rat.div_mul_cancel (a := p) h
  unfold airMass
  grind

theorem fillOnce (p r t v ve afr lhv eff : Rat) :
    heat (airMass p r t v (2*ve)) afr lhv eff =
    2 * heat (airMass p r t v ve) afr lhv eff := by
  unfold heat airMass
  grind

def effectiveHeat (hpHour rate efficiency : Rat) := 100*hpHour/rate/efficiency

theorem heatBasis (u rate eff : Rat) (h : rate ≠ 0) (he : eff ≠ 0) :
    effectiveHeat u rate eff * eff * rate = 100*u := by
  unfold effectiveHeat
  rw [Rat.div_mul_cancel he, Rat.div_mul_cancel h]

def lossGrains (m rpm z percent : Rat) :=
  m * (14000/(rpm*z)) * percent / (100 - percent)

theorem lostMass (m n z f : Rat) (h : n*z ≠ 0) (hf : 100 - f ≠ 0) :
    let lost := lossGrains m n z f * n * z / 14000
    lost * 100 = f * (m + lost) := by
  have hx := Rat.div_mul_cancel (a := (14000 : Rat)) h
  have hy := Rat.div_mul_cancel (a := m*(14000/(n*z))*f) hf
  unfold lossGrains
  grind

-- A candidate truncated expansion of f/(1-f). The residual is cubic after
-- clearing the denominator, and is observable even if the fit is good.
def proxyGrains (fuel afr rpm z f : Rat) :=
  (fuel * afr / 60) * (14000 / (rpm*z)) * f * (1 + f)

theorem proxyRemainder (fuel afr n z x : Rat) (h : n*z ≠ 0) :
    proxyGrains fuel afr n z x * n * z / 14000 * (1-x) =
    fuel * afr / 60 * (x - x*x*x) := by
  have hx := Rat.div_mul_cancel (a := (14000 : Rat)) h
  unfold proxyGrains
  grind

theorem splitCharge (initial intake exhaust : Rat) :
    initial - (intake + exhaust) + intake + exhaust = initial := by grind

theorem noAddedPower (baseline : Rat) : baseline + 0 = baseline := by grind

end Mechanics
