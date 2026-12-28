// swift-tools-version: 5.9
import PackageDescription

// Expose the existing macOS helper to SwiftPM and CodeQL autobuild.
// Compiling the helper requires neither a PDF nor a Cargo build.
let package = Package(
    name: "OpenMLToolsReport",
    platforms: [.macOS(.v12)],
    targets: [
        .executableTarget(
            name: "ReportReader",
            path: "engine_physics/rust/src",
            exclude: [
                "core_model.rs", "filling.rs", "learning.rs",
                "main.rs", "paths.rs", "spec.rs",
            ],
            sources: ["pdf.swift"]
        )
    ]
)
