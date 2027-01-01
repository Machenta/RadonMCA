fn main() {
    // The interface is embedded in the program, so rebuild when it changes.
    println!("cargo:rerun-if-changed=ui/dist");
    if !std::path::Path::new("ui/dist/index.html").exists() {
        panic!("Build the interface first: cd ui && npm ci && npm run build");
    }
}
