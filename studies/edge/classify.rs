#![no_std]

/// Fold 0 margin in calibrated units, with signed, centered millimetres.
#[unsafe(no_mangle)]
pub extern "C" fn classify(a: i8, b: i8, c: i8, d: i8) -> i32 {
    65 * i32::from(a) + 27 * i32::from(b) + 127 * i32::from(c) + 75 * i32::from(d) - 161
}
