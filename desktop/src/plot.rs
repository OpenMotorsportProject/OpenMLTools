use crate::ui::Colors;
use eframe::egui::*;

pub fn legend(ui: &mut Ui, name: &str, color: Color32) {
    let (r, _) = ui.allocate_exact_size(vec2(16., 12.), Sense::hover());
    ui.painter()
        .line_segment([r.left_center(), r.right_center()], Stroke::new(2.6, color));
    ui.label(RichText::new(name).size(13.));
}

pub fn chart(
    ui: &mut Ui,
    c: Colors,
    rows: &[(&[f64], Color32)],
    limits: (f64, f64),
    height: f32,
    x_range: (i32, i32),
    cursor: usize,
) -> Option<usize> {
    let (rect, response) =
        ui.allocate_exact_size(vec2(ui.available_width(), height), Sense::click_and_drag());
    let plot = Rect::from_min_max(rect.min + vec2(46., 10.), rect.max - vec2(16., 24.));
    let p = ui.painter();
    let (min, max) = limits;
    let count = rows[0].0.len();
    let y = |v: f64| plot.bottom() - ((v - min) / (max - min)) as f32 * plot.height();
    let x = |i: usize| plot.left() + i as f32 / (count - 1) as f32 * plot.width();
    let grid = Stroke::new(1., c.rule);
    let steps = if height > 175. { 4 } else { 2 };
    for i in 0..=steps {
        let value = min + (max - min) * i as f64 / steps as f64;
        let ypos = y(value);
        p.line_segment([pos2(plot.left(), ypos), pos2(plot.right(), ypos)], grid);
        p.text(
            pos2(plot.left() - 8., ypos),
            Align2::RIGHT_CENTER,
            short(value),
            FontId::monospace(11.5),
            c.dim,
        );
    }
    let ticks = (x_range.1 - x_range.0).min(if plot.width() > 500. { 6 } else { 4 });
    for i in 0..=ticks {
        let v =
            x_range.0 + ((x_range.1 - x_range.0) as f32 * i as f32 / ticks as f32).round() as i32;
        let xpos = x((v - x_range.0) as usize * (count - 1) / (x_range.1 - x_range.0) as usize);
        p.line_segment([pos2(xpos, plot.top()), pos2(xpos, plot.bottom())], grid);
        p.text(
            pos2(xpos, plot.bottom() + 13.),
            Align2::CENTER_CENTER,
            format!("{v}"),
            FontId::monospace(11.5),
            c.dim,
        );
    }
    if min < 0. && max > 0. {
        p.line_segment(
            [pos2(plot.left(), y(0.)), pos2(plot.right(), y(0.))],
            Stroke::new(1., c.dim.gamma_multiply(0.65)),
        );
    }
    let painter = p.with_clip_rect(plot.expand(1.));
    for (j, (data, color)) in rows.iter().enumerate() {
        let pts: Vec<_> = data
            .iter()
            .enumerate()
            .map(|(i, &v)| pos2(x(i), y(v)))
            .collect();
        let width = if j + 1 == rows.len() { 2.6 } else { 1.55 };
        if j + 1 == rows.len() && height > 180. {
            let mut mesh = Mesh::default();
            for (i, &point) in pts.iter().enumerate() {
                mesh.colored_vertex(point, color.gamma_multiply(0.14));
                mesh.colored_vertex(pos2(point.x, plot.bottom()), Color32::TRANSPARENT);
                if i > 0 {
                    let n = (2 * i) as u32;
                    mesh.add_triangle(n - 2, n - 1, n);
                    mesh.add_triangle(n, n - 1, n + 1);
                }
            }
            painter.add(mesh);
        }
        if data.len() <= 20 {
            for pt in &pts {
                p.circle_filled(*pt, 3.5, *color);
            }
        }
        painter.add(Shape::line(pts, Stroke::new(width, *color)));
    }
    let hover = response
        .hover_pos()
        .or_else(|| response.interact_pointer_pos())
        .map(|pt| {
            (((pt.x - plot.left()) / plot.width()).clamp(0., 1.) * (count - 1) as f32).round()
                as usize
        });
    let focus = cursor.min(count - 1);
    let xpos = x(focus);
    p.line_segment(
        [pos2(xpos, plot.top()), pos2(xpos, plot.bottom())],
        Stroke::new(1.1, c.text.gamma_multiply(0.7)),
    );
    for (data, color) in rows {
        let center = pos2(xpos, y(data[focus]));
        p.circle_filled(center, 4.6, c.card);
        p.circle_stroke(center, 3.8, Stroke::new(2., *color));
    }
    if let Some(i) = hover {
        let info = match rows {
            [(raw, _), (truth, _), (pinned, _), (current, _)] => format!(
                "{:.2} s  |  Raw {:.3}  |  Truth {:.3}  |  Pinned {:.3}  |  Current {:.3}",
                i as f64 / 20.,
                raw[i],
                truth[i],
                pinned[i],
                current[i]
            ),
            [(pinned, _), (current, _)] => format!(
                "{:.2} s  |  Pinned error {:.3}  |  Current error {:.3}",
                i as f64 / 20.,
                pinned[i],
                current[i]
            ),
            _ => format!(
                "Input {}  |  Output {:.6}",
                x_range.0 + i as i32,
                rows[0].0[i]
            ),
        };
        response.clone().on_hover_text(info);
    }
    if response.clicked() || response.dragged() {
        hover
    } else {
        None
    }
}

pub fn short(x: f64) -> String {
    if x != 0.0 && (x.abs() < 0.001 || x.abs() > 9999.) {
        format!("{x:.2e}")
    } else {
        format!("{x:.3}")
            .trim_end_matches('0')
            .trim_end_matches('.')
            .to_owned()
    }
}
pub fn extent(rows: &[&[f64]]) -> (f64, f64) {
    let (mut lo, mut hi) = (f64::INFINITY, f64::NEG_INFINITY);
    for &row in rows {
        for &x in row {
            lo = lo.min(x);
            hi = hi.max(x);
        }
    }
    let pad = ((hi - lo) * 0.1).max(0.01);
    (lo - pad, hi + pad)
}
