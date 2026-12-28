//! Crank event arithmetic. The narrow input type bounds all intermediate sums.
//! All angles are signed tenths of a crankshaft degree.

pub fn advance(angle: i16, delta: i16) -> i32 {
    (angle as i32) - (delta as i32)
}

pub fn duration(open: i16, close: i16, delta: i16) -> i32 {
    advance(close, delta) - advance(open, delta)
}

pub fn overlap(intake_open: i16, exhaust_close: i16, intake_adv: i16, exhaust_adv: i16) -> i32 {
    advance(exhaust_close, exhaust_adv) - advance(intake_open, intake_adv)
}
