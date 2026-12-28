#![cfg_attr(target_os = "windows", windows_subsystem = "windows")]

fn main() -> eframe::Result {
    let size = [1220., 820.];
    #[cfg(feature = "capture")]
    let size = match std::env::var("LAB_SIZE").as_deref() {
        Ok("compact") => [660., 650.],
        Ok("wide") => [1440., 870.],
        _ => size,
    };
    let options = eframe::NativeOptions {
        viewport: eframe::egui::ViewportBuilder::default()
            .with_inner_size(size)
            .with_min_inner_size([640., 520.])
            .with_drag_and_drop(false),
        ..Default::default()
    };
    eframe::run_native(
        "OpenMLTools",
        options,
        Box::new(|cc| {
            use eframe::egui::{FontData, FontDefinitions, FontFamily};
            let mut f = FontDefinitions::default();
            f.font_data.insert(
                "regular".into(),
                FontData::from_static(include_bytes!("../fonts/Inter-Regular.ttf")).into(),
            );
            f.font_data.insert(
                "semibold".into(),
                FontData::from_static(include_bytes!("../fonts/Inter-SemiBold.ttf")).into(),
            );
            f.families
                .get_mut(&FontFamily::Proportional)
                .unwrap()
                .insert(0, "regular".into());
            let mut bold = f.families[&FontFamily::Proportional].clone();
            bold.insert(0, "semibold".into());
            f.families.insert(FontFamily::Name("Headings".into()), bold);
            cc.egui_ctx.set_fonts(f);
            let app = Box::<ui::Studio>::default();
            #[cfg(feature = "capture")]
            let app = {
                let mut app = app;
                app.page = std::env::var("LAB_PAGE")
                    .ok()
                    .and_then(|v| v.parse().ok())
                    .unwrap_or(0)
                    .min(4);
                app.light = std::env::var_os("LAB_LIGHT").is_some();
                app.source = std::env::var_os("LAB_SOURCE").is_some();
                app.language = std::env::var("LAB_LANGUAGE")
                    .ok()
                    .and_then(|s| s.parse::<usize>().ok())
                    .unwrap_or(0)
                    .min(5);
                if let Ok(id) = std::env::var("LAB_TOOL")
                    && let Some(i) = app.tools.iter().position(|t| t.id == id)
                {
                    app.tool = i;
                    app.input = app.tools[i].defaults();
                    app.axis = app.guides[id.as_str()].first_axis();
                }
                app.loss_surface = std::env::var_os("LAB_SURFACE").is_some();
                app
            };
            Ok(app)
        }),
    )
}

mod auto;
mod guide;
mod plot;
mod surface;
mod ui;
mod views;
