use crate::{
    guide::{Guide, LANGS, listing},
    plot::{chart, extent, short},
    ui::*,
};
use eframe::egui::*;
use openmltools::{
    catalog::{Group, Tool},
    lab::{Trial, margin},
};

fn label(n: i32) -> &'static str {
    match n {
        -1 => "Negative",
        1 => "Positive",
        _ => "Unknown",
    }
}

fn network(ui: &mut Ui, c: Colors, t: &Trial, weights: [f64; 3], output: &[f64]) {
    let (r, _) = ui.allocate_exact_size(vec2(ui.available_width(), 258.), Sense::hover());
    let p = ui.painter();
    let x = [r.left() + 56., r.center().x, r.right() - 66.];
    let text = |pos, name: &str, col| {
        p.text(
            pos,
            Align2::CENTER_CENTER,
            name,
            FontId::proportional(14.),
            col,
        );
    };
    let node = |pos: Pos2, s: &str, col: Color32| {
        let rect = Rect::from_center_size(pos, vec2(108., 33.));
        p.rect(rect, 8., c.bg, Stroke::new(1.6, col), StrokeKind::Inside);
        text(pos, s, col);
    };
    for (i, n) in ["Signed events", "Attention heads", "Class scores"]
        .iter()
        .enumerate()
    {
        text(pos2(x[i], r.top() + 14.), n, c.dim);
    }
    let heads = [pos2(x[1], r.top() + 92.), pos2(x[1], r.top() + 198.)];
    let out = [
        pos2(x[2], r.top() + 71.),
        pos2(x[2], r.top() + 144.),
        pos2(x[2], r.top() + 217.),
    ];
    let connect = |a: Pos2, b: Pos2, col: Color32, width: f32| {
        let points = [
            a,
            pos2(a.x + 0.62 * (b.x - a.x), a.y),
            pos2(b.x - 0.62 * (b.x - a.x), b.y),
            b,
        ];
        p.add(epaint::CubicBezierShape::from_points_stroke(
            points,
            false,
            Color32::TRANSPARENT,
            Stroke::new(width, col),
        ));
    };
    for (j, &h) in heads.iter().enumerate() {
        for &k in &[0, 2] {
            connect(h, out[k], if j == 0 { c.mint } else { c.violet }, 1.9);
        }
    }
    for (i, &v) in t.events.iter().enumerate() {
        let pos = pos2(
            x[0],
            r.top() + 57. + (i as f32 + 0.1) * 178. / (t.events.len() - 1) as f32,
        );
        let hit = v.abs() == t.query as f64;
        for (j, &h) in heads.iter().enumerate() {
            let col = if j == 0 { c.mint } else { c.violet };
            let active = hit && ((j == 0) == (v > 0.));
            connect(
                pos,
                h,
                if active { col } else { c.rule },
                if active {
                    1. + weights[j] as f32 * 0.6
                } else {
                    1.3
                },
            );
        }
        node(
            pos,
            &format!("CH {}    {}", v.abs(), if v > 0. { "+1" } else { "−1" }),
            if hit { c.coral } else { c.dim },
        );
    }
    node(heads[0], "Positive", c.mint);
    node(heads[1], "Negative", c.violet);
    text(
        heads[0] + vec2(0., 30.),
        &format!("gain {:.3}", weights[0]),
        c.mint,
    );
    text(
        heads[1] + vec2(0., 30.),
        &format!("gain {:.3}", weights[1]),
        c.violet,
    );
    for (j, &pos) in out.iter().enumerate() {
        node(
            pos,
            &format!("{}   {:.2}", ["−1", "?", "+1"][j], output[j]),
            if j as i32 == output[3] as i32 + 1 {
                c.coral
            } else {
                c.dim
            },
        );
    }
}

const LINE_HEIGHT: f32 = 20.;

fn source_panel(ui: &mut Ui, c: Colors, t: &Tool, guide: &Guide, lang: &mut usize) {
    ui.horizontal_wrapped(|ui| {
        for (i, name) in LANGS.iter().enumerate() {
            ui.selectable_value(lang, i, *name);
        }
    });
    let (path, listing) = listing(t, *lang);
    let anchor = guide.lines[*lang];
    let key = Id::new((&t.id, *lang));
    let previous = ui.id().with("last-listing");
    let changed = ui.data_mut(|data| {
        let old = data.get_temp::<Id>(previous);
        data.insert_temp(previous, key);
        old != Some(key)
    });
    let jump = ui
        .horizontal_wrapped(|ui| {
            let function = crate::guide::function_name(listing, *lang, anchor);
            c.note(
                ui,
                format!("{path}   ·   {function}   ·   line {anchor}   ·   read only"),
            );
            ui.button("Show calculation").clicked()
        })
        .inner;

    let mut scroll = ScrollArea::both()
        .id_salt("listing")
        .animated(false)
        .min_scrolled_height(325.)
        .max_height(370.)
        .auto_shrink([false, false]);
    if changed || jump {
        scroll = scroll.scroll_offset(vec2(0., anchor.saturating_sub(6) as f32 * LINE_HEIGHT));
    }
    // Keep the full file selectable as a single text block. A constant row height
    // makes the selected statement land at the same position for all six languages.
    let mut job = text::LayoutJob::default();
    let normal = TextFormat {
        font_id: FontId::monospace(13.),
        line_height: Some(LINE_HEIGHT),
        color: c.text,
        ..Default::default()
    };
    let focus = TextFormat {
        background: c.rule,
        color: c.mint,
        ..normal.clone()
    };
    let mut lines = listing.split_inclusive('\n');
    let offset: usize = lines.by_ref().take(anchor - 1).map(str::len).sum();
    let formula = lines.next().unwrap().trim_end_matches(['\r', '\n']);
    job.append(&listing[..offset], 0., normal.clone());
    job.append(formula, 0., focus);
    job.append(&listing[offset + formula.len()..], 0., normal);
    scroll.show(ui, |ui| {
        ui.add(Label::new(job).extend().selectable(true));
    });
    if *lang == 1
        && let Some(module) = crate::guide::python_module(t)
    {
        ui.collapsing(format!("Related Python module   ·   {}", t.module), |ui| {
            ScrollArea::both()
                .id_salt(&t.module)
                .max_height(300.)
                .show(ui, |ui| {
                    ui.add(
                        Label::new(RichText::new(module).monospace().size(13.))
                            .extend()
                            .selectable(true),
                    );
                });
        });
    }
}

fn number_controls(
    ui: &mut Ui,
    c: Colors,
    inputs: &mut [i32; 4],
    limits: (i32, i32, usize),
    names: &[&str; 4],
) {
    let (lo, hi, dim) = limits;
    for (i, v) in inputs.iter_mut().take(dim).enumerate() {
        if names[i] == "-" {
            continue;
        }
        ui.horizontal(|ui| {
            let label = ui.add_sized(
                [143., 24.],
                Label::new(RichText::new(names[i]).color(c.dim)),
            );
            ui.spacing_mut().slider_width = (ui.available_width() - 75.).max(55.);
            ui.add(Slider::new(v, lo..=hi)).labelled_by(label.id);
        });
    }
}

impl Studio {
    pub fn attention(&mut self, ui: &mut Ui, c: Colors) {
        header(
            ui,
            c,
            "Attention reader",
            "Ask for one channel. Missing or contradictory evidence should produce an unknown answer.",
        );
        let r = &mut self.reader;
        metrics(
            ui,
            c,
            [
                ("Trained log loss", format!("{:.5}", r.trained_loss), c.blue),
                ("Edited log loss", format!("{:.5}", r.loss), c.mint),
                (
                    "Wrong answers",
                    format!("{} / {}", r.errors, r.trials.len()),
                    c.text,
                ),
                (
                    "Accuracy",
                    format!(
                        "{:.2}%",
                        100. * (1. - r.errors as f64 / r.trials.len() as f64)
                    ),
                    if r.errors == 0 { c.mint } else { c.coral },
                ),
            ],
        );
        split(ui, 0.64, |ui, side| {
            c.card().show(ui,|ui|{
                ui.set_width(ui.available_width());
                if side==0 {
                    ui.horizontal_wrapped(|ui|{
                        ui.selectable_value(&mut self.loss_surface, false, "One question");
                        ui.selectable_value(&mut self.loss_surface, true, "Loss surface");
                        if self.loss_surface {return;}
                        ui.separator();
                        for (pattern,name) in [("missing","Missing"),("repeat","Repeated"),("conflict","Conflicting")] {
                            if ui.selectable_label(r.trials[r.index].pattern==pattern,name).clicked(){r.select(pattern);}
                        }
                    });
                    if self.loss_surface {
                        crate::surface::show(ui, c, r);
                        return;
                    }
                    ui.horizontal_wrapped(|ui|{
                        if ui.button("Previous").clicked(){r.index=(r.index+r.trials.len()-1)%r.trials.len();}
                        if ui.button("Next").clicked(){r.index=(r.index+1)%r.trials.len();}
                        ui.add(Slider::new(&mut r.index,0..=r.trials.len()-1).show_value(false));
                        c.note(ui,format!("{} of {}",r.index+1,r.trials.len()));
                    });
                    let trial=&r.trials[r.index];
                    let out=r.predict();
                    network(ui,c,trial,r.weights,&out);
                    ui.separator();
                    ui.horizontal_wrapped(|ui|{
                        ui.label(RichText::new(format!("Query  CH {}",trial.query)).color(c.coral).family(FontFamily::Name("Headings".into())));
                        ui.label(format!("Expected   {}",label(trial.label)));
                        ui.label(RichText::new(format!("Predicted   {}",label(out[3] as i32))).color(if out[3] as i32==trial.label {c.mint}else{c.coral}).family(FontFamily::Name("Headings".into())));
                    });
                    c.note(ui,"Lines highlight matching signed events. The null token and fixed score coefficients are omitted.");
                }else {
                    c.title(ui,"Model weights");
                    c.note(ui,"Change one gain to recompute every held-out question.");
                    let mut changed=false;
                    for (j,(name,col)) in [("Positive gain",c.mint),("Negative gain",c.violet),("Unknown bias",c.coral)].into_iter().enumerate(){
                        changed |= slider(ui,c,name,&mut r.weights[j],0.0..=8.,col);
                    }
                    ui.separator();
                    ui.horizontal_wrapped(|ui|{
                        if c.primary(ui,"Restore trained"){r.weights=r.fitted;changed=true;}
                        if ui.button("Zero gains").clicked(){r.weights[0]=0.;r.weights[1]=0.;changed=true;}
                    });
                    if changed {r.update();}
                    c.note(ui,"Zero gains removes the advantage of a matching key. The null token keeps its trained-rule score.");
                }
            });
        });
        c.note(ui,"Seed 7   /   Three learned parameters   /   Eight held-out assignments   /   Loss in nats");
    }

    pub fn explorer(&mut self, ui: &mut Ui, c: Colors) {
        header(
            ui,
            c,
            "Tool explorer",
            "Explore 42 foundations and 117 study examples. Change the inputs or read the six language implementations.",
        );
        split(ui, 0.30, |ui, side| {
            c.card().show(ui, |ui| {
                ui.set_width(ui.available_width());
                if side == 0 {
                    let edit = ui.add(
                        TextEdit::singleline(&mut self.search)
                            .hint_text("Search name, ID or family")
                            .char_limit(80)
                            .desired_width(f32::INFINITY),
                    );
                    let search = self.search.trim().to_lowercase();
                    self.reveal_tool |= edit.changed();
                    let matching = |t: &&Tool| {
                        search.is_empty()
                            || t.id.contains(&search)
                            || t.name.to_lowercase().contains(&search)
                            || t.family.to_lowercase().contains(&search)
                    };
                    let count = self.tools.iter().filter(matching).count();
                    if edit.lost_focus()
                        && ui.input(|i| i.key_pressed(Key::Enter))
                        && let Some(i) = self.tools.iter().position(|t| matching(&t))
                    {
                        self.tool = i;
                        self.input = self.tools[i].defaults();
                        self.axis = self.guides[self.tools[i].id.as_str()].first_axis();
                        self.reveal_tool = true;
                    }
                    let reveal = std::mem::take(&mut self.reveal_tool);
                    ui.horizontal(|ui| {
                        c.note(ui, format!("{count} of {} tools", self.tools.len()));
                        if !search.is_empty() && ui.button("Clear").clicked() {
                            self.search.clear();
                            self.reveal_tool = true;
                        }
                    });
                    if count == 0 {
                        c.note(ui, "No matching tools. Try a family such as “Geometry”.");
                    }
                    let height = if ui.available_width() > 450. {
                        160.
                    } else {
                        477.
                    };
                    let mut list = ScrollArea::vertical().id_salt("tool-list");
                    // Start at the selected tool even during the first layout pass.
                    // Leave the scroll position alone while browsing.
                    let row = 30.;
                    if reveal {
                        let mut y = 0.;
                        let mut family = "";
                        let mut offset = 0.;
                        for (i, t) in self.tools.iter().enumerate().filter(|(_, t)| matching(t)) {
                            if family != t.family {
                                family = &t.family;
                                y += row + ui.spacing().item_spacing.y;
                            }
                            if i == self.tool {
                                offset = (y + (row - height) * 0.5).max(0.);
                                break;
                            }
                            y += row + ui.spacing().item_spacing.y;
                        }
                        list = list.vertical_scroll_offset(offset);
                    }
                    list.animated(false)
                        .min_scrolled_height(height)
                        .max_height(height)
                        .auto_shrink([false, true])
                        .show(ui, |ui| {
                            let mut family = "";
                            for (i, t) in self.tools.iter().enumerate().filter(|(_, t)| matching(t))
                            {
                                if family != t.family {
                                    family = &t.family;
                                    ui.allocate_ui_with_layout(
                                        vec2(ui.available_width(), row),
                                        Layout::left_to_right(Align::Center),
                                        |ui| {
                                            ui.label(
                                                RichText::new(family.to_uppercase())
                                                    .size(12.)
                                                    .family(FontFamily::Name("Headings".into()))
                                                    .color(c.mint),
                                            );
                                        },
                                    );
                                }
                                let resp = ui
                                    .add_sized(
                                        [ui.available_width(), row],
                                        Button::selectable(i == self.tool, "")
                                            .left_text(&t.name)
                                            .truncate(),
                                    )
                                    .on_hover_text(&t.name);
                                if resp.clicked() {
                                    self.tool = i;
                                    self.input = t.defaults();
                                    self.axis = self.guides[self.tools[i].id.as_str()].first_axis();
                                }
                            }
                        });
                } else {
                    let t = &self.tools[self.tool];
                    ui.horizontal_wrapped(|ui| {
                        ui.selectable_value(&mut self.source, false, "Experiment");
                        ui.selectable_value(&mut self.source, true, "Source");
                        c.note(ui, &t.family);
                    });
                    c.title(ui, &t.name);
                    let guide = &self.guides[t.id.as_str()];
                    if t.id == "kalman" {
                        c.note(ui, "Read observations in order. The process and measurement variances are both 1.");
                    } else {
                        c.note(ui, &t.operation);
                    }
                    if self.source {
                        source_panel(ui, c, t, guide, &mut self.language);
                        return;
                    }
                    let labels = &guide.inputs;
                    let limits = t.limits();
                    let symbols = if matches!(t.group, Group::Signals | Group::Edge | Group::Rl) {
                        ["a", "b", "c", "d"]
                    } else {
                        ["x", "y", "z", ""]
                    };
                    let names = std::array::from_fn::<_, 4, _>(|i| {
                        if labels[i] == "-" { String::from("-") } else { format!("{}  ·  {}", symbols[i], labels[i]) }
                    });
                    number_controls(ui, c, &mut self.input, limits, &names.each_ref().map(String::as_str));
                    ui.horizontal_wrapped(|ui| {
                        let value = t
                            .values(self.input)
                            .into_iter()
                            .map(short)
                            .collect::<Vec<_>>()
                            .join("   /   ");
                        ui.label(
                            RichText::new(format!("{}   {value}", guide.output))
                                .color(c.mint)
                                .size(20.)
                                .family(FontFamily::Name("Headings".into())),
                        );
                        if ui.button("Reset inputs").clicked() {
                            self.input = t.defaults();
                        }
                    });
                    ui.separator();
                    ui.horizontal_wrapped(|ui| {
                        c.note(ui, "Sweep one input");
                        for (i, name) in labels.iter().enumerate().take(limits.2) {
                            if *name != "-" {
                                ui.selectable_value(&mut self.axis, i, *name);
                            }
                        }
                        if t.values(self.input).len() > 1 {
                            c.note(ui, "First output shown");
                        }
                    });
                    let curve = t.sweep(self.input, self.axis);
                    if let Some(i) = chart(
                        ui,
                        c,
                        &[(&curve, c.mint)],
                        extent(&[&curve]),
                        144.,
                        (limits.0, limits.1),
                        (self.input[self.axis] - limits.0) as usize,
                    ) {
                        self.input[self.axis] = limits.0 + i as i32;
                    }
                    c.note(ui, &t.test);
                    ui.add(
                        Label::new(
                            RichText::new(format!("Reference   {}", t.reference))
                                .color(c.dim)
                                .size(13.),
                        )
                        .wrap()
                        .selectable(true),
                    );
                }
            });
        });
    }

    pub fn bench_view(&mut self, ui: &mut Ui, c: Colors) {
        header(
            ui,
            c,
            "Quantization bench",
            "Move the signed inputs across the boundary of a two-species Iris classifier. Positive margins predict virginica.",
        );
        let (a, b) = margin(self.bench);
        let class = |yes| if yes { "Virginica" } else { "Versicolor" };
        metrics(
            ui,
            c,
            [
                ("Exact margin · mm²", format!("{a:.5}"), c.text),
                ("Exact decision", class(a > 0.).into(), c.blue),
                ("Integer margin", b.to_string(), c.text),
                (
                    "Integer decision",
                    class(b > 0).into(),
                    if (a > 0.) != (b > 0) { c.coral } else { c.mint },
                ),
            ],
        );
        split(ui, 0.6, |ui, side| {
            c.card().show(ui,|ui|{
                ui.set_width(ui.available_width());
                if side==0 {
                    c.title(ui,"Decision boundary");
                    c.note(ui,"Centered petal length and width in mm. Click the plot to select an input pair.");
                    let width=ui.available_width();
                    let (rect,response)=ui.allocate_exact_size(vec2(width,276.),Sense::click_and_drag());
                    let grid=Rect::from_min_max(rect.min+vec2(34.,8.),rect.max-vec2(18.,29.));
                    let p=ui.painter().with_clip_rect(grid);
                    p.rect_filled(grid,0.,c.blue.gamma_multiply(0.11));
                    let pos=|z:f32,w:f32|pos2(grid.left()+(z+128.)/255.*grid.width(),grid.bottom()-(w+128.)/255.*grid.height());
                    let [aa,bb,z,w]=self.bench;
                    let y1=|x:f32| (161.-65.*aa as f32-27.*bb as f32-127.*x)/75.;
                    let shape=[pos(-128.,y1(-128.)),pos(127.,y1(127.)),pos(127.,1024.),pos(-128.,1024.)];
                    p.add(Shape::convex_polygon(shape.to_vec(),c.mint.gamma_multiply(0.16),Stroke::NONE));
                    for v in [-128.,-64.,0.,64.,127.] {
                        p.line_segment([pos(v,-128.),pos(v,127.)],Stroke::new(1.,c.rule));
                        p.line_segment([pos(-128.,v),pos(127.,v)],Stroke::new(1.,c.rule));
                        for (anchor,point) in [(Align2::CENTER_TOP,pos(v,-128.)+vec2(0.,5.)),(Align2::RIGHT_CENTER,pos(-128.,v)-vec2(4.,0.))] {
                            ui.painter().text(point,anchor,format!("{v}"),FontId::monospace(11.),c.dim);
                        }
                    }
                    p.line_segment([pos(-128.,y1(-128.)),pos(127.,y1(127.))],Stroke::new(2.,c.mint));
                    for x in -128..=127 {
                        let near=y1(x as f32).round() as i32;
                        for y in (near-3).max(-128)..=(near+3).min(127) {
                            let (exact,int)=margin([aa,bb,x,y]);
                            if (exact>0.)!=(int>0) {p.circle_filled(pos(x as f32,y as f32),3.,c.coral);}
                        }
                    }
                    let focus=pos(z as f32,w as f32);
                    p.circle_stroke(focus,7.,Stroke::new(2.5,c.text));
                    if (response.dragged() || response.clicked()) && let Some(pt)=response.interact_pointer_pos() {
                        self.bench[2]=((pt.x-grid.left())/grid.width()*255.-128.).round().clamp(-128.,127.) as i32;
                        self.bench[3]=((grid.bottom()-pt.y)/grid.height()*255.-128.).round().clamp(-128.,127.) as i32;
                    }
                    c.note(ui,"Mint shows the integer boundary. Coral points change class after rounding. The ring marks your input.");
                    ui.separator();
                    c.title(ui,"Recorded board sweeps");
                    for (board,n) in [("ESP32 · Xtensa",10751),("Nano R4 · Cortex-M4",8708)] {
                        ui.horizontal_wrapped(|ui|{ui.label(board);ui.label(RichText::new(format!("{n} cycles / 256 scores")).color(c.mint));});
                    }
                    c.note(ui,"Median batch cycles including loop overhead. Three sweeps per board. No live USB connection.");
                }else{
                    c.title(ui,"Inputs");
                    c.note(ui,"Subtract (60, 30, 50, 15) mm from the four flower measurements before scoring.");
                    number_controls(ui,c,&mut self.bench,(-128,127,4),&["Sepal length","Sepal width","Petal length","Petal width"]);
                    ui.horizontal_wrapped(|ui|{
                        if c.primary(ui,"Next mismatch") {
                            let start=(self.bench[2]+128)*256+self.bench[3]+128;
                            for i in 1..=65536 {
                                let n=(start+i)%65536;
                                let test=[0,0,n/256-128,n%256-128];
                                let (real,int)=margin(test);
                                if (real>0.)!=(int>0) { self.bench=test;break; }
                            }
                        }
                        if ui.button("Reset").clicked(){self.bench=[0,0,-69,119];}
                    });
                    ui.separator();
                    c.title(ui,"What changed?");
                    c.note(ui,"The two classifiers agreed on all 100 held-out flowers. With both sepal inputs fixed at zero, 12 of 65,536 synthetic pairs changed class.");
                    c.note(ui,"Next mismatch restores both sepal inputs to zero. These stress-test inputs can be outside the range of real flowers.");
                }
            });
        });
    }
}
