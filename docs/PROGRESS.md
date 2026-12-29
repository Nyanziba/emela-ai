# 前回の検証からの変更

比較元は [`cabf2c6472`](https://github.com/Nyanziba/emela-ai/tree/cabf2c6472b70cc60fb24465eabcc193a8019bc8) です。

- [spec `47c373e26e` → `29cb3b07a9`](https://github.com/emela-lang/spec/compare/47c373e26e09dc0f3d816dd233759e9ce6121cd5...29cb3b07a92c54a857a5b5591c907092fae75cb2)
- [emela `8e113a0eb1` → `02b675477c`](https://github.com/emela-lang/emela/compare/8e113a0eb16fde5c127f7bf938da62393ae7cc33...02b675477c377b3e4341504c0b85946aec2e3016)

仕様 33 節、実装・テスト・ビルド入力 220 ファイルに変更があり、前回の対応のうち 44 組に直接、3 組に定理の参照を通じて関わります。

同名は前回と今回の両方に登録された名前の数です。命題や証明の内容は変わり得ます。改名は削除と追加に数えます。1 節に対応があっても、節全体の検証を意味しません。

## 版ごとの照合

現在のライブラリと評価手順に対応する[検証記録](../history/)です。入力数は 1 環境あたりです。分割の候補は公開例だけで選び、一意に決まって残りの例も通った数を対象数で割っています。

| 記録 | 仕様 | ライブラリと利用例の入力 | コンパイラ側の定理 | 分割の選択 | 回答の採点 |
|---|---|---:|---:|---:|---|
| [main `02b675477c`](../history/main-02b675477c-0e3826903e346075.json) | [`29cb3b07a9`](https://github.com/emela-lang/spec/tree/29cb3b07a92c54a857a5b5591c907092fae75cb2) | 68,950 | 548 | 4/5 | [typed](../bench/updates/v0.29.3-typed.json)（別の版から再採点）、[vocabulary](../bench/updates/v0.29.3.json)（別の版から再採点） |
| [v0.29.3 `6368ef0932`](../history/v0.29.3-6368ef0932-f750dc1ca7958a12.json) | [`9411eb3d96`](https://github.com/emela-lang/spec/tree/9411eb3d968012375812430106fe83279205a3a9) | 68,950 | 対象外 | 4/5 | [typed](../bench/updates/v0.29.3-typed.json)（同じ版）、[vocabulary](../bench/updates/v0.29.3.json)（同じ版） |

## 同じ入力で確かめた版の違い

公開 API は Map と Set の `any` と `all` です。依存先の重複は拒否時の診断番号、[定数の束縛](../emela-lean/tests/bindings.emel)は定数の位置に出た E3108 の件数です。パターン全体に出る 1 件は除きます。

JS・ネイティブ・Wasm の欄は[値の自己比較](../emela-lean/tests/structural.emel)で Lean モデルと異なった組数です。最後の欄は、ライブラリの参照仕様と各版の同梱仕様で本文が異なる関連節です。[実例と解釈](UPSTREAM.md)も参照してください。

| コンパイラ | 公開 API | 依存先の重複 | 定数の束縛 | JS | ネイティブ | Wasm | 仕様の差 |
|---|---:|---|---:|---:|---:|---:|---|
| `emela 0.29.3+02b6754` | 4/4 | E2308 | 3 | 0/48 | 0/48 | 0/48 | なし |
| `emela 0.29.3+6368ef0` | 0/4 | 番号なし | 0 | 6/48 | 0/48 | 0/48 | なし |

## 保存した回答の成績

同一の回答は再採点しても 1 回だけ集計します。トークンは失敗を含む入力と出力の合計です。[測定条件と限界](../bench/updates/README.md)も参照してください。

| 生成時の Emela | モデル | 制約 | 渡した情報 | 初回成功 | 最終成功 | 入出力トークン | 成功あたり |
|---|---|---|---|---:|---:|---:|---:|
| `emela 0.29.3+6368ef0` | `qwen2.5-coder:3b` | [typed](../bench/updates/v0.29.3-typed.json) | brief | 9/12 | 9/12 | 5,410 | 601.1 |
| `emela 0.29.3+6368ef0` | `qwen2.5-coder:3b` | [typed](../bench/updates/v0.29.3-typed.json) | plan | 8/12 | 8/12 | 1,705 | 213.1 |
| `emela 0.29.3+6368ef0` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/v0.29.3.json) | brief | 3/12 | 3/12 | 5,560 | 1853.3 |
| `emela 0.29.3+6368ef0` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/v0.29.3.json) | hint | 2/12 | 2/12 | 5,233 | 2616.5 |
| `emela 0.29.3+6368ef0` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/v0.29.3.json) | usage | 1/12 | 1/12 | 11,624 | 11624.0 |

## 分割の候補を先に実行した場合の試算

生成時と同じ版で最初の公開例から 1 式に決まった問は、誤答でもそのまま採用します。残りは保存した回答を使い、再試行や失敗を含むモデルの呼び出しだけを集計しました。新たにモデルを呼ぶ実験や、候補の実行時間を含む比較ではありません。

| 生成時の Emela | モデル | 制約 | 渡した情報 | 成功 | モデル呼び出し | 入出力トークン | 成功あたり |
|---|---|---|---|---:|---:|---:|---:|
| `emela 0.29.3+6368ef0` | `qwen2.5-coder:3b` | [typed](../bench/updates/v0.29.3-typed.json) | brief | 10/12 | 8 | 3,790 | 379.0 |
| `emela 0.29.3+6368ef0` | `qwen2.5-coder:3b` | [typed](../bench/updates/v0.29.3-typed.json) | plan | 10/12 | 8 | 1,164 | 116.4 |
| `emela 0.29.3+6368ef0` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/v0.29.3.json) | brief | 6/12 | 8 | 3,935 | 655.8 |
| `emela 0.29.3+6368ef0` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/v0.29.3.json) | hint | 6/12 | 8 | 3,693 | 615.5 |
| `emela 0.29.3+6368ef0` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/v0.29.3.json) | usage | 5/12 | 8 | 8,225 | 1645.0 |

<details>
<summary>前回のどの証明に変更が関わったか</summary>

| 組 | 変わった節・ファイル、または参照先 |
|---|---|
| [`array-bounds`](../emela-lean/docs/PAIRS.md#array-bounds) | `crates/emela-codegen-c/src/emela_runtime.c`、`crates/emela-codegen-js/src/runtime.mjs` |
| [`array-update`](../emela-lean/docs/PAIRS.md#array-update) | `crates/emela-codegen-c/src/emela_runtime.c`、`crates/emela-codegen-js/src/runtime.mjs` |
| [`backend-words`](../emela-lean/docs/PAIRS.md#backend-words) | `crates/emela-codegen-c/src/emela_runtime.h`、`crates/emela-codegen-c/src/emit/mod.rs`、`crates/emela-codegen-js/src/emit.rs`、`crates/emela-codegen-js/src/runtime.mjs`、`crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs`、`crates/emela-lir/src/heap/defects.rs` |
| [`bool-lowering`](../emela-lean/docs/PAIRS.md#bool-lowering) | `crates/emela-lir/src/from_core/value.rs` |
| [`buffers`](../emela-lean/docs/PAIRS.md#buffers) | `lsp.project` |
| [`byte-match`](../emela-lean/docs/PAIRS.md#byte-match) | `diag.list`、`crates/emela-types/src/exhaustiveness.rs`、`crates/emela-types/src/exhaustiveness/coverage.rs` |
| [`checked-arithmetic`](../emela-lean/docs/PAIRS.md#checked-arithmetic) | `crates/emela-codegen-c/src/emela_runtime.c`、`crates/emela-codegen-js/src/runtime.mjs` |
| [`diagnostic-codes`](../emela-lean/docs/PAIRS.md#diagnostic-codes) | `diag`、`diag.list`、`crates/emela-driver/src/diagnostic/code.rs` |
| [`diagnostic-location`](../emela-lean/docs/PAIRS.md#diagnostic-location) | `diag`、`lsp`、`crates/emela-driver/src/command/compiler.rs`、`crates/emela-lsp/src/convert.rs` |
| [`diagnostic-transition`](../emela-lean/docs/PAIRS.md#diagnostic-transition) | `diag.list`、`effect.with`、`grammar.expr`、`crates/emela-driver/src/diagnostic/code.rs`、`crates/emela-driver/src/diagnostic/types.rs` |
| [`editor-position`](../emela-lean/docs/PAIRS.md#editor-position) | `lsp`、`crates/emela-lsp/src/convert.rs`、`crates/emela-lsp/src/server.rs` |
| [`eliminate`](../emela-lean/docs/PAIRS.md#eliminate) | `crates/emela-core/src/opt/mod.rs` |
| [`feature-flags`](../emela-lean/docs/PAIRS.md#feature-flags) | `diag.list` |
| [`finite-match`](../emela-lean/docs/PAIRS.md#finite-match) | `diag.list`、`crates/emela-types/src/exhaustiveness.rs` |
| [`format`](../emela-lean/docs/PAIRS.md#format) | `crates/emela-cli/src/main.rs`、`crates/emela-lsp/src/server.rs` |
| [`index-expression`](../emela-lean/docs/PAIRS.md#index-expression) | `grammar.expr`、`crates/emela-codegen-c/src/emela_runtime.h`、`crates/emela-codegen-c/src/emit/mod.rs`、`crates/emela-codegen-js/src/emit.rs`、`crates/emela-codegen-js/src/runtime.mjs`、`crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs`、`crates/emela-lir/src/heap/defects.rs`、`crates/emela-resolve/src/hir.rs`、`crates/emela-types/src/body.rs` |
| [`integer-alternative`](../emela-lean/docs/PAIRS.md#integer-alternative) | `type.rules`、`crates/emela-types/src/infer.rs` |
| [`integer-constraints`](../emela-lean/docs/PAIRS.md#integer-constraints) | `type.rules`、`crates/emela-types/src/infer.rs` |
| [`integer-rollback`](../emela-lean/docs/PAIRS.md#integer-rollback) | `diag.list`、`type.rules`、`crates/emela-types/src/body.rs`、`crates/emela-types/src/infer.rs` |
| [`iterations`](../emela-lean/docs/PAIRS.md#iterations) | `fn.loop` |
| [`keywords`](../emela-lean/docs/PAIRS.md#keywords) | `kw.contextual` |
| [`literals`](../emela-lean/docs/PAIRS.md#literals) | `crates/emela-types/src/body.rs` |
| [`main`](../emela-lean/docs/PAIRS.md#main) | `crates/emela-codegen-c/src/emela_runtime.c`、`crates/emela-codegen-js/src/runtime.mjs` |
| [`manifest-code`](../emela-lean/docs/PAIRS.md#manifest-code) | `diag.list`、`crates/emela-cli/src/main.rs`、`crates/emela-cli/src/pome.rs`、`crates/emela-driver/src/command/compiler.rs`、`crates/emela-driver/src/project/pome.rs`、`crates/emela-pome/src/manifest.rs` |
| [`manifest-overlap`](../emela-lean/docs/PAIRS.md#manifest-overlap) | `diag.list`、`crates/emela-cli/src/pome.rs`、`crates/emela-driver/src/project/pome.rs`、`crates/emela-pome/src/manifest.rs` |
| [`match-guards`](../emela-lean/docs/PAIRS.md#match-guards) | `diag.list`、`crates/emela-types/src/exhaustiveness.rs` |
| [`match-lists`](../emela-lean/docs/PAIRS.md#match-lists) | `crates/emela-types/src/exhaustiveness.rs` |
| [`match-literals`](../emela-lean/docs/PAIRS.md#match-literals) | `crates/emela-types/src/exhaustiveness.rs`、`crates/emela-types/src/exhaustiveness/coverage.rs` |
| [`match-matrix`](../emela-lean/docs/PAIRS.md#match-matrix) | `crates/emela-types/src/exhaustiveness.rs` |
| [`numerals`](../emela-lean/docs/PAIRS.md#numerals) | `crates/emela-resolve/src/hir.rs`、`crates/emela-resolve/src/resolve/lower/exprs.rs`、`crates/emela-types/src/body.rs` |
| [`pipeline`](../emela-lean/docs/PAIRS.md#pipeline) | `grammar.expr`、`crates/emela-codegen-c/src/emela_runtime.h`、`crates/emela-codegen-c/src/emit/mod.rs`、`crates/emela-codegen-js/src/emit.rs`、`crates/emela-codegen-js/src/runtime.mjs`、`crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs`、`crates/emela-lir/src/heap/defects.rs` |
| [`pratt`](../emela-lean/docs/PAIRS.md#pratt) | `grammar.expr` |
| [`process-parens`](../emela-lean/docs/PAIRS.md#process-parens) | `diag.list`、`effect.layer`、`effect.with`、`Cargo.toml`、`crates/emela-driver/src/diagnostic/code.rs`、`crates/emela-driver/src/diagnostic/types.rs` |
| [`rounding`](../emela-lean/docs/PAIRS.md#rounding) | `crates/emela-codegen-js/src/runtime.mjs` |
| [`rows`](../emela-lean/docs/PAIRS.md#rows) | `effect.with`、`type.rules`、`crates/emela-lir/src/from_core/pat.rs`、`crates/emela-types/src/body/errors.rs` |
| [`search-targets`](../emela-lean/docs/PAIRS.md#search-targets) | `crates/emela-codegen-c/src/emela_runtime.c`、`crates/emela-codegen-c/src/emela_runtime.h`、`crates/emela-codegen-c/src/emit/mod.rs`、`crates/emela-codegen-js/src/emit.rs`、`crates/emela-codegen-js/src/runtime.mjs`、`crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs`、`crates/emela-lir/src/heap/defects.rs` |
| [`stable-sort`](../emela-lean/docs/PAIRS.md#stable-sort) | `trait.builtin` |
| [`supply-form`](../emela-lean/docs/PAIRS.md#supply-form) | `effect.layer`、`effect.with` |
| [`tail`](../emela-lean/docs/PAIRS.md#tail) | `fn.loop` |
| [`targets`](../emela-lean/docs/PAIRS.md#targets) | `crates/emela-cli/src/main.rs` |
| [`text-expression`](../emela-lean/docs/PAIRS.md#text-expression) | `grammar.expr`、`crates/emela-codegen-c/src/emela_runtime.h`、`crates/emela-codegen-c/src/emit/mod.rs`、`crates/emela-codegen-js/src/emit.rs`、`crates/emela-codegen-js/src/runtime.mjs`、`crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs`、`crates/emela-lir/src/heap/defects.rs`、`crates/emela-resolve/src/hir.rs`、`crates/emela-types/src/body.rs` |
| [`union-trace`](../emela-lean/docs/PAIRS.md#union-trace) | `type.rules`、`crates/emela-types/src/infer.rs` |
| [`unsigned-stage`](../emela-lean/docs/PAIRS.md#unsigned-stage) | `diag.list` |
| [`unwind`](../emela-lean/docs/PAIRS.md#unwind) | `effect.with`、`crates/emela-core/lib/rootstock/scheduler.emel` |
| [`array-fusion`](../emela-lean/docs/PAIRS.md#array-fusion) | 定理を参照　[`array-update`](../emela-lean/docs/PAIRS.md#array-update) |
| [`checked-index`](../emela-lean/docs/PAIRS.md#checked-index) | 定理を参照　[`checked-arithmetic`](../emela-lean/docs/PAIRS.md#checked-arithmetic)、[`literals`](../emela-lean/docs/PAIRS.md#literals) |
| [`intervals`](../emela-lean/docs/PAIRS.md#intervals) | 定理を参照　[`backend-words`](../emela-lean/docs/PAIRS.md#backend-words)、[`pipeline`](../emela-lean/docs/PAIRS.md#pipeline) |

</details>

## 同名の定理で記述が変わった箇所

同名 638 件中、定理の宣言行と続く字下げ部分に差があるものは 4 件です。行の移動だけでは数えません。定義や仮定の変更で、同じ記述でも意味が変わることがあります。

- `Emela.DiagnosticCodes.cardinalities`　[前回](https://github.com/Nyanziba/emela-ai/blob/cabf2c6472b70cc60fb24465eabcc193a8019bc8/emela-lean/Emela/DiagnosticCodes.lean#L51) → [今回](../emela-lean/Emela/DiagnosticCodes.lean#L51)
- `Emela.DiagnosticCodes.retired_codes`　[前回](https://github.com/Nyanziba/emela-ai/blob/cabf2c6472b70cc60fb24465eabcc193a8019bc8/emela-lean/Emela/DiagnosticCodes.lean#L117) → [今回](../emela-lean/Emela/DiagnosticCodes.lean#L117)
- `Emela.ManifestCheck.any_duplicate`　[前回](https://github.com/Nyanziba/emela-ai/blob/cabf2c6472b70cc60fb24465eabcc193a8019bc8/emela-lean/Emela/ManifestCheck.lean#L54) → [今回](../emela-lean/Emela/ManifestCheck.lean#L64)
- `Emela.ManifestCheck.detects`　[前回](https://github.com/Nyanziba/emela-ai/blob/cabf2c6472b70cc60fb24465eabcc193a8019bc8/emela-lean/Emela/ManifestCheck.lean#L41) → [今回](../emela-lean/Emela/ManifestCheck.lean#L41)

## 対応と定理の増減

| 対象 | 前回 | 同名 | 追加 | 削除 | 今回 |
|---|---:|---:|---:|---:|---:|
| 照合対象のライブラリ関数 | 21 | 21 | 1 | 0 | 22 |
| 仕様と実装の対応 | 71 | 71 | 5 | 0 | 76 |
| 対応する仕様の節 | 77 | 77 | 6 | 0 | 83 |
| 対応する実装 | 78 | 77 | 6 | 1 | 83 |
| コンパイラ・標準ライブラリの定理 | 512 | 510 | 38 | 2 | 548 |
| DataProof の定理 | 83 | 83 | 6 | 0 | 89 |
| GridProof の定理 | 27 | 27 | 0 | 0 | 27 |
| ExampleProof の定理 | 18 | 18 | 3 | 0 | 21 |

### 照合対象のライブラリ関数の追加

- [`Data.split_at_cuts`](../data/src/lib.emel#L128)

### 仕様と実装の対応の追加

- [`binding-const`](../emela-lean/docs/PAIRS.md#binding-const)
- [`hidden-examples`](../emela-lean/docs/PAIRS.md#hidden-examples)
- [`int-spelling`](../emela-lean/docs/PAIRS.md#int-spelling)
- [`ordered-predicates`](../emela-lean/docs/PAIRS.md#ordered-predicates)
- [`structural-self`](../emela-lean/docs/PAIRS.md#structural-self)

### 対応する仕様の節の追加

- [`api.std.map`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/library/api.md#L439)
- [`api.std.set`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/library/api.md#L466)
- [`data.const`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/language/05-data.md#L91)
- [`fn.block`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/language/06-functions.md#L51)
- [`lib.api-rules`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/library/15-stdlib.md#L243)
- [`trait.derive`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/language/10-traits.md#L108)

### 対応する実装の追加

- [`crates/emela-codegen-js/src/emit/equality.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-codegen-js/src/emit/equality.rs#L38)
- [`crates/emela-core/lib/std/map.emel`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/lib/std/map.emel#L142)
- [`crates/emela-core/lib/std/set.emel`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/lib/std/set.emel#L54)
- [`crates/emela-pome/src/project.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-pome/src/project.rs#L47)
- [`crates/emela-types/src/check.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-types/src/check.rs#L538)
- [`crates/emela-types/src/diagnostic.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-types/src/diagnostic.rs#L175)

### 対応する実装の削除

- `crates/emela-driver/src/diagnostic/mod.rs`

### コンパイラ・標準ライブラリの定理の追加

- [`Emela.BindingCheck.accepted_iff`](../emela-lean/Emela/BindingCheck.lean#L22)
- [`Emela.BindingCheck.all_occurrences`](../emela-lean/Emela/BindingCheck.lean#L26)
- [`Emela.BindingCheck.changed_iff`](../emela-lean/Emela/BindingCheck.lean#L38)
- [`Emela.BindingCheck.location_iff`](../emela-lean/Emela/BindingCheck.lean#L14)
- [`Emela.BindingCheck.no_secondary_errors`](../emela-lean/Emela/BindingCheck.lean#L19)
- [`Emela.BindingCheck.registered`](../emela-lean/Emela/BindingCheck.lean#L43)
- [`Emela.BindingCheck.whole_iff`](../emela-lean/Emela/BindingCheck.lean#L10)
- [`Emela.DiagnosticCodes.lint_not_listed`](../emela-lean/Emela/DiagnosticCodes.lean#L125)
- [`Emela.DiagnosticCodes.retired_still_bound`](../emela-lean/Emela/DiagnosticCodes.lean#L123)
- [`Emela.HiddenExamples.bounded`](../emela-lean/Emela/HiddenExamples.lean#L68)
- [`Emela.HiddenExamples.dedup`](../emela-lean/Emela/HiddenExamples.lean#L22)
- [`Emela.HiddenExamples.membership`](../emela-lean/Emela/HiddenExamples.lean#L11)
- [`Emela.HiddenExamples.no_repeats`](../emela-lean/Emela/HiddenExamples.lean#L35)
- [`Emela.HiddenExamples.preserves_empty`](../emela-lean/Emela/HiddenExamples.lean#L59)
- [`Emela.HiddenExamples.visible_iff`](../emela-lean/Emela/HiddenExamples.lean#L38)
- [`Emela.HiddenExamples.wildcard_iff`](../emela-lean/Emela/HiddenExamples.lean#L48)
- [`Emela.IntSpelling.direct_iff`](../emela-lean/Emela/IntSpelling.lean#L12)
- [`Emela.IntSpelling.exact_range`](../emela-lean/Emela/IntSpelling.lean#L36)
- [`Emela.IntSpelling.exception_iff`](../emela-lean/Emela/IntSpelling.lean#L17)
- [`Emela.IntSpelling.minimum`](../emela-lean/Emela/IntSpelling.lean#L31)
- [`Emela.ManifestCheck.changed_exactly_on_duplicates`](../emela-lean/Emela/ManifestCheck.lean#L59)
- [`Emela.ManifestCheck.code_matches`](../emela-lean/Emela/ManifestCheck.lean#L46)
- [`Emela.ManifestCheck.collision_registered`](../emela-lean/Emela/ManifestCheck.lean#L68)
- [`Emela.OrderedPredicates.all_result`](../emela-lean/Emela/OrderedPredicates.lean#L71)
- [`Emela.OrderedPredicates.all_visited`](../emela-lean/Emela/OrderedPredicates.lean#L47)
- [`Emela.OrderedPredicates.any_result`](../emela-lean/Emela/OrderedPredicates.lean#L62)
- [`Emela.OrderedPredicates.first_stop`](../emela-lean/Emela/OrderedPredicates.lean#L55)
- [`Emela.OrderedPredicates.scan_append`](../emela-lean/Emela/OrderedPredicates.lean#L31)
- [`Emela.OrderedPredicates.set_projection`](../emela-lean/Emela/OrderedPredicates.lean#L80)
- [`Emela.OrderedPredicates.tree_order`](../emela-lean/Emela/OrderedPredicates.lean#L41)
- [`Emela.Structural.inspect_all`](../emela-lean/Emela/Structural.lean#L41)
- [`Emela.Structural.nested_witness`](../emela-lean/Emela/Structural.lean#L106)
- [`Emela.Structural.omitted_flag_iff`](../emela-lean/Emela/Structural.lean#L101)
- [`Emela.Structural.self_with_flag`](../emela-lean/Emela/Structural.lean#L84)
- [`Emela.Structural.shortcut_leaf`](../emela-lean/Emela/Structural.lean#L37)
- [`Emela.Structural.shortcut_object`](../emela-lean/Emela/Structural.lean#L33)
- [`Emela.Structural.sound_flag`](../emela-lean/Emela/Structural.lean#L74)
- [`Emela.Structural.typed_self`](../emela-lean/Emela/Structural.lean#L97)

### コンパイラ・標準ライブラリの定理の削除

- `Emela.ManifestCheck.absent_from_tables`
- `Emela.ManifestCheck.code_missing`

### DataProof の定理の追加

- [`DataProof.cuts_checked`](../data/verification/DataProof/Cuts.lean#L86)
- [`DataProof.cuts_cover_once`](../data/verification/DataProof/Cuts.lean#L91)
- [`DataProof.cuts_endpoints`](../data/verification/DataProof/Cuts.lean#L96)
- [`DataProof.cuts_negative`](../data/verification/DataProof/Cuts.lean#L77)
- [`DataProof.cuts_reassemble`](../data/verification/DataProof/Cuts.lean#L107)
- [`DataProof.cuts_total`](../data/verification/DataProof/Cuts.lean#L81)

### ExampleProof の定理の追加

- [`ExampleProof.cut_example_ambiguous`](../examples/verification/ExampleProof.lean#L234)
- [`ExampleProof.cut_probe_distinguishes`](../examples/verification/ExampleProof.lean#L242)
- [`ExampleProof.cuts_need_positions`](../examples/verification/ExampleProof.lean#L220)

## 変更された箇所で、今回も直接の対応がないもの

### 節（19）

- [`cmd`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/tooling/commands.md#L1)
- [`cmd.lint`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/tooling/commands.md#L259)
- [`effect`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/language/08-effects.md#L1)
- [`effect.label`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/language/08-effects.md#L390)
- [`effect.use`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/language/08-effects.md#L46)
- [`fn`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/language/06-functions.md#L1)
- [`glossary`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/glossary.md#L1)
- [`glossary.terms`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/glossary.md#L51)
- [`grammar`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/grammar.md#L1)
- [`grammar.decl`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/grammar.md#L38)
- [`kw`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/language/03-keywords.md#L1)
- [`lsp.code-action`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/tooling/lsp.md#L215)
- [`lsp.completion`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/tooling/lsp.md#L162)
- [`lsp.hover`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/tooling/lsp.md#L63)
- [`module`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/language/04-modules.md#L1)
- [`module.pub-signature`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/language/04-modules.md#L89)
- [`module.resolution`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/language/04-modules.md#L100)
- [`trait`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/language/10-traits.md#L1)
- [`type`](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/language/09-types.md#L1)

### 実装（63）

- [`crates/emela-codegen-c/src/emela_unicode.inc`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-codegen-c/src/emela_unicode.inc)
- [`crates/emela-codegen-c/src/emela_unicode_tables.h`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-codegen-c/src/emela_unicode_tables.h)
- [`crates/emela-codegen-c/src/emit/value.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-codegen-c/src/emit/value.rs)
- [`crates/emela-codegen-c/src/lib.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-codegen-c/src/lib.rs)
- [`crates/emela-codegen-js/src/emit/assert.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-codegen-js/src/emit/assert.rs)
- [`crates/emela-codegen-js/src/emit/errors.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-codegen-js/src/emit/errors.rs)
- [`crates/emela-codegen-js/src/serve.mjs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-codegen-js/src/serve.mjs)
- [`crates/emela-codegen-wasm/src/emit/runtime/launch.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-codegen-wasm/src/emit/runtime/launch.rs)
- [`crates/emela-core/lib/std/file_system.emel`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/lib/std/file_system.emel)
- [`crates/emela-core/lib/std/process.mjs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/lib/std/process.mjs)
- [`crates/emela-core/src/ir.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/ir.rs)
- [`crates/emela-core/src/ir/dump.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/ir/dump.rs)
- [`crates/emela-core/src/ir/typing.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/ir/typing.rs)
- [`crates/emela-core/src/ir/verify.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/ir/verify.rs)
- [`crates/emela-core/src/lower.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/lower.rs)
- [`crates/emela-core/src/lower/builtin_handler.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/lower/builtin_handler.rs)
- [`crates/emela-core/src/lower/expr.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/lower/expr.rs)
- [`crates/emela-core/src/lower/fiber.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/lower/fiber.rs)
- [`crates/emela-core/src/lower/suspend.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/lower/suspend.rs)
- [`crates/emela-core/src/mono.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/mono.rs)
- [`crates/emela-core/src/mono/derive.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/mono/derive.rs)
- [`crates/emela-core/src/opt/analysis/effect.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/opt/analysis/effect.rs)
- [`crates/emela-core/src/opt/ceval.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/opt/ceval.rs)
- [`crates/emela-core/src/opt/handlers.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/opt/handlers.rs)
- [`crates/emela-core/src/opt/reduce/beta.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/opt/reduce/beta.rs)
- [`crates/emela-core/src/opt/reduce/cse.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/opt/reduce/cse.rs)
- [`crates/emela-core/src/opt/reduce/iota.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/opt/reduce/iota.rs)
- [`crates/emela-core/src/opt/reduce/zeta.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/opt/reduce/zeta.rs)
- [`crates/emela-core/src/opt/suspension.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-core/src/opt/suspension.rs)
- [`crates/emela-driver/src/backend/c.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/backend/c.rs)
- [`crates/emela-driver/src/backend/testing.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/backend/testing.rs)
- [`crates/emela-driver/src/command/doctor.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/command/doctor.rs)
- [`crates/emela-driver/src/ide/actions.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/ide/actions.rs)
- [`crates/emela-driver/src/ide/actions/quickfix.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/ide/actions/quickfix.rs)
- [`crates/emela-driver/src/ide/complete.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/ide/complete.rs)
- [`crates/emela-driver/src/ide/documentation.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/ide/documentation.rs)
- [`crates/emela-driver/src/ide/hover.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/ide/hover.rs)
- [`crates/emela-driver/src/ide/signature.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/ide/signature.rs)
- [`crates/emela-driver/src/ide/structure.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/ide/structure.rs)
- [`crates/emela-driver/src/lib.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/lib.rs)
- [`crates/emela-driver/src/output/lock.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/output/lock.rs)
- [`crates/emela-driver/src/output/mod.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/output/mod.rs)
- [`crates/emela-driver/src/pipeline.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/pipeline.rs)
- [`crates/emela-driver/src/run.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-driver/src/run.rs)
- [`crates/emela-fmt/src/printer/exprs.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-fmt/src/printer/exprs.rs)
- [`crates/emela-lir/src/analysis/reach.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-lir/src/analysis/reach.rs)
- [`crates/emela-lir/src/dump.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-lir/src/dump.rs)
- [`crates/emela-lir/src/from_core/derive.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-lir/src/from_core/derive.rs)
- [`crates/emela-lir/src/from_core/expr.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-lir/src/from_core/expr.rs)
- [`crates/emela-lir/src/opt/analysis/escape.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-lir/src/opt/analysis/escape.rs)
- [`crates/emela-lir/src/opt/drop_spec.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-lir/src/opt/drop_spec.rs)
- [`crates/emela-lir/src/repr.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-lir/src/repr.rs)
- [`crates/emela-lir/src/verify.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-lir/src/verify.rs)
- [`crates/emela-lsp/src/bundled.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-lsp/src/bundled.rs)
- [`crates/emela-pome/src/edit.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-pome/src/edit.rs)
- [`crates/emela-resolve/src/resolve.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-resolve/src/resolve.rs)
- [`crates/emela-types/src/body/calls.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-types/src/body/calls.rs)
- [`crates/emela-types/src/body/items.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-types/src/body/items.rs)
- [`crates/emela-types/src/body/methods.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-types/src/body/methods.rs)
- [`crates/emela-types/src/decl/lower.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-types/src/decl/lower.rs)
- [`crates/emela-types/src/decl/traits.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-types/src/decl/traits.rs)
- [`crates/emela-types/src/exhaustiveness/tests.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-types/src/exhaustiveness/tests.rs)
- [`crates/emela-types/src/scopes.rs`](https://github.com/emela-lang/emela/blob/02b675477c377b3e4341504c0b85946aec2e3016/crates/emela-types/src/scopes.rs)
