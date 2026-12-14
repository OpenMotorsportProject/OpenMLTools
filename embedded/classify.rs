#![no_std]

/// Class 1 iff (2, -3) is strictly nearer than (-4, 1).
/// Widen both signed inputs before multiplying.
#[unsafe(no_mangle)]
pub extern "C" fn classify(x: i8, y: i8) -> i32 {
    let margin = 3 * i32::from(x) - 2 * i32::from(y) + 1;
    i32::from(margin > 0)
}
