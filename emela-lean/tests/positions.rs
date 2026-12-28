//! Exercise position conversion in the actual driver and language server.
use emela_driver::SourceDb;
use std::io::{self, BufRead};

fn main() {
    let mut db = SourceDb::new();
    for line in io::stdin().lock().lines() {
        let text = line.unwrap()
            .replace("\\n", "\n").replace("\\r", "\r").replace("\\t", "\t");
        let id = db.add("fixture.emel", text.as_str());
        let source = &db[id];
        let mut rows = Vec::new();
        for offset in text.char_indices().map(|(byte, _)| byte).chain([text.len()]) {
            let at = source.line_col((offset as u32).into());
            let pos = emela_lsp::position(source.line_index(), (offset as u32).into());
            assert_eq!(pos.line, at.line);
            let earlier = &text[offset - at.col as usize..offset];
            rows.push(format!("{offset},{},{},{},{},{}", at.line, at.col, pos.character,
                              at.line + 1, earlier.chars().count() + 1));
        }
        assert_eq!(emela_lsp::position(source.line_index(), u32::MAX.into()),
                   emela_lsp::position(source.line_index(), (text.len() as u32).into()));
        println!("{}", rows.join(" "));
    }
}
