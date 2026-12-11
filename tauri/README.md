# Tauri UI prototype

This folder contains a standalone desktop UI shell built with Rust, Tauri v2, HTML, CSS and Vanilla JavaScript.

## Windows

Requirements: Windows 10 or Windows 11, Rust stable, Microsoft C++ Build Tools and WebView2 Runtime.

Build the executable and NSIS installer:

\`\`\`powershell
cd tauri
cargo install tauri-cli --version "^2" --locked
cargo tauri build --bundles nsis
\`\`\`

The standalone executable is written to \`src-tauri/target/release/twitch-farming.exe\`. The NSIS installer is created in \`src-tauri/target/release/bundle/nsis/\`.

The Rust release profile uses size optimization, link-time optimization, one codegen unit and symbol stripping. The Windows installer downloads the WebView2 bootstrapper only when needed instead of embedding the full runtime.

## Prototype scope

All channel, follower, Drops, rewards, event and account values are local mock data. Navigation, search, card reordering, the two viewing slots, modal channel entry, six-step tutorial, settings controls and synthesized interface sounds are interactive. Authentication, farming, API requests, updates and persistent backend state are not implemented in this prototype.

The original Python application in \`../Twitch Farming/\` remains unchanged and is the design reference.
