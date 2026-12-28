//! Public APIs of the pinned crates. All graphs, paths and editor data are local.
use emela_driver::{FileSystem, Target};
use emela_lsp::Overlay;
use emela_pome::{SourcePath, Version, mvs::{Requirements, build_list}};
use emela_resolve::{OsFs, is_type_name, to_type_name};
use std::collections::BTreeMap;
use std::{env, fs};

fn names() {
    assert_eq!(to_type_name("http2").unwrap(), to_type_name("http_2").unwrap());
    assert_eq!(to_type_name("json_codec").unwrap().as_str(), "JsonCodec");
    for n in 0..=5 {
        for mut code in 0..5usize.pow(n) {
            let mut s = String::new();
            for _ in 0..n {
                s.push(['A', 'z', '0', '_', 'あ'][code % 5]);
                code /= 5;
            }
            let expected = s.starts_with('A') && s.contains('z') && !s.contains(['_', 'あ']);
            assert_eq!(is_type_name(&s), expected, "{s}");
        }
    }
}

fn targets() {
    for (s, t, lang) in [("js", Target::Js, "js"), ("wasm", Target::Wasm, "wasm"),
                         ("native", Target::Native, "c")] {
        assert_eq!(Target::parse(s), Some(t));
        assert_eq!(t.name(), s);
        assert_eq!(t.language(), lang);
    }
    assert_eq!(Target::default(), Target::Js);
    for s in ["c", "JS", "", "wasmtime", "native "] {
        assert_eq!(Target::parse(s), None);
    }
}

fn overlay() {
    let dir = env::current_dir().unwrap();
    let paths = [dir.join("file_a.emel"), dir.join("file_b.emel")];
    let disk = ["disk a", "disk b"];
    for (path, data) in paths.iter().zip(disk) {
        fs::write(path, data).unwrap();
    }
    // All length-four traces of (first edit, replacement, close) on two paths.
    for mut code in 0..6usize.pow(4) {
        let mut editor = Overlay::new(OsFs);
        let mut expected = disk;
        for _ in 0..4 {
            let i = code % 2;
            let change = (code / 2) % 3;
            if change == 0 {
                editor.remove(&paths[i]);
                expected[i] = disk[i];
            } else {
                expected[i] = if change == 1 { "first" } else { "other" };
                editor.set(paths[i].clone(), expected[i].into());
            }
            code /= 6;
            for (path, want) in paths.iter().zip(expected) {
                assert_eq!(editor.read_to_string(path).unwrap(), want);
            }
        }
    }
}

type Request = (SourcePath, Version);

struct Graph {
    nodes: [Request; 3],
    edges: usize,
    seen: usize,
}

impl Requirements for Graph {
    type Error = ();
    fn requirements(&mut self, p: &SourcePath, v: &Version) -> Result<Vec<Request>, ()> {
        let i = self.nodes.iter().position(|(a,b)| a == p && b == v).unwrap();
        assert_eq!(self.seen & (1 << i), 0, "expanded twice");
        self.seen |= 1 << i;
        Ok(self.subset(self.edges >> (3*i)))
    }
}

impl Graph {
    fn subset(&self, mask: usize) -> Vec<Request> {
        (0..3).filter(|i| mask & (1 << i) != 0).map(|i| self.nodes[i].clone()).collect()
    }
}

fn versions() {
    let req = |name: &str, version| (SourcePath::parse(name).unwrap(), Version::parse(version).unwrap());
    let nodes = [req("example.com/a", "v1.0.0"), req("example.com/a", "v1.1.0"),
                 req("example.com/b", "v1.0.0")];
    for edges in 0..512 {
        let mut graph = Graph { nodes: nodes.clone(), edges, seen: 0 };
        for roots in 0..8 {
            // Three closure rounds suffice for all paths in a graph of size three.
            let mut reach = roots;
            for _ in 0..3 {
                let old = reach;
                for i in 0..3 {
                    if old & (1 << i) != 0 {
                        reach |= (edges >> (3*i)) & 7;
                    }
                }
            }
            let mut want = BTreeMap::new();
            for (name, version) in graph.subset(reach) {
                want.insert(name, version);
            }
            graph.seen = 0;
            let root = graph.subset(roots);
            let got = build_list(&root, &mut graph).unwrap();
            assert_eq!(graph.seen, reach);
            assert_eq!(got, want);
        }
    }
}

fn main() {
    names();
    targets();
    overlay();
    versions();
    println!("Rust public APIs: 3906 names, targets, 1296 editor traces, 4096 dependency graphs");
}
