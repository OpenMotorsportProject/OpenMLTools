//! Mean held-out log loss at a fixed unknown bias.
use crate::ui::Colors;
use eframe::egui::*;
use openmltools::lab::{Reader, Trial};
use std::collections::BTreeMap;

const STEPS: usize = 24;
const SIDE: usize = STEPS + 1;
const MAX_GAIN: f32 = 8.;

// Nonmatching events still contribute to the numerator of their signed head.
// Keep all four counts and the target, and evaluate one real trial per group.
fn groups(trials: &[Trial]) -> Vec<(&Trial, usize)> {
    let mut cases = BTreeMap::new();
    for trial in trials {
        let mut counts = [0; 4];
        for &event in &trial.events {
            if event != 0. {
                let hit = usize::from(event.abs() == trial.query as f64);
                counts[2 * hit + usize::from(event > 0.)] += 1;
            }
        }
        cases.entry((counts, trial.label)).or_insert((trial, 0)).1 += 1;
    }
    cases.into_values().collect()
}

fn mean_loss(cases: &[(&Trial, usize)], weights: [f64; 3]) -> f64 {
    let mut sum = 0.;
    let mut total = 0;
    for &(trial, count) in cases {
        sum += Reader::trial_loss(weights, trial) * count as f64;
        total += count;
    }
    sum / total as f64
}

fn gains(index: usize) -> Vec2 {
    vec2((index % SIDE) as f32, (index / SIDE) as f32) * (MAX_GAIN / STEPS as f32)
}

// Interpolate the selected triangle in screen space. Loss at the new gains
// is evaluated by the reader, never interpolated from the mesh.
fn pick(mesh: &Mesh, pointer: Pos2) -> Option<Vec2> {
    for triangle in mesh.indices.rchunks_exact(3) {
        let [a, b, c] = [triangle[0], triangle[1], triangle[2]].map(|v| v as usize);
        let origin = mesh.vertices[a].pos;
        let u = mesh.vertices[b].pos - origin;
        let v = mesh.vertices[c].pos - origin;
        let d = pointer - origin;
        let cross = |x: Vec2, y: Vec2| x.x * y.y - x.y * y.x;
        let area = cross(u, v);
        if area.abs() < 1e-5 {
            continue;
        }
        let x = cross(d, v) / area;
        let y = cross(u, d) / area;
        if x >= 0. && y >= 0. && x + y <= 1. {
            let pair = gains(a) * (1. - x - y) + gains(b) * x + gains(c) * y;
            return Some(pair.clamp(Vec2::ZERO, Vec2::splat(MAX_GAIN)));
        }
    }
    None
}

pub fn show(ui: &mut Ui, c: Colors, r: &mut Reader) {
    let (rect, response) =
        ui.allocate_exact_size(vec2(ui.available_width(), 362.), Sense::click_and_drag());
    if !ui.is_rect_visible(rect) {
        return;
    }
    let p = ui.painter_at(rect);
    let cases = groups(&r.trials);
    let bias = r.weights[2];
    let loss = |g: Vec2| mean_loss(&cases, [g.x as f64, g.y as f64, bias]) as f32;
    let samples: Vec<_> = (0..SIDE * SIDE).map(|i| loss(gains(i))).collect();
    let peak = samples.iter().copied().fold(0., f32::max);
    let ceiling = (peak * 4.).ceil().max(1.) / 4.;
    let center = pos2(rect.center().x, rect.top() + 155.);
    let radius = (rect.width() / 2. - 46.).clamp(1., 318.);
    let project = |g: Vec2, z: f32| {
        center
            + vec2(
                radius * (g.x - g.y) / MAX_GAIN,
                66. * (g.x + g.y) / MAX_GAIN - 126. * z / ceiling,
            )
    };
    let text = |at, align, label: &str, color| {
        p.text(at, align, label, FontId::proportional(13.), color);
    };
    text(rect.min, Align2::LEFT_TOP, "Mean log loss (nats)", c.text);
    text(
        rect.right_top(),
        Align2::RIGHT_TOP,
        &format!("Unknown bias  {bias:.3}"),
        c.dim,
    );

    // Back walls and axis ticks are behind the opaque sheet.
    let left = vec2(0., MAX_GAIN);
    let right = vec2(MAX_GAIN, 0.);
    let front = vec2(MAX_GAIN, MAX_GAIN);
    for i in 0..=4 {
        let t = i as f32 / 4.;
        let z = t * ceiling;
        let start = project(left, z);
        p.add(Shape::line(
            vec![start, project(Vec2::ZERO, z), project(right, z)],
            Stroke::new(1., c.rule),
        ));
        text(
            start - vec2(8., 0.),
            Align2::RIGHT_CENTER,
            &format!("{z:.2}"),
            c.dim,
        );
        for side in [left, right] {
            p.line_segment(
                [project(side * t, 0.), project(side * t, ceiling)],
                Stroke::new(1., c.rule),
            );
        }
    }
    for (side, color, name) in [
        (left, c.mint, "Positive gain"),
        (right, c.violet, "Negative gain"),
    ] {
        p.line_segment(
            [project(side, 0.), project(front, 0.)],
            Stroke::new(1.2, color),
        );
        for k in 0..=4 {
            let g = side + (front - side) * (k as f32 / 4.);
            if k < 4 || side == left {
                text(
                    project(g, 0.) + vec2(0., 13.),
                    Align2::CENTER_CENTER,
                    &(2 * k).to_string(),
                    c.dim,
                );
            }
        }
        let mid = project(side * 0.6 + front * 0.4, 0.);
        text(mid + vec2(0., 43.), Align2::CENTER_CENTER, name, color);
    }

    let mut mesh = Mesh::default();
    for (i, &z) in samples.iter().enumerate() {
        let height = z / ceiling;
        let tone = c.mint.lerp_to_gamma(c.blue, height.sqrt());
        let fill = c.bg.lerp_to_gamma(tone, 0.31 + 0.48 * height);
        mesh.colored_vertex(project(gains(i), z), fill);
        if i >= SIDE && !i.is_multiple_of(SIDE) {
            let n = i as u32;
            let up = n - SIDE as u32;
            mesh.add_triangle(up - 1, up, n);
            mesh.add_triangle(up - 1, n, n - 1);
        }
    }
    let hover = response
        .hover_pos()
        .or_else(|| response.interact_pointer_pos())
        .and_then(|pt| pick(&mesh, pt));
    let point = |i: usize| mesh.vertices[i].pos;
    let mut lines = Vec::with_capacity(2 * SIDE);
    for i in 0..SIDE {
        let edge = i == 0 || i == STEPS;
        let stroke = Stroke::new(
            if edge { 1.2 } else { 0.75 },
            c.text.gamma_multiply(if edge { 0.64 } else { 0.31 }),
        );
        lines.push(Shape::line(
            (0..SIDE).map(|j| point(i * SIDE + j)).collect(),
            stroke,
        ));
        lines.push(Shape::line(
            (0..SIDE).map(|j| point(j * SIDE + i)).collect(),
            stroke,
        ));
    }
    p.add(mesh);
    p.extend(lines);
    let fitted = vec2(r.fitted[0] as f32, r.fitted[1] as f32);
    let fitted_point = project(fitted, loss(fitted));
    if let Some(g) = hover {
        let z = loss(g);
        if response.clicked() || response.dragged() {
            r.weights = [g.x as f64, g.y as f64, bias];
            r.update();
        }
        p.circle_stroke(project(g, z), 5., Stroke::new(1.5, c.text));
        response
            .on_hover_cursor(CursorIcon::Crosshair)
            .on_hover_text(format!(
                "Positive  {:.2}     Negative  {:.2}\nMean log loss  {z:.5} nats",
                g.x, g.y
            ));
    }
    let current = vec2(r.weights[0] as f32, r.weights[1] as f32);
    let ring = |at| {
        p.circle_stroke(at, 9., Stroke::new(4., c.bg));
        p.circle_stroke(at, 9., Stroke::new(2.5, c.blue));
    };
    let dot = |at| {
        p.circle_filled(at, 6., c.bg);
        p.circle_filled(at, 4.5, c.coral);
    };
    ring(fitted_point);
    dot(project(current, r.loss as f32));
    let legend = rect.left_bottom() + vec2(11., -16.);
    ring(legend);
    text(
        legend + vec2(16., 0.),
        Align2::LEFT_CENTER,
        "Trained gains",
        c.text,
    );
    dot(legend + vec2(125., 0.));
    text(
        legend + vec2(138., 0.),
        Align2::LEFT_CENTER,
        "Current gains",
        c.text,
    );
    text(
        rect.right_bottom() - vec2(0., 16.),
        Align2::RIGHT_CENTER,
        "Click or drag to set both gains",
        c.dim,
    );
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn grouped_loss_matches_full_replay() {
        let mut r = Reader::default();
        for weights in [r.fitted, [0., 8., 0.], [8., 0., 8.], [2.75, 5.21, 3.]] {
            r.weights = weights;
            r.update();
            let grouped = mean_loss(&groups(&r.trials), weights);
            assert!((grouped - r.loss).abs() < 1e-12);
        }
    }

    #[test]
    fn picking_respects_grid_bounds() {
        let mut mesh = Mesh::default();
        for i in 0..SIDE * SIDE {
            mesh.colored_vertex(gains(i).to_pos2(), Color32::WHITE);
        }
        mesh.add_triangle(0, STEPS as u32, (SIDE * SIDE - 1) as u32);
        assert_eq!(pick(&mesh, pos2(6., 2.)), Some(vec2(6., 2.)));
        assert_eq!(pick(&mesh, pos2(8., 8.)), Some(vec2(8., 8.)));
        assert_eq!(pick(&mesh, pos2(8.1, 7.)), None);
        assert_eq!(pick(&mesh, pos2(0., 3.)), None);
    }
}
