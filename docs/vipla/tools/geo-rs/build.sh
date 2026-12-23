#!/bin/bash
# Dựng thư viện vào env/ (không ghi ra ngoài dự án)
cd "$(dirname "$0")"; R="$(cd ../../../.. && pwd -W)/env/tools/rust"
export RUSTUP_HOME="$R/rustup" CARGO_HOME="$R/cargo" CARGO_TARGET_DIR="$R/target" RUSTFLAGS="-C target-cpu=native"
"$R/cargo/bin/cargo.exe" build --release "$@" && cp "$R/target/release/vipla_geo.dll" "$R/vipla_geo.dll" && echo "$R/vipla_geo.dll"
