//! Reconstruct a missing fuel-rate entry at a fixed torque on the EPA ALPHA map.

use crate::plot::legend;
use crate::ui::{Colors, header, metrics, split};
use eframe::egui::*;

const DEFAULT_POINT: (usize, usize) = (4, 7);

#[derive(Clone, Copy)]
struct Point {
    rpm: f64,
    fuel: f64,
}

struct Slice {
    torque: f64,
    points: Vec<Point>,
}

fn map() -> Vec<Slice> {
    // Compiled into the binary. Only torque rows present at every speed qualify.
    let mut slices: Vec<Slice> = Vec::new();
    let mut speeds = Vec::new();
    let data = include_str!("../../applied/data/toyota-tier2.csv");
    for row in data.lines().skip(1) {
        let mut fields = row.split(',').map(|v| v.parse::<f64>().unwrap());
        let rpm = fields.next().unwrap();
        let torque = fields.next().unwrap();
        let fuel = fields.next().unwrap();
        assert!(rpm.is_finite() && torque.is_finite() && fuel.is_finite());
        speeds.push(rpm);
        let point = Point { rpm, fuel };
        if let Some(slice) = slices.iter_mut().find(|s| s.torque == torque) {
            slice.points.push(point);
        } else {
            slices.push(Slice {
                torque,
                points: vec![point],
            });
        }
    }
    assert_eq!(speeds.len(), 269);
    speeds.sort_by(f64::total_cmp);
    speeds.dedup();
    assert_eq!(speeds.len(), 15);
    for slice in &mut slices {
        slice.points.sort_by(|a, b| a.rpm.total_cmp(&b.rpm));
    }
    slices.retain(|s| s.points.iter().map(|p| p.rpm).eq(speeds.iter().copied()));
    slices.sort_by(|a, b| a.torque.total_cmp(&b.torque));
    assert_eq!(slices.len(), 8);
    slices
}

struct Estimate {
    weight: f64,
    linear: f64,
    nearest: Point,
}

fn estimate(left: Point, rpm: f64, right: Point) -> Estimate {
    let weight = (rpm - left.rpm) / (right.rpm - left.rpm);
    Estimate {
        weight,
        linear: left.fuel + weight * (right.fuel - left.fuel),
        nearest: if rpm - left.rpm <= right.rpm - rpm {
            left
        } else {
            right
        },
    }
}

pub struct Auto {
    slices: Vec<Slice>,
    load: usize,
    speed: usize,
    mean_errors: [f64; 2],
    worst: (usize, usize),
}

impl Default for Auto {
    fn default() -> Self {
        let slices = map();
        let mut sum = [0.0; 2];
        let mut max_error = -1.0;
        let mut worst = (0, 1);
        let mut count = 0;
        for (load, s) in slices.iter().enumerate() {
            for (i, triple) in s.points.windows(3).enumerate() {
                let target = triple[1];
                let est = estimate(triple[0], target.rpm, triple[2]);
                let err = (target.fuel - est.linear).abs();
                if err > max_error {
                    worst = (load, i + 1);
                    max_error = err;
                }
                sum[0] += err;
                sum[1] += (target.fuel - est.nearest.fuel).abs();
                count += 1;
            }
        }
        assert_eq!(count, 104);
        Self {
            slices,
            load: DEFAULT_POINT.0,
            speed: DEFAULT_POINT.1,
            mean_errors: sum.map(|v| v / count as f64),
            worst,
        }
    }
}

impl Auto {
    pub fn show(&mut self, ui: &mut Ui, c: Colors) {
        header(
            ui,
            c,
            "Toyota fuel map",
            "Hide one fuel rate. Compare a straight line through its neighbors with the closest engine speed at the same torque.",
        );
        let load = self.load;
        let s = &self.slices[load];
        let i = self.speed;
        let points = &s.points;
        let (left, target, right) = (points[i - 1], points[i], points[i + 1]);
        let est = estimate(left, target.rpm, right);
        let errors = [
            (est.linear - target.fuel).abs(),
            (est.nearest.fuel - target.fuel).abs(),
        ];
        metrics(
            ui,
            c,
            [
                ("Map reference", format!("{:.4} g/s", target.fuel), c.text),
                ("Linear estimate", format!("{:.4} g/s", est.linear), c.mint),
                (
                    "Nearest estimate",
                    format!("{:.4} g/s", est.nearest.fuel),
                    c.coral,
                ),
                ("Linear error", format!("{:.4} g/s", errors[0]), c.blue),
            ],
        );
        split(ui, 0.64, |ui, side| {
            c.card().show(ui, |ui| {
                ui.set_width(ui.available_width());
                if side == 0 {
                    ui.horizontal_wrapped(|ui| {
                        c.title(ui, "Fuel rate  ·  g/s");
                        legend(ui, "Map", c.blue);
                        legend(ui, "Linear", c.mint);
                        legend(ui, "Nearest", c.coral);
                        legend(ui, "Hidden value", c.text);
                    });
                    if let Some(index) = plot(ui, c, points, i, &est) {
                        self.speed = index;
                    }
                    ui.separator();
                    c.title(ui, "Absolute error  ·  g/s");
                    let scale = errors[0].max(errors[1]).max(self.mean_errors[0]).max(self.mean_errors[1]);
                    for (name, pair) in [("This point", errors), ("Mean of 104", self.mean_errors)] {
                        ui.horizontal(|ui| {
                            ui.add_sized([97., 24.], Label::new(name));
                            ui.columns(2, |cols| {
                                bar(&mut cols[0], pair[0], scale, "Linear", c.mint);
                                bar(&mut cols[1], pair[1], scale, "Nearest", c.coral);
                            });
                        });
                    }
                    c.note(ui, "The mean covers all 13 interior speeds at each of 8 shared torques.");
                } else {
                    c.title(ui, "Withhold a map point");
                    selector(ui, "Torque", &mut self.load, 0..=self.slices.len()-1,
                             format!("{:.3} N·m", s.torque), c);
                    selector(ui, "Engine speed", &mut self.speed, 1..=points.len()-2,
                             format!("{:.1} rpm", target.rpm), c);
                    ui.horizontal_wrapped(|ui| {
                        if c.primary(ui, "Largest linear error") {
                            (self.load, self.speed) = self.worst;
                        }
                        if ui.button("Reset").clicked() {
                            (self.load, self.speed) = DEFAULT_POINT;
                        }
                    });
                    ui.separator();
                    c.title(ui, "Neighboring entries");
                    for p in [left, right] {
                        ui.horizontal(|ui| {
                            ui.label(format!("{:.1} rpm", p.rpm));
                            ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                                ui.monospace(format!("{:.5} g/s", p.fuel));
                            });
                        });
                    }
                    c.note(ui, format!("Linear interpolation moves {:.2}% of the way from the lower to the upper entry.", 100.*est.weight));
                    c.note(ui, format!("Nearest uses {:.1} rpm. Ties go to the lower speed.", est.nearest.rpm));
                }
            });
        });
        if (self.load, self.speed) != (load, i) {
            ui.ctx().request_repaint();
        }
        c.note(ui, "Source  ·  EPA ALPHA, Toyota Tier 2. This constructed map includes modeled fuel rates. Errors here measure reconstruction of map entries.");
    }
}

fn selector(
    ui: &mut Ui,
    label: &str,
    index: &mut usize,
    range: std::ops::RangeInclusive<usize>,
    value: String,
    c: Colors,
) {
    let id = ui
        .horizontal(|ui| {
            let id = ui.label(label).id;
            ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                ui.label(RichText::new(value).monospace().color(c.mint));
            });
            id
        })
        .inner;
    ui.spacing_mut().slider_width = ui.available_width() - 2.;
    ui.add(Slider::new(index, range).show_value(false))
        .labelled_by(id);
}

fn bar(ui: &mut Ui, value: f64, scale: f64, method: &str, color: Color32) {
    ui.vertical(|ui| {
        ui.label(
            RichText::new(format!("{method}  {value:.5}"))
                .size(14.)
                .color(color),
        );
        let (r, _) = ui.allocate_exact_size(vec2(ui.available_width(), 5.), Sense::hover());
        ui.painter()
            .rect_filled(r, 2., ui.visuals().extreme_bg_color);
        let w = r.width() * (value / scale) as f32;
        ui.painter()
            .rect_filled(Rect::from_min_size(r.min, vec2(w, r.height())), 2., color);
    });
}

fn plot(ui: &mut Ui, c: Colors, points: &[Point], i: usize, est: &Estimate) -> Option<usize> {
    let (rect, response) =
        ui.allocate_exact_size(vec2(ui.available_width(), 245.), Sense::click_and_drag());
    let r = Rect::from_min_max(rect.min + vec2(40., 10.), rect.max - vec2(12., 28.));
    let p = ui.painter();
    let top = (points.iter().map(|v| v.fuel).fold(0., f64::max) * 2.).ceil() / 2.0;
    let axis = |rpm: f64| r.left() + ((rpm - 500.) / 6300.) as f32 * r.width();
    let y = |fuel: f64| r.bottom() - (fuel / top) as f32 * r.height();
    let point = |v: Point| pos2(axis(v.rpm), y(v.fuel));
    let gap = Rect::from_min_max(
        pos2(axis(points[i - 1].rpm), r.top()),
        pos2(axis(points[i + 1].rpm), r.bottom()),
    );
    p.rect_filled(gap, 0., c.mint.gamma_multiply(0.08));
    for index in 0..=4 {
        let value = top * index as f64 / 4.;
        p.line_segment(
            [pos2(r.left(), y(value)), pos2(r.right(), y(value))],
            Stroke::new(1., c.rule),
        );
        p.text(
            pos2(r.left() - 6., y(value)),
            Align2::RIGHT_CENTER,
            format!("{value:.2}"),
            FontId::monospace(11.5),
            c.dim,
        );
    }
    for index in 1..=6 {
        let rpm = index * 1000;
        let x = axis(rpm as f64);
        p.line_segment(
            [pos2(x, r.top()), pos2(x, r.bottom())],
            Stroke::new(1., c.rule),
        );
        p.text(
            pos2(x, r.bottom() + 15.),
            Align2::CENTER_CENTER,
            rpm.to_string(),
            FontId::monospace(11.5),
            c.dim,
        );
    }
    p.text(
        pos2(r.right(), r.bottom() + 15.),
        Align2::RIGHT_CENTER,
        "rpm",
        FontId::proportional(12.),
        c.dim,
    );
    let target = point(points[i]);
    p.line_segment(
        [pos2(target.x, r.top()), pos2(target.x, r.bottom())],
        Stroke::new(1., c.dim),
    );
    for part in [&points[..i], &points[i + 1..]] {
        if part.len() > 1 {
            p.add(Shape::line(
                part.iter().copied().map(point).collect(),
                Stroke::new(2., c.blue),
            ));
        }
        for &row in part {
            p.circle_filled(point(row), 3.5, c.blue);
        }
    }
    let nearest = pos2(target.x, y(est.nearest.fuel));
    p.line_segment([point(est.nearest), nearest], Stroke::new(2., c.coral));
    p.rect_filled(Rect::from_center_size(nearest, vec2(8., 8.)), 1., c.coral);
    p.line_segment(
        [point(points[i - 1]), point(points[i + 1])],
        Stroke::new(2.8, c.mint),
    );
    p.circle_filled(pos2(target.x, y(est.linear)), 4., c.mint);
    p.circle_stroke(target, 7., Stroke::new(2., c.text));
    let mouse = response.interact_pointer_pos()?;
    (1..points.len() - 1).min_by(|a, b| {
        (axis(points[*a].rpm) - mouse.x)
            .abs()
            .total_cmp(&(axis(points[*b].rpm) - mouse.x).abs())
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn toyota_reference_and_all_holdouts() {
        let app = Auto::default();
        let selected = &app.slices[app.load].points;
        let initial = estimate(
            selected[app.speed - 1],
            selected[app.speed].rpm,
            selected[app.speed + 1],
        );
        assert!((selected[app.speed].fuel - 1.2250974718771506).abs() < 1e-12);
        assert!((initial.linear - 1.2472641921498657).abs() < 1e-12);
        assert!((initial.nearest.fuel - 1.011334847640983).abs() < 1e-12);
        let row = &app.slices[5].points;
        let pred = estimate(row[8], row[9].rpm, row[10]);
        assert!((row[9].fuel - 2.0309730384151825).abs() < 1e-12);
        assert!((pred.linear - 2.032807466750585).abs() < 1e-12);
        assert!((pred.nearest.fuel - 2.3395762192107874).abs() < 1e-12);
        assert!((app.mean_errors[0] - 0.007160735342455172).abs() < 1e-12);
        assert!((app.mean_errors[1] - 0.1826927120616732).abs() < 1e-12);
        assert_eq!(app.worst, (6, 8));
    }

    #[test]
    fn nearest_tie_goes_low() {
        let a = Point {
            rpm: 1000.,
            fuel: 1.,
        };
        let b = Point {
            rpm: 2000.,
            fuel: 2.,
        };
        let pred = estimate(a, 1500., b);
        assert_eq!(pred.nearest.rpm, 1000.);
        assert_eq!(pred.linear, 1.5);
    }
}
