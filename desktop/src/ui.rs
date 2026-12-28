use crate::plot::{chart, extent, legend};
use eframe::egui::*;
use openmltools::{
    catalog::{Tool, tools},
    lab::*,
};
use std::time::Duration;

#[derive(Clone, Copy)]
pub struct Colors {
    pub bg: Color32,
    pub card: Color32,
    pub rule: Color32,
    pub text: Color32,
    pub dim: Color32,
    pub mint: Color32,
    pub coral: Color32,
    pub blue: Color32,
    pub violet: Color32,
}
impl Colors {
    fn palette(light: bool) -> Self {
        let rgb = Color32::from_rgb;
        if light {
            Self {
                bg: rgb(245, 248, 246),
                card: Color32::WHITE,
                rule: rgb(201, 218, 209),
                text: rgb(23, 47, 40),
                dim: rgb(75, 101, 93),
                mint: rgb(0, 116, 94),
                coral: rgb(186, 68, 33),
                blue: rgb(47, 97, 175),
                violet: rgb(117, 67, 148),
            }
        } else {
            Self {
                bg: rgb(15, 24, 22),
                card: rgb(24, 37, 33),
                rule: rgb(54, 74, 67),
                text: rgb(235, 244, 239),
                dim: rgb(169, 189, 179),
                mint: rgb(121, 226, 199),
                coral: rgb(255, 158, 121),
                blue: rgb(142, 183, 249),
                violet: rgb(215, 173, 248),
            }
        }
    }
    fn apply(self, ui: &mut Ui, light: bool) {
        let mut v = if light {
            Visuals::light()
        } else {
            Visuals::dark()
        };
        v.override_text_color = Some(self.text);
        v.panel_fill = self.bg;
        v.window_fill = self.card;
        v.extreme_bg_color = self.bg;
        v.widgets.inactive.bg_fill = self.rule;
        v.widgets.inactive.weak_bg_fill = self.bg;
        v.widgets.inactive.bg_stroke = Stroke::new(1., self.rule);
        v.widgets.noninteractive.bg_stroke = Stroke::new(1., self.rule);
        v.widgets.hovered.bg_stroke = Stroke::new(1., self.mint);
        v.widgets.hovered.weak_bg_fill = self.rule;
        v.widgets.active.bg_fill = self.mint;
        v.selection.bg_fill = self.mint.gamma_multiply(0.25);
        v.selection.stroke = Stroke::new(1., self.mint);
        v.slider_trailing_fill = true;
        ui.ctx().set_visuals(v.clone());
        ui.visuals_mut().clone_from(&v);
        let style = ui.style_mut();
        style
            .text_styles
            .insert(TextStyle::Body, FontId::proportional(15.));
        style
            .text_styles
            .insert(TextStyle::Button, FontId::proportional(14.5));
        style.spacing.item_spacing = vec2(9., 8.);
        style.spacing.button_padding = vec2(13., 7.);
        style.spacing.interact_size.y = 30.;
    }
    pub fn card(self) -> Frame {
        Frame::new()
            .fill(self.card)
            .stroke(Stroke::new(1., self.rule))
            .corner_radius(10)
            .inner_margin(17)
    }
    pub fn note(self, ui: &mut Ui, s: impl Into<String>) {
        ui.label(RichText::new(s.into()).size(14.).color(self.dim));
    }
    pub fn title(self, ui: &mut Ui, s: &str) {
        ui.label(
            RichText::new(s)
                .size(20.)
                .family(FontFamily::Name("Headings".into()))
                .color(self.text),
        );
    }
    pub fn primary(self, ui: &mut Ui, label: &str) -> bool {
        ui.add(
            Button::new(
                RichText::new(label)
                    .family(FontFamily::Name("Headings".into()))
                    .color(self.bg),
            )
            .fill(self.mint)
            .corner_radius(6),
        )
        .clicked()
    }
}

pub struct Studio {
    pub page: usize,
    pub auto: crate::auto::Auto,
    pub light: bool,
    pub filter: Filter,
    pub pinned: Filter,
    pub scenario: Scenario,
    pub cursor: usize,
    pub playing: bool,
    pub remainder: f32,
    pub reader: Reader,
    pub tools: Vec<Tool>,
    pub guides: std::collections::HashMap<&'static str, crate::guide::Guide>,
    pub tool: usize,
    pub search: String,
    pub reveal_tool: bool,
    pub loss_surface: bool,
    pub input: [i32; 4],
    pub axis: usize,
    pub language: usize,
    pub source: bool,
    pub bench: [i32; 4],
}
impl Default for Studio {
    fn default() -> Self {
        let tools = tools();
        let tool = tools.iter().position(|t| t.id == "kalman").unwrap();
        let input = tools[tool].defaults();
        let pinned = Filter {
            method: 2,
            ..Default::default()
        };
        Self {
            page: 0,
            auto: Default::default(),
            light: false,
            filter: Filter::default(),
            pinned,
            scenario: Scenario::default(),
            cursor: 96,
            playing: false,
            remainder: 0.,
            reader: Reader::default(),
            tools,
            guides: crate::guide::load(),
            tool,
            search: String::new(),
            reveal_tool: true,
            loss_surface: false,
            input,
            axis: 0,
            language: 0,
            source: false,
            bench: [0, 0, -69, 119],
        }
    }
}

pub fn header(ui: &mut Ui, c: Colors, title: &str, detail: &str) {
    ui.add_space(7.);
    ui.label(
        RichText::new(title)
            .size(if ui.available_width() < 800. {
                28.
            } else {
                34.
            })
            .family(FontFamily::Name("Headings".into())),
    );
    c.note(ui, detail);
    ui.add_space(4.);
}
pub fn metrics(ui: &mut Ui, c: Colors, items: [(&str, String, Color32); 4]) {
    ui.separator();
    let cols = if ui.available_width() < 700. { 2 } else { 4 };
    for row in items.chunks(cols) {
        ui.columns(cols, |uis| {
            for (ui, (name, value, color)) in uis.iter_mut().zip(row) {
                ui.spacing_mut().item_spacing.y = 3.;
                c.note(ui, *name);
                ui.label(
                    RichText::new(value)
                        .size(24.)
                        .color(*color)
                        .family(FontFamily::Name("Headings".into())),
                );
            }
        });
    }
    ui.separator();
    ui.add_space(2.);
}
pub fn slider(
    ui: &mut Ui,
    c: Colors,
    label: &str,
    val: &mut f64,
    range: std::ops::RangeInclusive<f64>,
    clr: Color32,
) -> bool {
    let before = *val;
    let label_id = ui
        .horizontal(|ui| {
            let id = ui.label(RichText::new(label).size(14.).color(c.dim)).id;
            ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                ui.visuals_mut().override_text_color = Some(clr);
                ui.add(
                    DragValue::new(val)
                        .range(range.clone())
                        .fixed_decimals(3)
                        .speed(0.005),
                )
                .labelled_by(id);
            });
            id
        })
        .inner;
    *val = bounded(*val, before, &range);
    ui.scope(|ui| {
        ui.spacing_mut().slider_width = ui.available_width() - 2.;
        ui.visuals_mut().selection.bg_fill = clr.gamma_multiply(0.7);
        ui.visuals_mut().widgets.inactive.bg_stroke = Stroke::new(1.7, clr);
        ui.add(
            Slider::new(val, range)
                .clamping(SliderClamping::Edits)
                .show_value(false)
                .step_by(0.001),
        )
        .labelled_by(label_id)
        .changed()
    });
    *val != before
}
fn bounded(value: f64, prior: f64, range: &std::ops::RangeInclusive<f64>) -> f64 {
    if value.is_finite() {
        value.clamp(*range.start(), *range.end())
    } else {
        prior
    }
}
#[test]
fn drawing_controls_preserves_fitted_precision() {
    let mut reader = Reader::default();
    let context = Context::default();
    for _ in 0..3 {
        let mut frame = context.run_ui(RawInput::default(), |ui| {
            let c = Colors::palette(false);
            for w in &mut reader.weights {
                assert!(!slider(ui, c, "Weight", w, 0.0..=8., c.mint));
            }
        });
        frame.textures_delta.clear();
    }
    assert_eq!(reader.weights, reader.fitted);
}
#[test]
fn parameter_edits_are_bounded() {
    for v in [f64::NAN, f64::INFINITY, f64::NEG_INFINITY] {
        assert_eq!(bounded(v, 1., &(0.01..=2.)), 1.);
    }
    assert_eq!(bounded(0., 1., &(0.01..=2.)), 0.01);
    assert_eq!(bounded(5., 1., &(0.01..=2.)), 2.);
}
pub fn split(ui: &mut Ui, ratio: f32, mut render: impl FnMut(&mut Ui, usize)) {
    let width = ui.available_width();
    if width < 890. {
        for i in 0..2 {
            ui.push_id(i, |ui| render(ui, i));
        }
    } else {
        let left = (width - 16.) * ratio;
        ui.horizontal_top(|ui| {
            ui.spacing_mut().item_spacing.x = 16.;
            for (i, w) in [left, width - left - 16.].into_iter().enumerate() {
                ui.allocate_ui_with_layout(vec2(w, 0.), Layout::top_down(Align::Min), |ui| {
                    ui.set_width(w);
                    ui.spacing_mut().item_spacing.x = 8.;
                    render(ui, i);
                });
            }
        });
    }
}

fn change(current: f64, base: f64) -> String {
    if base <= 1e-12 {
        format!("{:+.3} RMSE", current - base)
    } else {
        format!("{:+.1}%", 100. * (current / base - 1.))
    }
}

#[test]
fn perfect_baseline_is_finite() {
    assert_eq!(change(0., 0.), "+0.000 RMSE");
    assert_eq!(change(1., 0.), "+1.000 RMSE");
    assert_eq!(change(0.5, 1.), "-50.0%");
}

impl Studio {
    fn nav(&mut self, ui: &mut Ui, c: Colors) {
        let compact = ui.available_width() < 955.;
        ui.horizontal_wrapped(|ui| {
            let (r, _) = ui.allocate_exact_size(vec2(33., 33.), Sense::hover());
            let p = ui.painter();
            p.rect_filled(r, 8., Color32::from_rgb(23, 78, 65));
            let curve: Vec<_> = (0..=32)
                .map(|i| {
                    let t = i as f32 / 32.;
                    pos2(
                        r.left() + 4. + t * 25.,
                        r.center().y - (t * std::f32::consts::TAU * 1.22 - 0.6).sin() * 6.,
                    )
                })
                .collect();
            p.add(Shape::line(
                curve.clone(),
                Stroke::new(2.3, Color32::from_rgb(142, 240, 210)),
            ));
            p.circle_filled(curve[16], 3., Color32::from_rgb(255, 156, 118));
            if !compact {
                ui.label(
                    RichText::new("OpenMLTools")
                        .size(19.)
                        .family(FontFamily::Name("Headings".into())),
                );
                ui.add_space(20.);
            }
            for (i, name) in ["Signal lab", "Attention", "Tools", "Bench", "Automotive"]
                .iter()
                .enumerate()
            {
                let active = i == self.page;
                let resp = ui.add(
                    Button::new(
                        RichText::new(*name)
                            .size(16.)
                            .family(FontFamily::Name("Headings".into()))
                            .color(if active { c.mint } else { c.dim }),
                    )
                    .frame(false),
                );
                if active {
                    let r = resp.rect;
                    ui.painter()
                        .line_segment([r.left_bottom(), r.right_bottom()], Stroke::new(2., c.mint));
                }
                ui.add_space(6.);
                if resp.clicked() {
                    self.page = i;
                    self.playing = false;
                    self.reveal_tool = true;
                }
            }
            ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                if ui
                    .button(if self.light {
                        "Dark mode"
                    } else {
                        "Light mode"
                    })
                    .clicked()
                {
                    self.light = !self.light;
                }
                if !compact {
                    ui.label(RichText::new("Offline").color(c.dim).size(13.));
                }
            });
        });
        ui.separator();
    }

    fn signal(&mut self, ui: &mut Ui, c: Colors) {
        header(
            ui,
            c,
            "Signal tracking",
            "Filter noisy sensor readings and compare both estimates against the same known signal.",
        );
        let t = trace(self.scenario, self.filter, self.pinned);
        let residual: Vec<_> = t
            .estimate
            .iter()
            .zip(&t.truth)
            .map(|(a, b)| a - b)
            .collect();
        let base_res: Vec<_> = t
            .baseline
            .iter()
            .zip(&t.truth)
            .map(|(a, b)| a - b)
            .collect();
        let base = rmse(&t.baseline, &t.truth);
        let active = rmse(&t.estimate, &t.truth);
        metrics(
            ui,
            c,
            [
                (
                    "Raw RMSE",
                    format!("{:.3}", rmse(&t.observed, &t.truth)),
                    c.text,
                ),
                ("Pinned RMSE", format!("{base:.3}"), c.blue),
                ("Current RMSE", format!("{active:.3}"), c.mint),
                (
                    "Change vs pinned",
                    change(active, base),
                    if active <= base { c.mint } else { c.coral },
                ),
            ],
        );
        split(ui, 0.665, |ui, side| {
            if side == 0 {
                c.card().show(ui, |ui| {
                    ui.set_width(ui.available_width());
                    ui.horizontal_wrapped(|ui| {
                        c.title(ui, "Sensor trace");
                        ui.add_space(8.);
                        legend(ui, "Raw", c.dim);
                        legend(ui, "Truth", c.coral);
                        legend(ui, "Pinned", c.blue);
                        legend(ui, "Current", c.mint);
                    });
                    let bounds = extent(&[&t.observed, &t.truth, &t.estimate, &t.baseline]);
                    let round = (bounds.0.floor(), bounds.1.ceil());
                    if let Some(i) = chart(
                        ui,
                        c,
                        &[
                            (&t.observed, c.dim.gamma_multiply(0.6)),
                            (&t.truth, c.coral),
                            (&t.baseline, c.blue),
                            (&t.estimate, c.mint),
                        ],
                        round,
                        223.,
                        (0, 12),
                        self.cursor,
                    ) {
                        self.cursor = i;
                        self.playing = false;
                    }
                    ui.horizontal_wrapped(|ui| {
                        if c.primary(ui, if self.playing { "Pause" } else { "Play" }) {
                            self.playing = !self.playing;
                        }
                        let i = self.cursor;
                        ui.spacing_mut().slider_width =
                            (ui.available_width() * 0.30).clamp(60., 200.);
                        if ui
                            .add(Slider::new(&mut self.cursor, 0..=SAMPLES - 1).show_value(false))
                            .changed()
                        {
                            self.playing = false;
                        }
                        ui.monospace(format!("{:.2} s", i as f64 / 20.));
                        ui.label(
                            RichText::new(format!("Measured  {:.2}", t.observed[i])).color(c.dim),
                        );
                        ui.label(
                            RichText::new(format!("Estimate  {:.2}", t.estimate[i])).color(c.mint),
                        );
                    });
                    ui.separator();
                    ui.horizontal_wrapped(|ui| {
                        c.title(ui, "Tracking error");
                        c.note(ui, "Estimate minus truth");
                    });
                    let m = base_res
                        .iter()
                        .chain(residual.iter())
                        .map(|v| v.abs())
                        .fold(0.0_f64, f64::max)
                        .ceil()
                        .max(1.);
                    if let Some(i) = chart(
                        ui,
                        c,
                        &[(&base_res, c.blue), (&residual, c.mint)],
                        (-m, m),
                        151.,
                        (0, 12),
                        self.cursor,
                    ) {
                        self.cursor = i;
                        self.playing = false;
                    }
                });
            } else {
                c.card().show(ui, |ui| {
                    ui.set_width(ui.available_width());
                    ui.spacing_mut().item_spacing.y = 5.;
                    c.title(ui, "Filter controls");
                    let w = ui.available_width();
                    ComboBox::from_id_salt("method").width(w).show_index(
                        ui,
                        &mut self.filter.method,
                        3,
                        |i| FILTERS[i],
                    );
                    match self.filter.method {
                        0 => {
                            slider(
                                ui,
                                c,
                                "Process variance",
                                &mut self.filter.process,
                                0.001..=2.,
                                c.mint,
                            );
                            slider(
                                ui,
                                c,
                                "Measurement variance",
                                &mut self.filter.sensor,
                                0.01..=6.,
                                c.violet,
                            );
                        }
                        1 => {
                            slider(
                                ui,
                                c,
                                "Smoothing gain",
                                &mut self.filter.gain,
                                0.01..=1.,
                                c.mint,
                            );
                        }
                        _ => {
                            ui.add(
                                Slider::new(&mut self.filter.window, 1..=36).text("Sample window"),
                            );
                        }
                    }
                    ui.separator();
                    c.title(ui, "Test signal");
                    ComboBox::from_id_salt("signal").width(w).show_index(
                        ui,
                        &mut self.scenario.profile,
                        3,
                        |i| ["Rolling wave", "Step response", "Frequency sweep"][i],
                    );
                    slider(
                        ui,
                        c,
                        "Noise amplitude",
                        &mut self.scenario.noise,
                        0.0..=2.,
                        c.mint,
                    );
                    slider(
                        ui,
                        c,
                        "Impulse strength",
                        &mut self.scenario.impulse,
                        0.0..=2.,
                        c.coral,
                    );
                    ui.separator();
                    let settings = match self.pinned.method {
                        0 => format!("Q {:.3}, R {:.3}", self.pinned.process, self.pinned.sensor),
                        1 => format!("gain {:.3}", self.pinned.gain),
                        _ => format!("{} samples", self.pinned.window),
                    };
                    c.note(
                        ui,
                        format!(
                            "Pinned   ·   {}   ·   {settings}",
                            FILTERS[self.pinned.method]
                        ),
                    );
                    ui.horizontal_wrapped(|ui| {
                        if c.primary(ui, "Pin current") {
                            self.pinned = self.filter;
                        }
                        if ui.button("Reset").clicked() {
                            self.pinned = Filter {
                                method: 2,
                                ..Default::default()
                            };
                            self.filter = Default::default();
                            self.scenario = Default::default();
                            self.cursor = 96;
                            self.playing = false;
                        }
                    });
                });
            }
        });
        c.note(ui,"Both filters use the same synthetic signal. RMSE covers all 241 samples over 12 seconds at 20 Hz.");
    }
}

impl eframe::App for Studio {
    fn ui(&mut self, ui: &mut Ui, _frame: &mut eframe::Frame) {
        let c = Colors::palette(self.light);
        c.apply(ui, self.light);
        if self.playing && self.page == 0 {
            self.remainder += ui.input(|i| i.stable_dt).min(0.1) * 20.;
            self.cursor = (self.cursor + self.remainder as usize) % SAMPLES;
            self.remainder = self.remainder.fract();
            ui.ctx().request_repaint_after(Duration::from_millis(30));
        }
        let pad = if ui.available_width() > 850. { 28 } else { 15 };
        CentralPanel::default()
            .frame(
                Frame::new()
                    .fill(c.bg)
                    .inner_margin(Margin::symmetric(pad, 17)),
            )
            .show(ui, |ui| {
                self.nav(ui, c);
                ScrollArea::vertical()
                    .auto_shrink([false, false])
                    .id_salt(("main", self.page))
                    .show(ui, |ui| {
                        ui.set_width(ui.available_width());
                        match self.page {
                            0 => self.signal(ui, c),
                            1 => self.attention(ui, c),
                            2 => self.explorer(ui, c),
                            4 => self.auto.show(ui, c),
                            _ => self.bench_view(ui, c),
                        }
                        ui.add_space(20.);
                    });
            });
    }
}
