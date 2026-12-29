# コンパイラと同梱ライブラリ

[仕様](SPEC.md) · [証明一覧](PAIRS.md) · [全ファイルTSV](files.tsv)

`crates/` 配下の追跡ファイル 2340 件を調査。14 クレートのうち `src`、`lib`、`wit`、`data`、`build.rs` の 488 件を実装側の一覧に載せた。
実装の 94 ファイルに対応を付けた。リンクの有無はファイル全体の証明の可否を示さない。
仕様名への言及は検索の手がかりに限る。テストやメタデータもTSVに収録した。

| クレート | 担当 | 実装ファイル | 対応あり | 全ファイル |
|---|---|---:|---:|---:|
| [emela-cli](#emela-cli) | コマンドライン | 4 | 2 | 46 |
| [emela-codegen-c](#emela-codegen-c) | C出力・ランタイム | 17 | 4 | 469 |
| [emela-codegen-js](#emela-codegen-js) | JavaScript出力・ランタイム | 14 | 5 | 108 |
| [emela-codegen-wasm](#emela-codegen-wasm) | WASM出力・ランタイム | 70 | 6 | 101 |
| [emela-core](#emela-core) | 中間表現・最適化・同梱ライブラリ | 141 | 30 | 210 |
| [emela-driver](#emela-driver) | ビルド・診断・実行制御 | 67 | 10 | 371 |
| [emela-fmt](#emela-fmt) | 整形 | 5 | 1 | 109 |
| [emela-lir](#emela-lir) | 低水準の中間表現・所有権 | 49 | 4 | 100 |
| [emela-lsp](#emela-lsp) | 言語サーバー | 7 | 3 | 17 |
| [emela-playground](#emela-playground) | ブラウザ向けAPI | 1 | 1 | 6 |
| [emela-pome](#emela-pome) | パッケージ管理 | 22 | 3 | 31 |
| [emela-resolve](#emela-resolve) | モジュール・名前解決 | 18 | 6 | 85 |
| [emela-syntax](#emela-syntax) | 字句・構文・診断 | 28 | 8 | 253 |
| [emela-types](#emela-types) | 型・効果・網羅性 | 45 | 11 | 434 |

## emela-cli

| 実装 | 対応 | 本文に現れる仕様名 |
|---|---|---|
| [`build.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-cli/build.rs) | 未着手 |  |
| [`src/main.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-cli/src/main.rs) | [format](PAIRS.md#format) · [manifest-code](PAIRS.md#manifest-code) · [targets](PAIRS.md#targets) | `cmd` `cmd.build` `cmd.compiler` `cmd.doctor` `cmd.lib-dir` `cmd.lint` `cmd.profile` `cmd.test` `cmd.test.output` `cmd.test.reporter` `lsp.bundled-source` `test` |
| [`src/pome.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-cli/src/pome.rs) | [manifest-code](PAIRS.md#manifest-code) · [manifest-overlap](PAIRS.md#manifest-overlap) | `test` |
| [`src/progress.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-cli/src/progress.rs) | 未着手 | `test` |

## emela-codegen-c

| 実装 | 対応 | 本文に現れる仕様名 |
|---|---|---|
| [`src/check.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/check.rs) | 未着手 | `ext.boundary` `target.native.unsupported` |
| [`src/emela.h`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela.h) | 未着手 |  |
| [`src/emela_runtime.c`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.c) | [array-bounds](PAIRS.md#array-bounds) · [array-update](PAIRS.md#array-update) · [checked-arithmetic](PAIRS.md#checked-arithmetic) · [main](PAIRS.md#main) · [search-targets](PAIRS.md#search-targets) | `api.std.array` `api.std.bytes` `api.std.process` `dyn.error` `ext.boundary` `target.native.export` `target.native.run` `task.cause` |
| [`src/emela_runtime.h`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h) | [backend-words](PAIRS.md#backend-words) · [index-expression](PAIRS.md#index-expression) · [pipeline](PAIRS.md#pipeline) · [search-targets](PAIRS.md#search-targets) · [text-expression](PAIRS.md#text-expression) | `api.std.array` `api.std.bytes` `api.std.process` `api.uint` `api.uint64` `api.uint8` `cmd.profile` `cmd.test.output` `target.native.cc` `target.native.export` `task.interrupt` |
| [`src/emela_unicode.inc`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_unicode.inc) | 未着手 |  |
| [`src/emela_unicode_tables.h`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_unicode_tables.h) | 未着手 |  |
| [`src/emit/builtin.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emit/builtin.rs) | [checked-arithmetic](PAIRS.md#checked-arithmetic) | `api.std.array` |
| [`src/emit/entry.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emit/entry.rs) | 未着手 | `cmd.test.output` `ext.boundary` `target.native.export` |
| [`src/emit/external.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emit/external.rs) | 未着手 | `ext.boundary` |
| [`src/emit/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emit/mod.rs) | [backend-words](PAIRS.md#backend-words) · [index-expression](PAIRS.md#index-expression) · [pipeline](PAIRS.md#pipeline) · [search-targets](PAIRS.md#search-targets) · [text-expression](PAIRS.md#text-expression) | `target.native.export` |
| [`src/emit/value.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emit/value.rs) | 未着手 |  |
| [`src/layout.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/layout.rs) | 未着手 | `target.unspecified` `test` |
| [`src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/lib.rs) | 未着手 | `cmd.profile` `ext.boundary` `target.native` `target.native.cc` `target.native.export` `target.unspecified` `test.assert` |
| [`src/merge.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/merge.rs) | 未着手 | `cmd.profile` `test` |
| [`src/names.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/names.rs) | 未着手 | `test` |
| [`src/symbols.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/symbols.rs) | 未着手 | `cmd.profile` `test` |
| [`src/writer.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/writer.rs) | 未着手 | `test` |

## emela-codegen-js

| 実装 | 対応 | 本文に現れる仕様名 |
|---|---|---|
| [`src/emit.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit.rs) | [backend-words](PAIRS.md#backend-words) · [index-expression](PAIRS.md#index-expression) · [pipeline](PAIRS.md#pipeline) · [search-targets](PAIRS.md#search-targets) · [structural-self](PAIRS.md#structural-self) · [text-expression](PAIRS.md#text-expression) | `fn.operator` `target.js.module` `task.queue` `test` `trait.builtin` |
| [`src/emit/assert.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit/assert.rs) | 未着手 | `test.assert` |
| [`src/emit/builtins.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit/builtins.rs) | [checked-arithmetic](PAIRS.md#checked-arithmetic) | `test` |
| [`src/emit/effects.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit/effects.rs) | [release-suspension](PAIRS.md#release-suspension) | `effect` `ext.boundary` `lib.http-service` `target.js.external` `target.js.module` `target.js.value` `test` |
| [`src/emit/equality.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit/equality.rs) | [shared-self](PAIRS.md#shared-self) · [structural-self](PAIRS.md#structural-self) | `test` `trait.builtin` |
| [`src/emit/errors.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit/errors.rs) | 未着手 | `error.escape` |
| [`src/emit/fiber.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit/fiber.rs) | 未着手 |  |
| [`src/emit/floats.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit/floats.rs) | 未着手 |  |
| [`src/emit/suspend.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit/suspend.rs) | 未着手 | `task.basic` `task.interrupt` |
| [`src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/lib.rs) | 未着手 | `target.js.module` |
| [`src/runtime.mjs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs) | [array-bounds](PAIRS.md#array-bounds) · [array-update](PAIRS.md#array-update) · [backend-words](PAIRS.md#backend-words) · [checked-arithmetic](PAIRS.md#checked-arithmetic) · [index-expression](PAIRS.md#index-expression) · [main](PAIRS.md#main) · [pipeline](PAIRS.md#pipeline) · [rounding](PAIRS.md#rounding) · [search-targets](PAIRS.md#search-targets) · [shared-self](PAIRS.md#shared-self) · [structural-self](PAIRS.md#structural-self) · [text-expression](PAIRS.md#text-expression) | `api.std.array` `api.std.bytes` `api.std.process` `api.uint` `api.uint64` `api.uint8` `cmd.build` `effect.handler` `effect.state` `lib.http-service` `target.impl-hint` `target.js.module` `target.js.value` |
| [`src/serve.mjs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/serve.mjs) | 未着手 | `lib.http-service` `target.js.module` |
| [`src/test_runner.mjs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/test_runner.mjs) | 未着手 | `api.std.process` |
| [`src/test_runner.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/test_runner.rs) | 未着手 | `cmd.test.outcome` `cmd.test.output` `target.js.host` `test` `test.assert` `test.command` |

## emela-codegen-wasm

| 実装 | 対応 | 本文に現れる仕様名 |
|---|---|---|
| [`data/unicode/.gitattributes`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/data/unicode/.gitattributes) | 未着手 |  |
| [`data/unicode/17.0.0/GraphemeBreakProperty.txt`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/data/unicode/17.0.0/GraphemeBreakProperty.txt) | 未着手 |  |
| [`data/unicode/17.0.0/GraphemeBreakTest.txt`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/data/unicode/17.0.0/GraphemeBreakTest.txt) | 未着手 |  |
| [`data/unicode/17.0.0/InCB.txt`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/data/unicode/17.0.0/InCB.txt) | 未着手 |  |
| [`data/unicode/17.0.0/LICENSE.txt`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/data/unicode/17.0.0/LICENSE.txt) | 未着手 |  |
| [`data/unicode/17.0.0/README.md`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/data/unicode/17.0.0/README.md) | 未着手 |  |
| [`data/unicode/17.0.0/emoji-data.txt`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/data/unicode/17.0.0/emoji-data.txt) | 未着手 |  |
| [`src/check/external.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/check/external.rs) | 未着手 |  |
| [`src/check/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/check/mod.rs) | 未着手 |  |
| [`src/component.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/component.rs) | 未着手 |  |
| [`src/emit/bodies.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/bodies.rs) | 未着手 |  |
| [`src/emit/builtins.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/builtins.rs) | [checked-arithmetic](PAIRS.md#checked-arithmetic) |  |
| [`src/emit/external.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/external.rs) | 未着手 |  |
| [`src/emit/imports.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/imports.rs) | 未着手 |  |
| [`src/emit/layout.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/layout.rs) | 未着手 |  |
| [`src/emit/lower.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/lower.rs) | [backend-words](PAIRS.md#backend-words) · [index-expression](PAIRS.md#index-expression) · [pipeline](PAIRS.md#pipeline) · [search-targets](PAIRS.md#search-targets) · [text-expression](PAIRS.md#text-expression) | `dyn.suspend` `fn.operator` |
| [`src/emit/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/mod.rs) | 未着手 | `api.std.process` `effect.escape` `grammar.decl` `target.wasm.output` |
| [`src/emit/runtime/alloc.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/alloc.rs) | 未着手 |  |
| [`src/emit/runtime/array.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/array.rs) | [array-bounds](PAIRS.md#array-bounds) · [search-targets](PAIRS.md#search-targets) | `api.std.array` |
| [`src/emit/runtime/constant.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/constant.rs) | 未着手 |  |
| [`src/emit/runtime/defect.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/defect.rs) | 未着手 |  |
| [`src/emit/runtime/kernel.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/kernel.rs) | 未着手 |  |
| [`src/emit/runtime/launch.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/launch.rs) | 未着手 |  |
| [`src/emit/runtime/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/mod.rs) | 未着手 |  |
| [`src/emit/runtime/number/float/display.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/float/display.rs) | 未着手 |  |
| [`src/emit/runtime/number/float/limbs.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/float/limbs.rs) | 未着手 |  |
| [`src/emit/runtime/number/float/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/float/mod.rs) | 未着手 | `target.number` `trait.builtin` |
| [`src/emit/runtime/number/float/parse.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/float/parse.rs) | 未着手 |  |
| [`src/emit/runtime/number/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/mod.rs) | 未着手 |  |
| [`src/emit/runtime/number/numeric.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs) | [backend-words](PAIRS.md#backend-words) · [index-expression](PAIRS.md#index-expression) · [pipeline](PAIRS.md#pipeline) · [search-targets](PAIRS.md#search-targets) · [text-expression](PAIRS.md#text-expression) |  |
| [`src/emit/runtime/number/option.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/option.rs) | [checked-arithmetic](PAIRS.md#checked-arithmetic) |  |
| [`src/emit/runtime/number/unsigned.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/unsigned.rs) | 未着手 | `api.uint` `api.uint64` `api.uint8` |
| [`src/emit/runtime/protocol.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/protocol.rs) | 未着手 | `api.std.process` `dyn.error` `task.group` `test.command` `trait.builtin` |
| [`src/emit/runtime/text/ascii.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/text/ascii.rs) | 未着手 |  |
| [`src/emit/runtime/text/bytes.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/text/bytes.rs) | 未着手 | `api.std.bytes` |
| [`src/emit/runtime/text/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/text/mod.rs) | 未着手 |  |
| [`src/emit/runtime/text/show.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/text/show.rs) | 未着手 |  |
| [`src/emit/runtime/text/string.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/text/string.rs) | 未着手 |  |
| [`src/emit/runtime/text/unicode.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/text/unicode.rs) | 未着手 | `test` |
| [`src/emit/runtime/text/unicode_tables.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/text/unicode_tables.rs) | 未着手 |  |
| [`src/emit/runtime/wasi/args.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/wasi/args.rs) | 未着手 | `api.std.process` |
| [`src/emit/runtime/wasi/canon.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/wasi/canon.rs) | 未着手 |  |
| [`src/emit/runtime/wasi/clock.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/wasi/clock.rs) | 未着手 |  |
| [`src/emit/runtime/wasi/console.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/wasi/console.rs) | 未着手 | `api.std.process` |
| [`src/emit/runtime/wasi/env.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/wasi/env.rs) | 未着手 |  |
| [`src/emit/runtime/wasi/fs/dir.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/wasi/fs/dir.rs) | 未着手 |  |
| [`src/emit/runtime/wasi/fs/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/wasi/fs/mod.rs) | 未着手 |  |
| [`src/emit/runtime/wasi/fs/ops.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/wasi/fs/ops.rs) | 未着手 |  |
| [`src/emit/runtime/wasi/fs/stream.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/wasi/fs/stream.rs) | 未着手 |  |
| [`src/emit/runtime/wasi/host.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/wasi/host.rs) | 未着手 | `api.std.process` |
| [`src/emit/runtime/wasi/http.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/wasi/http.rs) | 未着手 | `lib.http-service` `target.wasm.output` |
| [`src/emit/runtime/wasi/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/wasi/mod.rs) | 未着手 |  |
| [`src/emit/runtime/wasi/random.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/wasi/random.rs) | 未着手 |  |
| [`src/emit/runtime/wasi/tcp.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/wasi/tcp.rs) | 未着手 | `ext.decl` |
| [`src/emit/runtimeop.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtimeop.rs) | 未着手 |  |
| [`src/emit/statics.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/statics.rs) | 未着手 | `api.std.array` |
| [`src/emit/suspend.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/suspend.rs) | 未着手 |  |
| [`src/emit/values.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/values.rs) | 未着手 | `target.unspecified` `test` |
| [`src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/lib.rs) | 未着手 | `cmd.test.outcome` `cmd.test.output` `lib.http-service` `target.wasm.external` `target.wasm.output` `test.assert` |
| [`src/std_host.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/std_host.rs) | [main](PAIRS.md#main) | `target.wasm.output` |
| [`wit/LICENSE`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/wit/LICENSE) | 未着手 |  |
| [`wit/README.md`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/wit/README.md) | 未着手 |  |
| [`wit/deps/cli.wit`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/wit/deps/cli.wit) | 未着手 |  |
| [`wit/deps/clocks.wit`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/wit/deps/clocks.wit) | 未着手 |  |
| [`wit/deps/filesystem.wit`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/wit/deps/filesystem.wit) | 未着手 |  |
| [`wit/deps/http.wit`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/wit/deps/http.wit) | 未着手 |  |
| [`wit/deps/random.wit`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/wit/deps/random.wit) | 未着手 |  |
| [`wit/deps/sockets.wit`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/wit/deps/sockets.wit) | 未着手 |  |
| [`wit/emela.wit`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/wit/emela.wit) | 未着手 |  |
| [`wit/service.wit`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/wit/service.wit) | 未着手 | `lib.http-service` `target.wasm.output` |

## emela-core

| 実装 | 対応 | 本文に現れる仕様名 |
|---|---|---|
| [`lib/README.md`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/README.md) | 未着手 | `api` `cmd.lib-dir` `ext.boundary` `ext.c-host` `ext.decl` `lib.api-rules` `lib.layers` |
| [`lib/core/bool.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/bool.emel) | [bool-text](PAIRS.md#bool-text) |  |
| [`lib/core/float.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/float.emel) | 未着手 | `target.number` `trait.builtin` |
| [`lib/core/int.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/int.emel) | [checked-arithmetic](PAIRS.md#checked-arithmetic) · [checked-index](PAIRS.md#checked-index) | `target.number` |
| [`lib/core/int64.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/int64.emel) | [checked-arithmetic](PAIRS.md#checked-arithmetic) | `target.number` |
| [`lib/core/list.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel) | [lists](PAIRS.md#lists) · [stable-sort](PAIRS.md#stable-sort) | `fn.loop` `lib.api-rules` `lib.layers` `trait.builtin` |
| [`lib/core/option.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/option.emel) | [option](PAIRS.md#option) | `error.escape` `error.fail` `trait.builtin` |
| [`lib/core/prelude.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/prelude.emel) | 未着手 | `api.result` `lib.api-rules` `lib.prelude` `trait.builtin` |
| [`lib/core/result.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/result.emel) | [result](PAIRS.md#result) | `api.result` `lib.api-rules` `trait.builtin` |
| [`lib/core/string.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/string.emel) | 未着手 | `api.string` `target.string` |
| [`lib/core/uint.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/uint.emel) | [checked-arithmetic](PAIRS.md#checked-arithmetic) | `target.number` |
| [`lib/core/uint64.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/uint64.emel) | [checked-arithmetic](PAIRS.md#checked-arithmetic) | `target.number` |
| [`lib/core/uint8.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/uint8.emel) | [checked-arithmetic](PAIRS.md#checked-arithmetic) | `target.number` |
| [`lib/rootstock/kernel.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/rootstock/kernel.emel) | 未着手 |  |
| [`lib/rootstock/line.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/rootstock/line.emel) | [line](PAIRS.md#line) |  |
| [`lib/rootstock/repr.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/rootstock/repr.emel) | 未着手 | `trait.builtin` |
| [`lib/rootstock/runtime.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/rootstock/runtime.emel) | [queue](PAIRS.md#queue) · [semaphore](PAIRS.md#semaphore) | `api.std.generator` `task.queue` `task.semaphore` |
| [`lib/rootstock/scheduler.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/rootstock/scheduler.emel) | [unwind](PAIRS.md#unwind) | `dyn.suspend` `effect.state` `ext.call` `target` `task` `task.background` `task.basic` `task.cause` `task.group` `task.interrupt` |
| [`lib/std/array.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel) | [alternative](PAIRS.md#alternative) · [binary-alternative](PAIRS.md#binary-alternative) · [binary-search](PAIRS.md#binary-search) · [bisect](PAIRS.md#bisect) · [checked-index](PAIRS.md#checked-index) · [midpoint](PAIRS.md#midpoint) · [missed-match](PAIRS.md#missed-match) · [search-limit](PAIRS.md#search-limit) · [search-targets](PAIRS.md#search-targets) | `api.std.array` `fn.loop` |
| [`lib/std/bytes.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/bytes.emel) | 未着手 | `api.std.bytes` `fn.loop` |
| [`lib/std/cause.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/cause.emel) | 未着手 | `error.decl` `error.defect` `error.fail` `task.cause` `type.fn` |
| [`lib/std/clock.c`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/clock.c) | 未着手 | `effect.state` |
| [`lib/std/clock.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/clock.emel) | 未着手 | `effect.decl` `effect.host` `effect.state` `ext.c-host` `ext.call` `lib.layers` |
| [`lib/std/clock.mjs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/clock.mjs) | 未着手 | `effect.state` `ext.call` |
| [`lib/std/command.c`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/command.c) | 未着手 |  |
| [`lib/std/command.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/command.emel) | 未着手 | `api.std.command` `cmd.build` `ext.boundary` `ext.exception` `ext.host-type` `lib.layers` `target.wasm.external` `task.interrupt` |
| [`lib/std/command.mjs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/command.mjs) | 未着手 | `ext.exception` |
| [`lib/std/console.c`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/console.c) | 未着手 | `api.std.process` |
| [`lib/std/console.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/console.emel) | 未着手 | `effect.state` `lib.layers` |
| [`lib/std/console.mjs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/console.mjs) | 未着手 | `api.std.process` |
| [`lib/std/duration.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/duration.emel) | 未着手 | `api.std.duration` `lib.layers` `module.opaque` `target.number` |
| [`lib/std/dynamic.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/dynamic.emel) | 未着手 | `api.std.dynamic` `trait.derive` |
| [`lib/std/dynamic/number.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/dynamic/number.emel) | 未着手 | `api.std.dynamic.number` |
| [`lib/std/dynamic/presence.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/dynamic/presence.emel) | 未着手 | `api.std.dynamic.presence` |
| [`lib/std/env.c`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/env.c) | 未着手 |  |
| [`lib/std/env.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/env.emel) | 未着手 | `ext.boundary` `lib.layers` |
| [`lib/std/env.mjs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/env.mjs) | 未着手 |  |
| [`lib/std/exit.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/exit.emel) | 未着手 | `task.cause` |
| [`lib/std/file_system.c`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/file_system.c) | 未着手 | `ext.boundary` `ext.c-host` `ext.host-type` `trait.builtin` |
| [`lib/std/file_system.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/file_system.emel) | 未着手 | `ext.boundary` `ext.exception` `ext.host-type` `lib.layers` |
| [`lib/std/file_system.mjs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/file_system.mjs) | 未着手 | `ext.exception` `trait.builtin` |
| [`lib/std/generator.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/generator.emel) | 未着手 | `api.std.generator` |
| [`lib/std/http.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/http.emel) | 未着手 | `effect.host` `ext.boundary` `ext.call` `ext.decl` `lib.http-service` `lib.layers` |
| [`lib/std/http.mjs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/http.mjs) | 未着手 | `ext.call` `lib.http-service` |
| [`lib/std/http/request.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/http/request.emel) | 未着手 | `api.std.http.request` `lib.http-service` |
| [`lib/std/http/response.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/http/response.emel) | 未着手 | `api.std.http.response` `lib.http-service` |
| [`lib/std/instant.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/instant.emel) | 未着手 | `api.std.instant` `lib.layers` `module.opaque` |
| [`lib/std/json.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/json.emel) | 未着手 | `api.std.json` |
| [`lib/std/map.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/map.emel) | [ordered-predicates](PAIRS.md#ordered-predicates) | `lib.api-rules` `lib.layers` `open.list` |
| [`lib/std/path.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/path.emel) | 未着手 | `lib.layers` |
| [`lib/std/platform.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/platform.emel) | 未着手 | `api.std.platform` `lib.layers` |
| [`lib/std/process.c`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/process.c) | 未着手 | `api.std.process` `ext.boundary` |
| [`lib/std/process.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/process.emel) | [exit](PAIRS.md#exit) · [process-parens](PAIRS.md#process-parens) | `api.std.process` `dyn.error` `effect.external` `effect.host` `ext.boundary` `lib.layers` `target.wasm.output` |
| [`lib/std/process.mjs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/process.mjs) | 未着手 |  |
| [`lib/std/queue.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/queue.emel) | 未着手 | `task.queue` |
| [`lib/std/random.c`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/random.c) | 未着手 |  |
| [`lib/std/random.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/random.emel) | 未着手 | `lib.layers` |
| [`lib/std/random.mjs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/random.mjs) | 未着手 |  |
| [`lib/std/semaphore.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/semaphore.emel) | 未着手 | `task.semaphore` |
| [`lib/std/seq.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/seq.emel) | 未着手 |  |
| [`lib/std/set.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/set.emel) | [ordered-predicates](PAIRS.md#ordered-predicates) | `lib.layers` `open.list` |
| [`lib/std/shape.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/shape.emel) | 未着手 | `api.std.shape` `trait.derive` |
| [`lib/std/state.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/state.emel) | 未着手 | `effect.state` `task.basic` |
| [`lib/std/task.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/task.emel) | 未着手 | `task` `task.background` `task.combinators` `task.group` `type.rules` |
| [`lib/std/tcp.c`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/tcp.c) | 未着手 | `ext.decl` `ext.host-type` |
| [`lib/std/tcp.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/tcp.emel) | 未着手 | `api.std.tcp` `ext.decl` `ext.exception` `lib.layers` |
| [`lib/std/tcp.mjs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/tcp.mjs) | 未着手 | `api.std.tcp` `ext.call` `ext.exception` |
| [`src/build.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/build.rs) | 未着手 |  |
| [`src/intrinsics.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/intrinsics.rs) | 未着手 | `api.int` `api.std.array` `api.std.bytes` `api.uint` `api.uint64` `api.uint8` `effect.host-access` `effect.state` `lib.api-rules` `test.assert` |
| [`src/ir.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/ir.rs) | [release-roots](PAIRS.md#release-roots) · [release-suspension](PAIRS.md#release-suspension) | `api.std.array` `api.std.bytes` `cmd.profile` `data.basic` `dyn.with` `effect` `effect.escape` `effect.handler` `effect.use` `effect.with` `error.escape` `ext.export` `fn.loop` `fn.operator` `lex.name` `lib.http-service` `task.cause` `task.group` `task.queue` `task.semaphore` `test.assert` |
| [`src/ir/dump.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/ir/dump.rs) | 未着手 |  |
| [`src/ir/typing.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/ir/typing.rs) | 未着手 | `effect` |
| [`src/ir/verify.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/ir/verify.rs) | 未着手 | `effect` `effect.handler` `fn.operator` |
| [`src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lib.rs) | 未着手 |  |
| [`src/lower.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower.rs) | 未着手 | `effect` `effect.decl` `effect.external` `effect.handler` `effect.host` `effect.use` `effect.with` `ext.decl` `ext.export` `lex.name` `module` `module.name` `target.native.export` `target.native.unsupported` `target.wasm.external` `task.background` `task.group` `test.assert` `type.rules` |
| [`src/lower/builtin_handler.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/builtin_handler.rs) | 未着手 | `dyn.with` `effect` `kw.annotation` `module` `task.interrupt` `task.queue` `task.semaphore` `trait.builtin` |
| [`src/lower/builtin_impls.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/builtin_impls.rs) | 未着手 | `test` |
| [`src/lower/call.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/call.rs) | 未着手 | `effect` `fn.local` |
| [`src/lower/derive_std.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/derive_std.rs) | 未着手 | `trait.derive` |
| [`src/lower/expr.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/expr.rs) | 未着手 | `cmd.test.outcome` `effect.use` `effect.with` `trait.impl` `type.rules` |
| [`src/lower/fiber.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/fiber.rs) | 未着手 | `effect` `effect.with` `task.background` `task.group` |
| [`src/lower/generator.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/generator.rs) | 未着手 | `api.std.generator` `effect` |
| [`src/lower/handler.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/handler.rs) | 未着手 | `effect.handler` `effect.state` `effect.with` `type.rules` |
| [`src/lower/host.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/host.rs) | [main](PAIRS.md#main) | `api.std.process` `dyn.error` `target.wasm.external` |
| [`src/lower/local_fn.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/local_fn.rs) | 未着手 | `effect.handler` `effect.with` `fn.block` `fn.decl` `fn.local` `fn.loop` |
| [`src/lower/member.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/member.rs) | 未着手 | `dyn.with` `effect` `effect.decl` `effect.handler` `effect.with` |
| [`src/lower/operators.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/operators.rs) | 未着手 | `error.escape` |
| [`src/lower/place.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/place.rs) | 未着手 | `dyn.suspend` |
| [`src/lower/state.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/state.rs) | 未着手 | `effect` `effect.label` `effect.state` `module.resolution` |
| [`src/lower/suspend.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/suspend.rs) | 未着手 | `effect.use` `task.group` |
| [`src/lower/traits.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/traits.rs) | 未着手 |  |
| [`src/lower/types.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/types.rs) | 未着手 | `api.std.array` `api.std.bytes` `effect.external` `effect.handler` `effect.host` `effect.use` `type.rules` |
| [`src/lower/with.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/with.rs) | [unwind](PAIRS.md#unwind) | `dyn.with` `effect` `effect.handler` `effect.label` `effect.layer` `effect.with` `task.background` `task.group` |
| [`src/mono.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/mono.rs) | 未着手 | `effect` `test.assert` |
| [`src/mono/debug.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/mono/debug.rs) | 未着手 | `api.std.array` |
| [`src/mono/derive.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/mono/derive.rs) | 未着手 |  |
| [`src/named.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/named.rs) | 未着手 |  |
| [`src/opt/analysis/callgraph.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/callgraph.rs) | 未着手 | `test` |
| [`src/opt/analysis/effect.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/effect.rs) | 未着手 | `api.std.array` `ext.exception` |
| [`src/opt/analysis/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/mod.rs) | 未着手 | `test` |
| [`src/opt/analysis/ranges.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs) | [eliminate](PAIRS.md#eliminate) · [index-expression](PAIRS.md#index-expression) · [interval-corners](PAIRS.md#interval-corners) · [intervals](PAIRS.md#intervals) · [iterations](PAIRS.md#iterations) · [text-expression](PAIRS.md#text-expression) | `test` |
| [`src/opt/analysis/sizes.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/sizes.rs) | 未着手 | `test` |
| [`src/opt/analysis/uses.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/uses.rs) | 未着手 | `test` |
| [`src/opt/ceval.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/ceval.rs) | 未着手 |  |
| [`src/opt/elementwise.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/elementwise.rs) | 未着手 | `test` |
| [`src/opt/fusion/array.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/array.rs) | 未着手 |  |
| [`src/opt/fusion/compose.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/compose.rs) | 未着手 | `test` |
| [`src/opt/fusion/forward.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/forward.rs) | 未着手 |  |
| [`src/opt/fusion/law.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/law.rs) | [pipeline-cache](PAIRS.md#pipeline-cache) |  |
| [`src/opt/fusion/list.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/list.rs) | [pipeline-cache](PAIRS.md#pipeline-cache) | `effect.handler` |
| [`src/opt/fusion/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/mod.rs) | [pipeline-cache](PAIRS.md#pipeline-cache) |  |
| [`src/opt/fusion/option.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/option.rs) | [array-fusion](PAIRS.md#array-fusion) · [eliminate](PAIRS.md#eliminate) · [index-expression](PAIRS.md#index-expression) · [text-expression](PAIRS.md#text-expression) |  |
| [`src/opt/fusion/string.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/string.rs) | 未着手 |  |
| [`src/opt/handlers.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/handlers.rs) | 未着手 | `effect.handler` |
| [`src/opt/loop/invariant.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/loop/invariant.rs) | 未着手 | `dyn.memory` `test` |
| [`src/opt/loop/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/loop/mod.rs) | 未着手 | `effect.handler` |
| [`src/opt/loop/split.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/loop/split.rs) | 未着手 | `fn.loop` `test` |
| [`src/opt/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/mod.rs) | [eliminate](PAIRS.md#eliminate) · [pipeline-cache](PAIRS.md#pipeline-cache) | `effect.handler` `target.native` `test` |
| [`src/opt/reduce/algebra.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/algebra.rs) | 未着手 | `test` |
| [`src/opt/reduce/beta.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/beta.rs) | 未着手 | `dyn.memory` `dyn.order` `test` |
| [`src/opt/reduce/bounds.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/bounds.rs) | [eliminate](PAIRS.md#eliminate) · [index-expression](PAIRS.md#index-expression) · [intervals](PAIRS.md#intervals) · [iterations](PAIRS.md#iterations) · [text-expression](PAIRS.md#text-expression) |  |
| [`src/opt/reduce/copy.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/copy.rs) | 未着手 | `test` |
| [`src/opt/reduce/cse.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/cse.rs) | 未着手 | `test` |
| [`src/opt/reduce/dead.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/dead.rs) | 未着手 | `test` |
| [`src/opt/reduce/delta.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/delta.rs) | 未着手 | `test` |
| [`src/opt/reduce/eta.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/eta.rs) | 未着手 | `dyn.memory` `test` |
| [`src/opt/reduce/flatten.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/flatten.rs) | 未着手 | `test` |
| [`src/opt/reduce/fold.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/fold.rs) | [constant-folding](PAIRS.md#constant-folding) · [index-expression](PAIRS.md#index-expression) · [int-spelling](PAIRS.md#int-spelling) · [pipeline](PAIRS.md#pipeline) · [signed](PAIRS.md#signed) · [text-expression](PAIRS.md#text-expression) · [unsigned](PAIRS.md#unsigned) | `fn.operator` `target.number` `test` |
| [`src/opt/reduce/in_range.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/in_range.rs) | 未着手 | `test` |
| [`src/opt/reduce/iota.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/iota.rs) | 未着手 | `dyn.memory` `fn.match` `test` |
| [`src/opt/reduce/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/mod.rs) | 未着手 |  |
| [`src/opt/reduce/project.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/project.rs) | 未着手 | `test` |
| [`src/opt/reduce/rebuild.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/rebuild.rs) | 未着手 |  |
| [`src/opt/reduce/subst.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/subst.rs) | 未着手 | `test` |
| [`src/opt/reduce/zeta.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/zeta.rs) | 未着手 | `dyn.memory` `test` |
| [`src/opt/suspension.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/suspension.rs) | 未着手 |  |
| [`src/opt/testing.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/testing.rs) | 未着手 |  |
| [`src/opt/unmade.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/unmade.rs) | [release-roots](PAIRS.md#release-roots) |  |
| [`src/sources.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/sources.rs) | 未着手 | `lib.layers` `module.name` `test` |
| [`src/tail.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/tail.rs) | [escape-tail](PAIRS.md#escape-tail) · [tail](PAIRS.md#tail) | `fn.loop` |
| [`src/tests.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/tests.rs) | [escape-tail](PAIRS.md#escape-tail) | `fn.loop` `test` |

## emela-driver

| 実装 | 対応 | 本文に現れる仕様名 |
|---|---|---|
| [`src/backend/c.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/backend/c.rs) | 未着手 | `cmd.profile` `target` `target.native` `target.native.cc` `target.native.output` `target.native.unsupported` |
| [`src/backend/js.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/backend/js.rs) | 未着手 |  |
| [`src/backend/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/backend/mod.rs) | 未着手 |  |
| [`src/backend/testing.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/backend/testing.rs) | 未着手 | `cmd.lib-dir` `cmd.profile` `cmd.test.out-dir` `cmd.test.outcome` `cmd.test.output` `cmd.test.reporter` `test.assert` |
| [`src/backend/testing/report.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/backend/testing/report.rs) | 未着手 | `cmd.profile` `cmd.test.outcome` `cmd.test.output` `cmd.test.reporter` |
| [`src/backend/wasm.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/backend/wasm.rs) | 未着手 | `target.wasm.external` `target.wasm.unsupported` |
| [`src/check/analysis.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/check/analysis.rs) | 未着手 | `lsp.bundled-source` `module.pome` |
| [`src/check/attributes.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/check/attributes.rs) | 未着手 | `kw.annotation` `test` |
| [`src/check/external.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/check/external.rs) | 未着手 | `effect.external` `module.pome` |
| [`src/check/lints.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/check/lints.rs) | [public-signature](PAIRS.md#public-signature) | `diag` `module.pub-signature` |
| [`src/check/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/check/mod.rs) | 未着手 |  |
| [`src/check/program.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/check/program.rs) | 未着手 |  |
| [`src/check/test_fns.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/check/test_fns.rs) | 未着手 | `fn.local` `target` |
| [`src/command/compiler.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/compiler.rs) | [diagnostic-location](PAIRS.md#diagnostic-location) · [manifest-code](PAIRS.md#manifest-code) | `cmd.compiler` `diag` |
| [`src/command/doc.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/doc.rs) | 未着手 | `lib.layers` `module` |
| [`src/command/doc/html.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/doc/html.rs) | 未着手 | `kw.future` `module` |
| [`src/command/doc/markdown.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/doc/markdown.rs) | 未着手 |  |
| [`src/command/doc/style.css`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/doc/style.css) | 未着手 |  |
| [`src/command/doctor.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/doctor.rs) | 未着手 | `cmd.build` `cmd.doctor` `cmd.lib-dir` `target.native.cc` `test` |
| [`src/command/fmt.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/fmt.rs) | [format](PAIRS.md#format) | `test` |
| [`src/command/lint.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/lint.rs) | 未着手 | `cmd.lint` |
| [`src/command/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/mod.rs) | 未着手 |  |
| [`src/command/new.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/new.rs) | 未着手 | `test` |
| [`src/diagnostic/code.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/code.rs) | [binding-const](PAIRS.md#binding-const) · [diagnostic-codes](PAIRS.md#diagnostic-codes) · [diagnostic-transition](PAIRS.md#diagnostic-transition) · [manifest-code](PAIRS.md#manifest-code) · [process-parens](PAIRS.md#process-parens) · [public-signature](PAIRS.md#public-signature) | `cmd.build` `cmd.profile` `diag.bands` `diag.list` `dyn.error` `effect.handler` `effect.host` `effect.use` `effect.with` `ext.boundary` `ext.decl` `fn.decl` `fn.loop` `intro.experimental` `module.pub-signature` `module.resolution` `pome.manifest` `target.native.cc` `target.wasm.run` `task.group` `task.queue` |
| [`src/diagnostic/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/mod.rs) | 未着手 | `intro.experimental` |
| [`src/diagnostic/render.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/render.rs) | 未着手 | `lex.source` `test` |
| [`src/diagnostic/resolve.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/resolve.rs) | 未着手 | `intro.experimental` `module.resolution` `task` `task.queue` |
| [`src/diagnostic/types.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/types.rs) | [binding-const](PAIRS.md#binding-const) · [diagnostic-transition](PAIRS.md#diagnostic-transition) · [process-parens](PAIRS.md#process-parens) | `diag.list` `effect.escape` `effect.external` `effect.host` `effect.host-access` `effect.layer` `effect.with` `ext.decl` `intro.experimental` `test` |
| [`src/frontend.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/frontend.rs) | 未着手 | `cmd.lib-dir` `diag.list` `ext.entry` `fn.operator` `intro.experimental` `lib.http-service` `test` |
| [`src/ide/actions.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/actions.rs) | [public-signature](PAIRS.md#public-signature) | `cmd.lint` `data.tuple` `lsp.code-action` `module` `test` `type.fn` |
| [`src/ide/actions/cleanup.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/actions/cleanup.rs) | 未着手 | `lsp.code-action` |
| [`src/ide/actions/edit.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/actions/edit.rs) | 未着手 |  |
| [`src/ide/actions/handlers.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/actions/handlers.rs) | 未着手 | `effect.handler` `lsp.code-action` |
| [`src/ide/actions/impls.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/actions/impls.rs) | 未着手 |  |
| [`src/ide/actions/quickfix.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/actions/quickfix.rs) | 未着手 | `effect.use` `fn.args` `fn.decl` `fn.local` `fn.loop` `lsp.code-action` `target` |
| [`src/ide/complete.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/complete.rs) | 未着手 | `data.enum` `effect.use` `error.fails` `ext.decl` `ext.export` `fn.ensure` `fn.local` `fn.loop` `grammar.decl` `grammar.type` `intro.experimental` `kw.annotation` `kw.reserved` `lsp.completion` `module.resolution` `open` `trait.derive` `type.rules` |
| [`src/ide/documentation.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/documentation.rs) | 未着手 | `fn.local` |
| [`src/ide/hints.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/hints.rs) | 未着手 | `fn.local` `fn.loop` `lsp.inlay-hint` `trait.impl` |
| [`src/ide/hover.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/hover.rs) | 未着手 | `effect` `effect.handler` `effect.with` `ext.decl` `fn.local` `lsp.hover` `type.rules` |
| [`src/ide/links.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/links.rs) | 未着手 | `ext.decl` `lsp.document-link` `test` |
| [`src/ide/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/mod.rs) | 未着手 | `lsp` |
| [`src/ide/nav.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/nav.rs) | 未着手 | `effect.decl` `effect.handler` `fn.local` `lsp.bundled-source` `lsp.navigation` `trait.impl` |
| [`src/ide/signature.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/signature.rs) | 未着手 | `effect.with` `lsp.hover` |
| [`src/ide/structure.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/structure.rs) | 未着手 |  |
| [`src/ide/tokens.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/tokens.rs) | 未着手 |  |
| [`src/js_host.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/js_host.rs) | 未着手 | `cmd.build` `target` `test` |
| [`src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/lib.rs) | 未着手 |  |
| [`src/library.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/library.rs) | 未着手 | `cmd.lib-dir` |
| [`src/output/host_files.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/output/host_files.rs) | 未着手 |  |
| [`src/output/imports.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/output/imports.rs) | 未着手 | `cmd.compiler` `test` |
| [`src/output/lock.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/output/lock.rs) | 未着手 | `cmd.compiler` `cmd.test.out-dir` `test` |
| [`src/output/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/output/mod.rs) | 未着手 | `test` |
| [`src/pipeline.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/pipeline.rs) | 未着手 | `api.uint8` `cmd.build` `cmd.lib-dir` `cmd.lint` `cmd.profile` `intro.experimental` `lib.http-service` `lsp.bundled-source` `lsp.project` `module` `module.resolution` `test` `trait.impl` |
| [`src/profile/interrupt.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/profile/interrupt.rs) | 未着手 | `cmd.profile` |
| [`src/profile/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/profile/mod.rs) | 未着手 | `cmd.profile` `diag.list` `test` |
| [`src/profile/perf.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/profile/perf.rs) | 未着手 | `cmd.profile` `test` |
| [`src/profile/report.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/profile/report.rs) | 未着手 | `cmd.profile` `test` |
| [`src/profile/sample.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/profile/sample.rs) | 未着手 | `test` |
| [`src/project/dependencies.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/dependencies.rs) | 未着手 | `target.native` |
| [`src/project/experimental.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/experimental.rs) | [feature-flags](PAIRS.md#feature-flags) · [markup-stage](PAIRS.md#markup-stage) · [unsigned-stage](PAIRS.md#unsigned-stage) | `cmd.build` `effect.escape` `intro.experimental` `module.pome` `pome.manifest` `test` |
| [`src/project/license.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/license.rs) | 未着手 | `pome.manifest` |
| [`src/project/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/mod.rs) | 未着手 | `cmd.build` `cmd.doctor` `lsp.project` `module.pome` `target.native` `target.native.output` `test` |
| [`src/project/pome.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/pome.rs) | [manifest-code](PAIRS.md#manifest-code) · [manifest-overlap](PAIRS.md#manifest-overlap) |  |
| [`src/run.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/run.rs) | 未着手 | `api.std.process` `cmd.build` `cmd.compiler` `cmd.profile` `target.wasm.run` `test` |
| [`src/source.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/source.rs) | [diagnostic-location](PAIRS.md#diagnostic-location) · [editor-position](PAIRS.md#editor-position) | `cmd.compiler` `test` |
| [`src/target.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/target.rs) | [targets](PAIRS.md#targets) | `ext.decl` `target.native` |
| [`src/version.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/version.rs) | 未着手 |  |

## emela-fmt

| 実装 | 対応 | 本文に現れる仕様名 |
|---|---|---|
| [`src/comments.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-fmt/src/comments.rs) | 未着手 |  |
| [`src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-fmt/src/lib.rs) | [format](PAIRS.md#format) | `effect.with` `fmt` `fmt.block` `fmt.closure` `fmt.io` `fmt.signature` `fmt.wrap` `intro.experimental` `kw.future` |
| [`src/printer.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-fmt/src/printer.rs) | 未着手 | `effect.with` `fmt.block` `fmt.decl` `fmt.wrap` `fn.local` `fn.loop` |
| [`src/printer/exprs.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-fmt/src/printer/exprs.rs) | 未着手 | `fmt.block` `fmt.closure` `fmt.signature` `fmt.wrap` `lex.continuation` |
| [`src/printer/items.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-fmt/src/printer/items.rs) | 未着手 | `fmt.signature` |

## emela-lir

| 実装 | 対応 | 本文に現れる仕様名 |
|---|---|---|
| [`src/analysis/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/analysis/mod.rs) | 未着手 |  |
| [`src/analysis/reach.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/analysis/reach.rs) | 未着手 |  |
| [`src/build.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/build.rs) | 未着手 |  |
| [`src/dump.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/dump.rs) | 未着手 |  |
| [`src/from_core.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/from_core.rs) | 未着手 | `dyn.error` `target` |
| [`src/from_core/captures.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/from_core/captures.rs) | 未着手 |  |
| [`src/from_core/concat.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/from_core/concat.rs) | 未着手 | `test` |
| [`src/from_core/control.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/from_core/control.rs) | [release-suspension](PAIRS.md#release-suspension) · [unwind](PAIRS.md#unwind) |  |
| [`src/from_core/derive.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/from_core/derive.rs) | 未着手 | `task.queue` |
| [`src/from_core/expr.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/from_core/expr.rs) | 未着手 |  |
| [`src/from_core/pat.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/from_core/pat.rs) | [rows](PAIRS.md#rows) | `error.escape` |
| [`src/from_core/value.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/from_core/value.rs) | [bool-lowering](PAIRS.md#bool-lowering) |  |
| [`src/heap/closures.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/closures.rs) | 未着手 | `target` |
| [`src/heap/copy.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/copy.rs) | 未着手 |  |
| [`src/heap/defects.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/defects.rs) | [backend-words](PAIRS.md#backend-words) · [index-expression](PAIRS.md#index-expression) · [pipeline](PAIRS.md#pipeline) · [search-targets](PAIRS.md#search-targets) · [text-expression](PAIRS.md#text-expression) | `api.int` `api.std.array` `dyn.memory` `ext.exception` `task.interrupt` |
| [`src/heap/live.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/live.rs) | 未着手 |  |
| [`src/heap/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/mod.rs) | 未着手 |  |
| [`src/heap/rc.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/rc.rs) | 未着手 | `api.std.array` `test` |
| [`src/heap/rc_check.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/rc_check.rs) | 未着手 |  |
| [`src/heap/suspend.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/suspend.rs) | 未着手 |  |
| [`src/ir.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/ir.rs) | 未着手 | `dyn.error` `fn.operator` `task.interrupt` `test.assert` |
| [`src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/lib.rs) | 未着手 |  |
| [`src/opt/analysis/borrow.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/analysis/borrow.rs) | 未着手 |  |
| [`src/opt/analysis/escape.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/analysis/escape.rs) | 未着手 | `test` |
| [`src/opt/analysis/liveness.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/analysis/liveness.rs) | 未着手 |  |
| [`src/opt/analysis/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/analysis/mod.rs) | 未着手 | `test` |
| [`src/opt/analysis/ownership.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/analysis/ownership.rs) | 未着手 |  |
| [`src/opt/array_loops/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/array_loops/mod.rs) | 未着手 | `target` |
| [`src/opt/array_loops/plan.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/array_loops/plan.rs) | 未着手 |  |
| [`src/opt/array_loops/poly.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/array_loops/poly.rs) | 未着手 | `test` |
| [`src/opt/array_loops/turn.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/array_loops/turn.rs) | 未着手 |  |
| [`src/opt/array_loops/write.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/array_loops/write.rs) | 未着手 |  |
| [`src/opt/borrow_signature.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/borrow_signature.rs) | 未着手 |  |
| [`src/opt/closure_sra.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/closure_sra.rs) | 未着手 | `target` |
| [`src/opt/dce.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/dce.rs) | 未着手 | `test` |
| [`src/opt/defer.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/defer.rs) | 未着手 |  |
| [`src/opt/devirt.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/devirt.rs) | 未着手 |  |
| [`src/opt/drop_spec.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/drop_spec.rs) | 未着手 |  |
| [`src/opt/escape.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/escape.rs) | 未着手 | `test` |
| [`src/opt/field_reads.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/field_reads.rs) | 未着手 |  |
| [`src/opt/frame_prune.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/frame_prune.rs) | 未着手 | `dyn.memory` |
| [`src/opt/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/mod.rs) | 未着手 | `test` |
| [`src/opt/rc.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/rc.rs) | 未着手 | `test` |
| [`src/opt/reuse.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/reuse.rs) | 未着手 |  |
| [`src/opt/sra.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/sra.rs) | 未着手 | `test` |
| [`src/opt/switch.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/switch.rs) | 未着手 | `test` |
| [`src/pipeline.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/pipeline.rs) | 未着手 |  |
| [`src/repr.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/repr.rs) | 未着手 |  |
| [`src/verify.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/verify.rs) | 未着手 |  |

## emela-lsp

| 実装 | 対応 | 本文に現れる仕様名 |
|---|---|---|
| [`src/bundled.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/bundled.rs) | 未着手 | `cmd.lib-dir` `lsp.bundled-source` `pome.fetch` |
| [`src/cache.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/cache.rs) | 未着手 | `lsp.project` `test` |
| [`src/convert.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/convert.rs) | [diagnostic-location](PAIRS.md#diagnostic-location) · [editor-position](PAIRS.md#editor-position) | `lsp.code-action` `test` |
| [`src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/lib.rs) | 未着手 | `lsp.bundled-source` |
| [`src/overlay.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/overlay.rs) | [buffers](PAIRS.md#buffers) | `test` |
| [`src/server.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/server.rs) | [editor-position](PAIRS.md#editor-position) · [format](PAIRS.md#format) | `lsp.bundled-source` `lsp.completion` `lsp.project` |
| [`src/server/navigation.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/server/navigation.rs) | 未着手 |  |

## emela-playground

| 実装 | 対応 | 本文に現れる仕様名 |
|---|---|---|
| [`src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-playground/src/lib.rs) | [format](PAIRS.md#format) |  |

## emela-pome

| 実装 | 対応 | 本文に現れる仕様名 |
|---|---|---|
| [`src/edit.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/edit.rs) | 未着手 | `test` |
| [`src/fetch/archive.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/fetch/archive.rs) | 未着手 |  |
| [`src/fetch/cache.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/fetch/cache.rs) | 未着手 |  |
| [`src/fetch/config.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/fetch/config.rs) | 未着手 | `test` |
| [`src/fetch/direct.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/fetch/direct.rs) | 未着手 |  |
| [`src/fetch/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/fetch/mod.rs) | 未着手 |  |
| [`src/fetch/progress.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/fetch/progress.rs) | 未着手 |  |
| [`src/fetch/sumdb.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/fetch/sumdb.rs) | 未着手 |  |
| [`src/fetch/transport.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/fetch/transport.rs) | 未着手 |  |
| [`src/hash.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/hash.rs) | 未着手 |  |
| [`src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/lib.rs) | 未着手 |  |
| [`src/license.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/license.rs) | 未着手 | `pome.manifest` `test` |
| [`src/lock.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/lock.rs) | 未着手 | `test` |
| [`src/manifest.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/manifest.rs) | [manifest-code](PAIRS.md#manifest-code) · [manifest-overlap](PAIRS.md#manifest-overlap) | `intro.experimental` `module.pome` `pome.manifest` `target.native` `test` |
| [`src/mvs.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/mvs.rs) | [versions](PAIRS.md#versions) | `test` |
| [`src/project.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/project.rs) | [manifest-code](PAIRS.md#manifest-code) |  |
| [`src/source_path.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/source_path.rs) | 未着手 | `test` |
| [`src/sumdb/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/sumdb/mod.rs) | 未着手 |  |
| [`src/sumdb/note.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/sumdb/note.rs) | 未着手 | `pome.sumdb` |
| [`src/sumdb/record.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/sumdb/record.rs) | 未着手 | `test` |
| [`src/sumdb/tlog.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/sumdb/tlog.rs) | 未着手 |  |
| [`src/version.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/version.rs) | 未着手 | `test` |

## emela-resolve

| 実装 | 対応 | 本文に現れる仕様名 |
|---|---|---|
| [`src/builtins.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/builtins.rs) | 未着手 | `trait.builtin` |
| [`src/diagnostic.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/diagnostic.rs) | 未着手 | `data.type` `effect.handler` `effect.label` `effect.use` `effect.with` `error.escape` `fn.loop` `grammar.expr` `intro.experimental` `module.resolution` `test` |
| [`src/dump.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/dump.rs) | 未着手 |  |
| [`src/graph.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/graph.rs) | 未着手 | `test` |
| [`src/hir.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/hir.rs) | [index-expression](PAIRS.md#index-expression) · [numerals](PAIRS.md#numerals) · [text-expression](PAIRS.md#text-expression) | `effect.decl` `effect.escape` `effect.external` `effect.handler` `effect.host` `effect.host-kind` `effect.label` `effect.layer` `effect.use` `effect.with` `error.escape` `ext.boundary` `ext.call` `ext.decl` `fn.decl` `fn.ensure` `fn.local` `fn.loop` `grammar.decl` `intro.experimental` `kw.annotation` `module` `module.resolution` `task.group` `test` `trait.derive` `trait.impl` `type.rules` |
| [`src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/lib.rs) | [unsigned-stage](PAIRS.md#unsigned-stage) | `fn.ensure` `intro.experimental` `lib.layers` `module.name` |
| [`src/module_name.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/module_name.rs) | 未着手 |  |
| [`src/naming.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/naming.rs) | [names](PAIRS.md#names) | `test` |
| [`src/resolve.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/resolve.rs) | 未着手 | `api.std.bytes` `data.enum` `data.type` `effect.external` `effect.handler` `effect.label` `effect.with` `kw.annotation` `module` `module.resolution` `target` `task` `task.group` |
| [`src/resolve/delegations.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/resolve/delegations.rs) | 未着手 | `effect.handler` `trait.impl` |
| [`src/resolve/lower.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/resolve/lower.rs) | 未着手 | `effect.decl` `effect.handler` `effect.label` `effect.layer` `effect.use` `fn.decl` `fn.local` `grammar.decl` `task.background` `task.queue` `type.fn` `type.rules` |
| [`src/resolve/lower/exprs.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/resolve/lower/exprs.rs) | [named-supply](PAIRS.md#named-supply) · [numerals](PAIRS.md#numerals) | `diag.list` `effect.handler` `effect.label` `effect.use` `effect.with` `error.escape` `fn.decl` `fn.ensure` `fn.local` `grammar.expr` `intro.experimental` `module.resolution` |
| [`src/resolve/lower/generators.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/resolve/lower/generators.rs) | 未着手 | `fn.loop` |
| [`src/resolve/lower/loops.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/resolve/lower/loops.rs) | [escape-tail](PAIRS.md#escape-tail) | `fn.loop` `fn.operator` `fn.pipe` |
| [`src/resolve/lower/strings.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/resolve/lower/strings.rs) | 未着手 | `kw.annotation` `lex.literal` `test` |
| [`src/resolve/lower/types.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/resolve/lower/types.rs) | [named-supply](PAIRS.md#named-supply) | `data.enum` `effect.label` `effect.layer` `effect.use` `module.resolution` |
| [`src/source.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/source.rs) | 未着手 | `intro.experimental` `lib.layers` `module.name` `module.resolution` `test` |
| [`src/suggest.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/suggest.rs) | 未着手 | `test` |

## emela-syntax

| 実装 | 対応 | 本文に現れる仕様名 |
|---|---|---|
| [`src/ast.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/ast.rs) | 未着手 | `effect.handler` `effect.use` `ext.decl` `fn.decl` `fn.ensure` `fn.local` `fn.loop` `test` `trait.impl` |
| [`src/ast/items.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/ast/items.rs) | 未着手 | `effect.decl` `effect.handler` `effect.layer` `effect.with` `grammar.decl` `kw.annotation` `test` |
| [`src/diagnostic.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/diagnostic.rs) | [diagnostic-codes](PAIRS.md#diagnostic-codes) · [diagnostic-transition](PAIRS.md#diagnostic-transition) | `diag` `diag.bands` `diag.list` `effect.handler` `ext.decl` `fn.block` `fn.decl` `fn.ensure` `fn.local` `grammar.decl` `grammar.expr` `grammar.lex` `intro.experimental` `kw.future` |
| [`src/lexer.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer.rs) | [continuation](PAIRS.md#continuation) · [diagnostic-location](PAIRS.md#diagnostic-location) · [index-expression](PAIRS.md#index-expression) · [numerals](PAIRS.md#numerals) · [source](PAIRS.md#source) · [text-expression](PAIRS.md#text-expression) | `grammar.lex` `test` |
| [`src/lexer/continuation.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/continuation.rs) | [continuation](PAIRS.md#continuation) · [continuation-cache](PAIRS.md#continuation-cache) · [source](PAIRS.md#source) | `diag.list` `lex.continuation` `test` |
| [`src/lexer/name.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/name.rs) | [keywords](PAIRS.md#keywords) · [names](PAIRS.md#names) | `kw.future` `kw.reserved` `test` |
| [`src/lexer/string.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/string.rs) | 未着手 | `test` |
| [`src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lib.rs) | [feature-flags](PAIRS.md#feature-flags) · [pratt](PAIRS.md#pratt) | `fn.ensure` `intro.experimental` `kw.future` `kw.reserved` |
| [`src/parser.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser.rs) | 未着手 | `grammar.expr` `kw.contextual` |
| [`src/parser/grammar.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar.rs) | 未着手 | `ext.boundary` `fmt.closure` `fn.decl` `fn.local` `grammar.decl` `grammar.expr` |
| [`src/parser/grammar/expressions.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/expressions.rs) | [index-expression](PAIRS.md#index-expression) · [pipeline](PAIRS.md#pipeline) · [pratt](PAIRS.md#pratt) · [precedence](PAIRS.md#precedence) · [text-expression](PAIRS.md#text-expression) | `diag.list` `effect.label` `effect.with` `fmt.closure` `fn.ensure` `fn.local` `fn.loop` `fn.operator` `grammar.decl` `grammar.expr` `grammar.lex` `grammar.notation` `lex.continuation` |
| [`src/parser/grammar/items.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/items.rs) | 未着手 | `effect.decl` `effect.handler` `fn.decl` `grammar.decl` `kw.annotation` `task.background` `trait.impl` `type.rules` |
| [`src/parser/grammar/patterns.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/patterns.rs) | 未着手 |  |
| [`src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__capability_の型.snap`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__capability_%E3%81%AE%E5%9E%8B.snap) | 未着手 |  |
| [`src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__パターン.snap`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__%E3%83%91%E3%82%BF%E3%83%BC%E3%83%B3.snap) | 未着手 |  |
| [`src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__パターンのエラー.snap`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__%E3%83%91%E3%82%BF%E3%83%BC%E3%83%B3%E3%81%AE%E3%82%A8%E3%83%A9%E3%83%BC.snap) | 未着手 |  |
| [`src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__ブロックと文.snap`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__%E3%83%96%E3%83%AD%E3%83%83%E3%82%AF%E3%81%A8%E6%96%87.snap) | 未着手 |  |
| [`src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__ブロックと文のエラー.snap`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__%E3%83%96%E3%83%AD%E3%83%83%E3%82%AF%E3%81%A8%E6%96%87%E3%81%AE%E3%82%A8%E3%83%A9%E3%83%BC.snap) | 未着手 |  |
| [`src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__型.snap`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__%E5%9E%8B.snap) | 未着手 |  |
| [`src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__型のエラー.snap`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__%E5%9E%8B%E3%81%AE%E3%82%A8%E3%83%A9%E3%83%BC.snap) | 未着手 |  |
| [`src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__式.snap`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__%E5%BC%8F.snap) | 未着手 |  |
| [`src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__式のエラー.snap`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/snapshots/emela_syntax__parser__grammar__tests__%E5%BC%8F%E3%81%AE%E3%82%A8%E3%83%A9%E3%83%BC.snap) | 未着手 |  |
| [`src/parser/grammar/tests.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/tests.rs) | 未着手 | `effect.use` `grammar.type` `test` |
| [`src/parser/grammar/types.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/types.rs) | 未着手 | `effect.use` `grammar.decl` `grammar.expr` `grammar.type` |
| [`src/parser/sink.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/sink.rs) | 未着手 | `test` |
| [`src/rewrite.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/rewrite.rs) | 未着手 | `ext.decl` `fmt.closure` `fmt.io` `fmt.signature` `fn.decl` `grammar.decl` `grammar.expr` |
| [`src/syntax_kind.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/syntax_kind.rs) | [continuation](PAIRS.md#continuation) | `effect.decl` `effect.handler` `effect.use` `effect.with` `error.escape` `ext.decl` `fn.ensure` `fn.local` `fn.loop` `grammar.expr` `kw.reserved` `test` `trait.impl` |
| [`src/validation.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/validation.rs) | [diagnostic-transition](PAIRS.md#diagnostic-transition) · [keywords](PAIRS.md#keywords) | `diag.list` `effect.handler` `ext.decl` `fn.block` `fn.ensure` `fn.local` `fn.loop` `grammar.expr` `grammar.lex` `kw.annotation` `kw.future` `lex.continuation` `trait.impl` |

## emela-types

| 実装 | 対応 | 本文に現れる仕様名 |
|---|---|---|
| [`src/body.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body.rs) | [binding-const](PAIRS.md#binding-const) · [index-expression](PAIRS.md#index-expression) · [int-spelling](PAIRS.md#int-spelling) · [integer-rollback](PAIRS.md#integer-rollback) · [literals](PAIRS.md#literals) · [numerals](PAIRS.md#numerals) · [text-expression](PAIRS.md#text-expression) | `data.const` `effect.escape` `effect.external` `effect.handler` `effect.host` `effect.label` `effect.layer` `effect.use` `effect.with` `error.escape` `ext.boundary` `fn.args` `fn.local` `fn.operator` `intro.experimental` `lex.literal` `task.group` `trait.impl` `type.rules` |
| [`src/body/args.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/args.rs) | 未着手 | `effect.escape` `effect.handler` `effect.use` `type.rules` |
| [`src/body/calls.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/calls.rs) | 未着手 | `fn.args` `fn.loop` `type.rules` |
| [`src/body/capabilities.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/capabilities.rs) | 未着手 | `effect.use` `effect.with` `task.background` `task.group` `type.rules` |
| [`src/body/delegations.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/delegations.rs) | 未着手 | `effect.handler` `trait.impl` |
| [`src/body/effects.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/effects.rs) | [rows](PAIRS.md#rows) | `dyn.with` `effect.escape` `effect.external` `effect.handler` `effect.host` `effect.label` `effect.layer` `effect.use` `effect.with` `fn.local` `task.group` `type.rules` |
| [`src/body/errors.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/errors.rs) | [rows](PAIRS.md#rows) | `api.std.generator` `effect.async` `effect.decl` `effect.escape` `effect.external` `effect.handler` `effect.host-access` `effect.layer` `effect.use` `effect.with` `error.escape` `fn.local` `fn.loop` `lib.layers` `task.background` `task.group` `type.rules` |
| [`src/body/handlers.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/handlers.rs) | 未着手 | `effect` `effect.handler` `effect.host` `kw.annotation` `task.group` `task.queue` |
| [`src/body/items.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/items.rs) | 未着手 | `api.std.generator` `effect.handler` `effect.label` `effect.layer` `effect.with` `task.group` `type.rules` |
| [`src/body/lambdas.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/lambdas.rs) | 未着手 | `fn.block` `fn.local` `fn.loop` `type.inference` `type.rules` |
| [`src/body/members.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/members.rs) | 未着手 | `effect.handler` `effect.use` `task.group` `task.queue` `type.rules` |
| [`src/body/methods.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/methods.rs) | 未着手 | `data.basic` `module` `trait.call` `type.rules` |
| [`src/body/operators.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/operators.rs) | 未着手 | `api.result` `error.escape` `error.fail` `fn.loop` `type.rules` |
| [`src/body/patterns.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/patterns.rs) | 未着手 |  |
| [`src/body/pure.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/pure.rs) | 未着手 | `effect.host-access` `effect.host-kind` `ext.boundary` `type.effect-bound` `type.rules` |
| [`src/body/refs.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/refs.rs) | 未着手 |  |
| [`src/body/suspend.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/suspend.rs) | 未着手 | `effect.decl` `effect.external` `effect.layer` `effect.use` `effect.with` `ext.boundary` `type.effect-bound` |
| [`src/body/with.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/with.rs) | [named-supply](PAIRS.md#named-supply) · [process-parens](PAIRS.md#process-parens) · [supply-form](PAIRS.md#supply-form) | `diag.list` `effect` `effect.handler` `effect.label` `effect.layer` `effect.with` `task.background` `task.group` `type.rules` |
| [`src/check.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/check.rs) | [binding-const](PAIRS.md#binding-const) | `effect.handler` `ext.entry` `ext.export` `target.js.module` `test` `type.rules` |
| [`src/check/const_cycle.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/check/const_cycle.rs) | 未着手 |  |
| [`src/check/entry_main.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/check/entry_main.rs) | 未着手 | `api.std.process` `dyn.error` `effect.with` |
| [`src/check/export.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/check/export.rs) | 未着手 | `ext.boundary` `ext.entry` `ext.export` `lib.http-service` `target.js.module` |
| [`src/check/host_use.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/check/host_use.rs) | 未着手 | `effect.external` `effect.host` |
| [`src/check/program_types.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/check/program_types.rs) | 未着手 | `data.basic` `effect.decl` `effect.handler` `effect.layer` `effect.use` `effect.with` `lsp.completion` `type.rules` |
| [`src/check/public_absence.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/check/public_absence.rs) | 未着手 | `error.fails` `module.pub-signature` |
| [`src/check/scc.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/check/scc.rs) | 未着手 |  |
| [`src/check/unused_type_params.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/check/unused_type_params.rs) | 未着手 | `ext.decl` `fn.decl` `trait.decl` `trait.impl` |
| [`src/check/waiting_handlers.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/check/waiting_handlers.rs) | 未着手 | `effect.decl` `effect.handler` `task.background` `task.group` |
| [`src/decl.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/decl.rs) | 未着手 |  |
| [`src/decl/builtin.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/decl/builtin.rs) | 未着手 | `effect` `task.queue` |
| [`src/decl/layer.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/decl/layer.rs) | [supply-form](PAIRS.md#supply-form) | `dyn.with` `effect.decl` `effect.handler` `effect.label` `effect.layer` `effect.with` `lsp.hover` `task.background` `task.group` `type.rules` |
| [`src/decl/lower.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/decl/lower.rs) | 未着手 | `api.option` `api.result` `api.std.generator` `effect` `effect.async` `effect.decl` `effect.external` `effect.handler` `effect.use` `effect.with` `error.fail` `fn.local` `task.group` `trait.impl` `type.effect-bound` `type.fn` `type.inference` `type.rules` |
| [`src/decl/methods.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/decl/methods.rs) | 未着手 | `lsp.completion` `module` `trait.call` `type.rules` |
| [`src/decl/signature.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/decl/signature.rs) | 未着手 | `diag.list` `effect` `effect.decl` `effect.external` `effect.handler` `effect.host-access` `effect.layer` `effect.use` `effect.with` `ext.boundary` `ext.call` `ext.decl` `lsp.completion` `lsp.hover` `task.group` `trait.builtin` `type.effect-bound` `type.inference` `type.rules` |
| [`src/decl/traits.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/decl/traits.rs) | 未着手 | `effect.use` `trait.builtin` `type.effect-bound` |
| [`src/diagnostic.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/diagnostic.rs) | [binding-const](PAIRS.md#binding-const) | `api.result` `data.const` `diag.list` `dyn.error` `effect` `effect.decl` `effect.escape` `effect.external` `effect.handler` `effect.host` `effect.host-access` `effect.label` `effect.layer` `effect.use` `effect.with` `error.escape` `error.fails` `ext.boundary` `ext.call` `ext.decl` `ext.entry` `ext.export` `fn.decl` `fn.ensure` `fn.local` `fn.loop` `fn.operator` `task.group` `task.queue` `trait.builtin` `trait.impl` `type.effect-bound` `type.rules` |
| [`src/exhaustiveness.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs) | [byte-match](PAIRS.md#byte-match) · [finite-match](PAIRS.md#finite-match) · [hidden-examples](PAIRS.md#hidden-examples) · [match-guards](PAIRS.md#match-guards) · [match-lists](PAIRS.md#match-lists) · [match-literals](PAIRS.md#match-literals) · [match-matrix](PAIRS.md#match-matrix) | `fn.match` |
| [`src/exhaustiveness/coverage.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness/coverage.rs) | [byte-match](PAIRS.md#byte-match) · [hidden-examples](PAIRS.md#hidden-examples) · [match-literals](PAIRS.md#match-literals) |  |
| [`src/exhaustiveness/tests.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness/tests.rs) | 未着手 | `test` |
| [`src/infer.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs) | [integer-alternative](PAIRS.md#integer-alternative) · [integer-constraints](PAIRS.md#integer-constraints) · [integer-rollback](PAIRS.md#integer-rollback) · [union-trace](PAIRS.md#union-trace) | `effect.decl` `effect.escape` `effect.layer` `effect.use` `fn.local` `lex.literal` `task.group` `type.rules` |
| [`src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/lib.rs) | 未着手 |  |
| [`src/scopes.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/scopes.rs) | 未着手 | `effect.escape` |
| [`src/sparse.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/sparse.rs) | 未着手 | `test` |
| [`src/tests.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/tests.rs) | 未着手 | `effect.use` `test` `type.inference` |
| [`src/ty.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/ty.rs) | [integer-constraints](PAIRS.md#integer-constraints) · [integer-rollback](PAIRS.md#integer-rollback) · [union-trace](PAIRS.md#union-trace) | `data.basic` `data.tuple` `effect.async` `effect.escape` `effect.handler` `effect.use` `effect.with` `error.decl` `fn.operator` `lex.literal` `lsp.hover` `target.unspecified` `trait.builtin` `type.effect-bound` `type.inference` `type.rules` |
