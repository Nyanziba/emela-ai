//! The lists below are populated from public names only. Read each
//! code and warning flag through the compiled upstream crate.
use emela_driver::code;
use emela_pome::{Manifest, project::PomeError};
use emela_syntax::DiagnosticCode;

fn names(mask: u8) -> Vec<String> {
    ["a", "b", "c", "d"].iter().enumerate()
        .filter(|(bit, _)| mask & (1 << bit) != 0)
        .map(|(_, name)| format!("github.com/acme/{name}"))
        .collect()
}

fn collision(a: u8, b: u8) -> String {
    let mut text = String::from(
        "[pome]\nname = \"github.com/acme/x\"\nversion = \"0.1.0\"\nemela = \"0.29.3\"\n",
    );
    for (section, mask) in [("dependencies", a), ("dev-dependencies", b)] {
        text.push_str(&format!("[{section}]\n"));
        for dep in names(mask).into_iter().rev() {
            text.push_str(&format!("\"{dep}\" = \"v0.1.0\"\n"));
        }
    }
    match Manifest::parse(&text) {
        Ok(m) => {
            assert_eq!(m.dependencies.len(), names(a).len());
            assert_eq!(m.dev_dependencies.len(), names(b).len());
            "- -".to_owned()
        }
        Err(e) => {
            let message = e.to_string();
            let key = message.strip_prefix('`').unwrap()
                .strip_suffix("` is in both [dependencies] and [dev-dependencies]").unwrap();
            let error = PomeError::of_manifest(std::path::Path::new("Pome.toml"), &e);
            let diagnostic = emela_driver::dependency_diagnostic(&error).unwrap();
            assert_eq!(diagnostic.message, message);
            format!("{key} {}", diagnostic.code.unwrap())
        }
    }
}

fn main() {
    let mut labels = Vec::new();
    for variant in [/* SYNTAX */] {
        let kind = if variant.is_warning() { "warning" } else { "error" };
        labels.push(format!("{} {kind}", variant.as_str()));
    }
    for id in [/* DRIVER */] {
        labels.push(format!("{id} constant"));
    }
    labels.sort();
    for label in labels {
        println!("{label}");
    }
    for a in 0..16 {
        for b in 0..16 {
            println!("{a} {b} {}", collision(a, b));
        }
    }
}
