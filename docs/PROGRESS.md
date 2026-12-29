# 前回の検証からの変更

比較元は [`f23f8c3959`](https://github.com/Nyanziba/emela-ai/tree/f23f8c39592617d21135cae4bdaf799946e41bdd) です。

- [emela `4cbafa0e89` → `85a1898f21`](https://github.com/emela-lang/emela/compare/4cbafa0e896970a7aa1e94787584645f00a56a8e...85a1898f2164b74ef728de9f913a87dc31f4afbf)
- [spec `b82d32ae9b` → `6242b6cafc`](https://github.com/emela-lang/spec/compare/b82d32ae9b8b0d1da0820c9608b48553a1b50e10...6242b6cafc397cc1192b4ceb1358adcc04acf474)

仕様 29 節、実装・テスト・ビルド入力 112 ファイルに変更があり、前回の対応のうち 45 組に直接、8 組に定理の参照を通じて関わります。

同名は前回と今回の両方に登録された名前の数です。命題や証明の内容は変わり得ます。改名は削除と追加に数えます。1 節に対応があっても、節全体の検証を意味しません。

## 版ごとの照合

現在のライブラリと評価手順に対応する[検証記録](../history/)です。入力数は 1 環境あたりです。分割の候補は公開例だけで選び、一意に決まって残りの例も通った数を対象数で割っています。採点件数は直接選択と再試行を含みます。括弧内の番号は実測に使ったログを示します。

| 記録 | 仕様 | ライブラリと利用例の入力 | コンパイラ側の定理 | 分割の選択 | 回答の採点 |
|---|---|---:|---:|---:|---|
| [main `85a1898f21`](../history/main-85a1898f21-d373bba65dda36f3.json) | [`6242b6cafc`](https://github.com/emela-lang/spec/tree/6242b6cafc397cc1192b4ceb1358adcc04acf474) | 68,950 | 600 | 4/5 | 別の版から再採点 120 件（[1](../bench/updates/installed-aa404b0-typed.json)・[2](../bench/updates/main-8021dc2e73d1-small.json)・[3](../bench/updates/main-8021dc2e73d1-typed.json)・[4](../bench/updates/main-8021dc2e73d1.json)） |
| [v0.29.3 `6368ef0932`](../history/v0.29.3-6368ef0932-a007a58b07f91859.json) | [`9411eb3d96`](https://github.com/emela-lang/spec/tree/9411eb3d968012375812430106fe83279205a3a9) | 68,950 | 対象外 | 4/5 | 別の版から再採点 120 件（[1](../bench/updates/installed-aa404b0-typed.json)・[2](../bench/updates/main-8021dc2e73d1-small.json)・[3](../bench/updates/main-8021dc2e73d1-typed.json)・[4](../bench/updates/main-8021dc2e73d1.json)） |

## 同じ入力で確かめた版の違い

公開 API は Map と Set の `any` と `all` です。依存先の重複は拒否時の診断番号、[定数の束縛](../emela-lean/tests/bindings.emel)は定数の位置に出た E3108 の件数です。パターン全体に出る 1 件は除きます。

JS・ネイティブ・Wasm の欄は[値の自己比較](../emela-lean/tests/structural.emel)で Lean モデルと異なった組数です。最後の欄は、ライブラリの参照仕様と各版の同梱仕様で本文が異なる関連節です。[実例と解釈](UPSTREAM.md)も参照してください。

| コンパイラ | 公開 API | 依存先の重複 | 定数の束縛 | JS | ネイティブ | Wasm | 仕様の差 |
|---|---:|---|---:|---:|---:|---:|---|
| `emela 0.29.3+85a1898` | 4/4 | E2308 | 3 | 0/48 | 0/48 | 0/48 | なし |
| `emela 0.29.3+6368ef0` | 0/4 | 番号なし | 0 | 6/48 | 0/48 | 0/48 | なし |

## 実測したモデル呼び出しと成績

同一の回答は再採点しても 1 回だけ集計します。トークンは失敗を含む入力と出力の合計です。呼び出しは再試行を含む生成回数です。直接選択は最初にモデルを使わず式を返した問数です。example-plan は公開例を実行して候補を選び、残りは plan と同じ条件で解きます。[測定条件と限界](../bench/updates/README.md)も参照してください。

| 生成時の Emela | モデル | ログ番号・制約 | 方式 | 初回成功 | 最終成功 | 入出力トークン | 成功あたり | 呼び出し | 直接選択 |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `emela 0.29.2+aa404b0` | `qwen2.5-coder:3b` | [1 · typed](../bench/updates/installed-aa404b0-typed.json) | plan | 8/12 | 8/12 | 1,705 | 213.1 | 12 | 0 |
| `emela 0.29.2+aa404b0` | `qwen2.5-coder:3b` | [1 · typed](../bench/updates/installed-aa404b0-typed.json) | example-plan | 10/12 | 10/12 | 1,164 | 116.4 | 8 | 4 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:0.5b` | [2 · typed](../bench/updates/main-8021dc2e73d1-small.json) | plan | 5/12 | 5/12 | 1,791 | 358.2 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:0.5b` | [2 · typed](../bench/updates/main-8021dc2e73d1-small.json) | example-plan | 8/12 | 8/12 | 1,204 | 150.5 | 8 | 4 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [3 · typed](../bench/updates/main-8021dc2e73d1-typed.json) | brief | 9/12 | 9/12 | 5,410 | 601.1 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [3 · typed](../bench/updates/main-8021dc2e73d1-typed.json) | plan | 8/12 | 8/12 | 1,705 | 213.1 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [3 · typed](../bench/updates/main-8021dc2e73d1-typed.json) | example-plan | 10/12 | 10/12 | 1,164 | 116.4 | 8 | 4 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [4 · vocabulary](../bench/updates/main-8021dc2e73d1.json) | brief | 3/12 | 3/12 | 5,560 | 1853.3 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [4 · vocabulary](../bench/updates/main-8021dc2e73d1.json) | hint | 2/12 | 2/12 | 5,233 | 2616.5 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [4 · vocabulary](../bench/updates/main-8021dc2e73d1.json) | usage | 1/12 | 1/12 | 11,624 | 11624.0 | 12 | 0 |

### [`qwen2.5-coder:3b` と `emela 0.29.2+aa404b0` の公開例による選択](../bench/updates/installed-aa404b0-typed.json)

分割の対象だけを示します。残った式が 1 個なら直接採用し、それ以外は通常の候補で生成します。各欄の矢印は同じ課題の plan → example-plan です。成否には先頭の例以外の採点も含みます。

| 課題 | 残った数 / 試した数 | 公開例で選んだ式 | 成否 | 呼び出し | 入出力トークン |
|---|---:|---|---|---:|---:|
| `cut_points` | 2/3 | 保留 | 不合格 → 不合格 | 1 → 1 | 156 → 156 |
| `cut_reverse_args` | 1/3 | `Data.split_at_cuts(size, marks)` | 不合格 → 合格 | 1 → 0 | 134 → 0 |
| `cut_count` | 1/3 | `List.length(Data.split_at_cuts(limit, points))` | 不合格 → 合格 | 1 → 0 | 127 → 0 |
| `frames_count` | 1/3 | `List.length(Data.windows(data, n))` | 合格 → 合格 | 1 → 0 | 141 → 0 |
| `ranges_for_list` | 1/3 | `Data.chunk_ranges(List.length(tokens), stride)` | 合格 → 合格 | 1 → 0 | 139 → 0 |

### [`qwen2.5-coder:0.5b` と `emela 0.29.3+8021dc2` の公開例による選択](../bench/updates/main-8021dc2e73d1-small.json)

分割の対象だけを示します。残った式が 1 個なら直接採用し、それ以外は通常の候補で生成します。各欄の矢印は同じ課題の plan → example-plan です。成否には先頭の例以外の採点も含みます。

| 課題 | 残った数 / 試した数 | 公開例で選んだ式 | 成否 | 呼び出し | 入出力トークン |
|---|---:|---|---|---:|---:|
| `cut_points` | 2/3 | 保留 | 不合格 → 不合格 | 1 → 1 | 161 → 161 |
| `cut_reverse_args` | 1/3 | `Data.split_at_cuts(size, marks)` | 不合格 → 合格 | 1 → 0 | 136 → 0 |
| `cut_count` | 1/3 | `List.length(Data.split_at_cuts(limit, points))` | 不合格 → 合格 | 1 → 0 | 127 → 0 |
| `frames_count` | 1/3 | `List.length(Data.windows(data, n))` | 不合格 → 合格 | 1 → 0 | 144 → 0 |
| `ranges_for_list` | 1/3 | `Data.chunk_ranges(List.length(tokens), stride)` | 合格 → 合格 | 1 → 0 | 161 → 0 |

### [`qwen2.5-coder:3b` と `emela 0.29.3+8021dc2` の公開例による選択](../bench/updates/main-8021dc2e73d1-typed.json)

分割の対象だけを示します。残った式が 1 個なら直接採用し、それ以外は通常の候補で生成します。各欄の矢印は同じ課題の plan → example-plan です。成否には先頭の例以外の採点も含みます。

| 課題 | 残った数 / 試した数 | 公開例で選んだ式 | 成否 | 呼び出し | 入出力トークン |
|---|---:|---|---|---:|---:|
| `cut_points` | 2/3 | 保留 | 不合格 → 不合格 | 1 → 1 | 156 → 156 |
| `cut_reverse_args` | 1/3 | `Data.split_at_cuts(size, marks)` | 不合格 → 合格 | 1 → 0 | 134 → 0 |
| `cut_count` | 1/3 | `List.length(Data.split_at_cuts(limit, points))` | 不合格 → 合格 | 1 → 0 | 127 → 0 |
| `frames_count` | 1/3 | `List.length(Data.windows(data, n))` | 合格 → 合格 | 1 → 0 | 141 → 0 |
| `ranges_for_list` | 1/3 | `Data.chunk_ranges(List.length(tokens), stride)` | 合格 → 合格 | 1 → 0 | 139 → 0 |

<details>
<summary>前回のどの証明に変更が関わったか</summary>

| 組 | 変わった節・ファイル、または参照先 |
|---|---|
| [`backend-words`](../emela-lean/docs/PAIRS.md#backend-words) | `crates/emela-codegen-c/src/emit/mod.rs`、`crates/emela-codegen-js/src/emit.rs` |
| [`binding-const`](../emela-lean/docs/PAIRS.md#binding-const) | `diag.list`、`crates/emela-types/src/body.rs`、`crates/emela-types/src/check.rs` |
| [`buffers`](../emela-lean/docs/PAIRS.md#buffers) | `lsp.capabilities` |
| [`byte-match`](../emela-lean/docs/PAIRS.md#byte-match) | `diag.list` |
| [`continuation`](../emela-lean/docs/PAIRS.md#continuation) | `crates/emela-syntax/src/lexer.rs`、`crates/emela-syntax/src/lexer/continuation.rs` |
| [`diagnostic-codes`](../emela-lean/docs/PAIRS.md#diagnostic-codes) | `diag`、`diag.bands`、`diag.list` |
| [`diagnostic-location`](../emela-lean/docs/PAIRS.md#diagnostic-location) | `diag`、`lex.source`、`lsp`、`crates/emela-syntax/src/lexer.rs` |
| [`diagnostic-transition`](../emela-lean/docs/PAIRS.md#diagnostic-transition) | `diag.list`、`crates/emela-syntax/src/validation.rs` |
| [`editor-position`](../emela-lean/docs/PAIRS.md#editor-position) | `lex.source`、`lsp`、`lsp.navigation`、`crates/emela-lsp/src/server.rs` |
| [`eliminate`](../emela-lean/docs/PAIRS.md#eliminate) | `crates/emela-core/src/opt/mod.rs` |
| [`exit`](../emela-lean/docs/PAIRS.md#exit) | `crates/emela-core/lib/std/process.emel` |
| [`feature-flags`](../emela-lean/docs/PAIRS.md#feature-flags) | `diag.list`、`intro.experimental`、`crates/emela-syntax/src/lib.rs` |
| [`finite-match`](../emela-lean/docs/PAIRS.md#finite-match) | `diag.list` |
| [`format`](../emela-lean/docs/PAIRS.md#format) | `fmt`、`crates/emela-cli/src/main.rs`、`crates/emela-fmt/src/lib.rs`、`crates/emela-lsp/src/server.rs` |
| [`hidden-examples`](../emela-lean/docs/PAIRS.md#hidden-examples) | `diag.list` |
| [`index-expression`](../emela-lean/docs/PAIRS.md#index-expression) | `crates/emela-codegen-c/src/emit/mod.rs`、`crates/emela-codegen-js/src/emit.rs`、`crates/emela-syntax/src/lexer.rs`、`crates/emela-types/src/body.rs` |
| [`int-spelling`](../emela-lean/docs/PAIRS.md#int-spelling) | `diag.list`、`crates/emela-types/src/body.rs` |
| [`integer-alternative`](../emela-lean/docs/PAIRS.md#integer-alternative) | `crates/emela-types/src/infer.rs` |
| [`integer-constraints`](../emela-lean/docs/PAIRS.md#integer-constraints) | `crates/emela-types/src/infer.rs` |
| [`integer-rollback`](../emela-lean/docs/PAIRS.md#integer-rollback) | `diag.list`、`crates/emela-types/src/body.rs`、`crates/emela-types/src/infer.rs` |
| [`keywords`](../emela-lean/docs/PAIRS.md#keywords) | `crates/emela-syntax/src/validation.rs` |
| [`literals`](../emela-lean/docs/PAIRS.md#literals) | `crates/emela-types/src/body.rs` |
| [`manifest-code`](../emela-lean/docs/PAIRS.md#manifest-code) | `diag.list`、`crates/emela-cli/src/main.rs` |
| [`manifest-overlap`](../emela-lean/docs/PAIRS.md#manifest-overlap) | `diag.list` |
| [`match-guards`](../emela-lean/docs/PAIRS.md#match-guards) | `diag.list` |
| [`named-supply`](../emela-lean/docs/PAIRS.md#named-supply) | `diag.list`、`crates/emela-types/src/body/with.rs` |
| [`names`](../emela-lean/docs/PAIRS.md#names) | `module.name` |
| [`numerals`](../emela-lean/docs/PAIRS.md#numerals) | `grammar.pattern`、`crates/emela-syntax/src/lexer.rs`、`crates/emela-types/src/body.rs` |
| [`pipeline`](../emela-lean/docs/PAIRS.md#pipeline) | `crates/emela-codegen-c/src/emit/mod.rs`、`crates/emela-codegen-js/src/emit.rs` |
| [`pipeline-cache`](../emela-lean/docs/PAIRS.md#pipeline-cache) | `crates/emela-core/src/opt/mod.rs` |
| [`pratt`](../emela-lean/docs/PAIRS.md#pratt) | `crates/emela-syntax/src/lib.rs` |
| [`process-parens`](../emela-lean/docs/PAIRS.md#process-parens) | `diag.list`、`crates/emela-core/lib/std/process.emel`、`crates/emela-types/src/body/with.rs` |
| [`public-signature`](../emela-lean/docs/PAIRS.md#public-signature) | `diag.list` |
| [`release-roots`](../emela-lean/docs/PAIRS.md#release-roots) | `crates/emela-core/src/ir.rs` |
| [`release-suspension`](../emela-lean/docs/PAIRS.md#release-suspension) | `crates/emela-codegen-js/src/emit/effects.rs`、`crates/emela-core/src/ir.rs` |
| [`rows`](../emela-lean/docs/PAIRS.md#rows) | `crates/emela-types/src/body/effects.rs`、`crates/emela-types/src/body/errors.rs` |
| [`search-targets`](../emela-lean/docs/PAIRS.md#search-targets) | `crates/emela-codegen-c/src/emit/mod.rs`、`crates/emela-codegen-js/src/emit.rs` |
| [`source`](../emela-lean/docs/PAIRS.md#source) | `lex.source`、`crates/emela-syntax/src/lexer.rs`、`crates/emela-syntax/src/lexer/continuation.rs` |
| [`structural-self`](../emela-lean/docs/PAIRS.md#structural-self) | `crates/emela-codegen-js/src/emit.rs` |
| [`supply-form`](../emela-lean/docs/PAIRS.md#supply-form) | `crates/emela-types/src/body/with.rs` |
| [`targets`](../emela-lean/docs/PAIRS.md#targets) | `crates/emela-cli/src/main.rs` |
| [`text-expression`](../emela-lean/docs/PAIRS.md#text-expression) | `lex.source`、`crates/emela-codegen-c/src/emit/mod.rs`、`crates/emela-codegen-js/src/emit.rs`、`crates/emela-syntax/src/lexer.rs`、`crates/emela-types/src/body.rs` |
| [`union-trace`](../emela-lean/docs/PAIRS.md#union-trace) | `crates/emela-types/src/infer.rs` |
| [`unsigned-stage`](../emela-lean/docs/PAIRS.md#unsigned-stage) | `diag.list`、`intro.experimental` |
| [`unwind`](../emela-lean/docs/PAIRS.md#unwind) | `crates/emela-core/lib/rootstock/scheduler.emel` |
| [`checked-arithmetic`](../emela-lean/docs/PAIRS.md#checked-arithmetic) | 定理を参照　[`literals`](../emela-lean/docs/PAIRS.md#literals) |
| [`checked-index`](../emela-lean/docs/PAIRS.md#checked-index) | 定理を参照　[`literals`](../emela-lean/docs/PAIRS.md#literals) |
| [`intervals`](../emela-lean/docs/PAIRS.md#intervals) | 定理を参照　[`backend-words`](../emela-lean/docs/PAIRS.md#backend-words)、[`pipeline`](../emela-lean/docs/PAIRS.md#pipeline) |
| [`iterations`](../emela-lean/docs/PAIRS.md#iterations) | 定理を参照　[`eliminate`](../emela-lean/docs/PAIRS.md#eliminate) |
| [`main`](../emela-lean/docs/PAIRS.md#main) | 定理を参照　[`exit`](../emela-lean/docs/PAIRS.md#exit) |
| [`match-lists`](../emela-lean/docs/PAIRS.md#match-lists) | 定理を参照　[`match-guards`](../emela-lean/docs/PAIRS.md#match-guards) |
| [`match-literals`](../emela-lean/docs/PAIRS.md#match-literals) | 定理を参照　[`match-guards`](../emela-lean/docs/PAIRS.md#match-guards) |
| [`match-matrix`](../emela-lean/docs/PAIRS.md#match-matrix) | 定理を参照　[`match-guards`](../emela-lean/docs/PAIRS.md#match-guards) |

</details>

## 同名の定理で記述が変わった箇所

同名 726 件中、定理の宣言行と続く字下げ部分に差があるものは 2 件です。行の移動だけでは数えません。定義や仮定の変更で、同じ記述でも意味が変わることがあります。

- `Emela.DiagnosticCodes.cardinalities`　[前回](https://github.com/Nyanziba/emela-ai/blob/f23f8c39592617d21135cae4bdaf799946e41bdd/emela-lean/Emela/DiagnosticCodes.lean#L51) → [今回](../emela-lean/Emela/DiagnosticCodes.lean#L51)
- `Emela.Features.no_extra_switches`　[前回](https://github.com/Nyanziba/emela-ai/blob/f23f8c39592617d21135cae4bdaf799946e41bdd/emela-lean/Emela/Features.lean#L61) → [今回](../emela-lean/Emela/Features.lean#L54)

## 対応と定理の増減

| 対象 | 前回 | 同名 | 追加 | 削除 | 今回 |
|---|---:|---:|---:|---:|---:|
| 照合対象のライブラリ関数 | 22 | 22 | 0 | 0 | 22 |
| 仕様と実装の対応 | 83 | 83 | 2 | 0 | 85 |
| 対応する仕様の節 | 88 | 88 | 1 | 0 | 89 |
| 対応する実装 | 94 | 94 | 0 | 0 | 94 |
| コンパイラ・標準ライブラリの定理 | 586 | 585 | 15 | 1 | 600 |
| DataProof の定理 | 89 | 89 | 0 | 0 | 89 |
| GridProof の定理 | 27 | 27 | 0 | 0 | 27 |
| ExampleProof の定理 | 25 | 25 | 0 | 0 | 25 |

### 仕様と実装の対応の追加

- [`continuation-cache`](../emela-lean/docs/PAIRS.md#continuation-cache)
- [`markup-stage`](../emela-lean/docs/PAIRS.md#markup-stage)

### 対応する仕様の節の追加

- [`fn.markup`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L335)

### コンパイラ・標準ライブラリの定理の追加

- [`Emela.DiagnosticCodes.markup_codes`](../emela-lean/Emela/DiagnosticCodes.lean#L128)
- [`Emela.Features.markup_unavailable`](../emela-lean/Emela/Features.lean#L58)
- [`Emela.Features.stable_or_missing`](../emela-lean/Emela/Features.lean#L49)
- [`Emela.LayoutCache.after_skip`](../emela-lean/Emela/LayoutCache.lean#L78)
- [`Emela.LayoutCache.agrees`](../emela-lean/Emela/LayoutCache.lean#L100)
- [`Emela.LayoutCache.bounds`](../emela-lean/Emela/LayoutCache.lean#L51)
- [`Emela.LayoutCache.hold`](../emela-lean/Emela/LayoutCache.lean#L14)
- [`Emela.LayoutCache.keep`](../emela-lean/Emela/LayoutCache.lean#L34)
- [`Emela.LayoutCache.newlines`](../emela-lean/Emela/LayoutCache.lean#L115)
- [`Emela.LayoutCache.refresh`](../emela-lean/Emela/LayoutCache.lean#L9)
- [`Emela.LayoutCache.remaining`](../emela-lean/Emela/LayoutCache.lean#L131)
- [`Emela.LayoutCache.reuse`](../emela-lean/Emela/LayoutCache.lean#L40)
- [`Emela.LayoutCache.skip_one`](../emela-lean/Emela/LayoutCache.lean#L30)
- [`Emela.LayoutCache.skipped_bound`](../emela-lean/Emela/LayoutCache.lean#L158)
- [`Emela.LayoutCache.suffix`](../emela-lean/Emela/LayoutCache.lean#L61)

### コンパイラ・標準ライブラリの定理の削除

- `Emela.Features.registry_delta`

## 変更された箇所で、今回も直接の対応がないもの

### 節（16）

- [`fmt.comment`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L93)
- [`fmt.markup`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L100)
- [`fn`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L1)
- [`fn.ensure`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L300)
- [`glossary`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/glossary.md#L1)
- [`glossary.terms`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/glossary.md#L51)
- [`grammar`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L1)
- [`grammar.markup`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L243)
- [`intro`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/01-principles.md#L1)
- [`lex`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L1)
- [`lsp.completion`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L163)
- [`module`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L1)
- [`pome.lock`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/pome.md#L65)
- [`pome.overview`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/pome.md#L1)
- [`target.js`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L1)
- [`target.js.module`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L11)

### 実装（49）

- [`crates/emela-codegen-c/src/emit/entry.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emit/entry.rs)
- [`crates/emela-codegen-c/src/emit/external.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emit/external.rs)
- [`crates/emela-codegen-c/src/emit/value.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emit/value.rs)
- [`crates/emela-codegen-c/src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/lib.rs)
- [`crates/emela-codegen-c/src/merge.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/merge.rs)
- [`crates/emela-codegen-c/src/names.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/names.rs)
- [`crates/emela-codegen-c/src/writer.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/writer.rs)
- [`crates/emela-codegen-js/src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/lib.rs)
- [`crates/emela-core/lib/std/command.c`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/command.c)
- [`crates/emela-core/lib/std/command.emel`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/command.emel)
- [`crates/emela-core/lib/std/command.mjs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/command.mjs)
- [`crates/emela-core/src/lower.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower.rs)
- [`crates/emela-core/src/opt/suspension.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/suspension.rs)
- [`crates/emela-core/src/sources.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/sources.rs)
- [`crates/emela-driver/src/check/analysis.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/check/analysis.rs)
- [`crates/emela-driver/src/check/attributes.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/check/attributes.rs)
- [`crates/emela-driver/src/check/test_fns.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/check/test_fns.rs)
- [`crates/emela-driver/src/frontend.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/frontend.rs)
- [`crates/emela-driver/src/js_host.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/js_host.rs)
- [`crates/emela-driver/src/lib.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/lib.rs)
- [`crates/emela-driver/src/pipeline.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/pipeline.rs)
- [`crates/emela-lir/src/opt/analysis/liveness.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/analysis/liveness.rs)
- [`crates/emela-lir/src/opt/analysis/ownership.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/analysis/ownership.rs)
- [`crates/emela-lir/src/opt/array_loops/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/array_loops/mod.rs)
- [`crates/emela-lir/src/opt/closure_sra.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/closure_sra.rs)
- [`crates/emela-lir/src/opt/dce.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/dce.rs)
- [`crates/emela-lir/src/opt/defer.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/defer.rs)
- [`crates/emela-lir/src/opt/devirt.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/devirt.rs)
- [`crates/emela-lir/src/opt/field_reads.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/field_reads.rs)
- [`crates/emela-lir/src/opt/mod.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/mod.rs)
- [`crates/emela-lir/src/opt/rc.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/rc.rs)
- [`crates/emela-lir/src/opt/reuse.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/reuse.rs)
- [`crates/emela-lir/src/opt/sra.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/sra.rs)
- [`crates/emela-lir/src/opt/switch.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/opt/switch.rs)
- [`crates/emela-resolve/src/source.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/source.rs)
- [`crates/emela-syntax/src/parser.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser.rs)
- [`crates/emela-syntax/src/parser/grammar/tests.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/tests.rs)
- [`crates/emela-types/src/body/args.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/args.rs)
- [`crates/emela-types/src/body/calls.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/calls.rs)
- [`crates/emela-types/src/body/capabilities.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/capabilities.rs)
- [`crates/emela-types/src/body/delegations.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/delegations.rs)
- [`crates/emela-types/src/body/lambdas.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/lambdas.rs)
- [`crates/emela-types/src/body/members.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/members.rs)
- [`crates/emela-types/src/body/methods.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/methods.rs)
- [`crates/emela-types/src/body/operators.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/operators.rs)
- [`crates/emela-types/src/body/patterns.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/patterns.rs)
- [`crates/emela-types/src/body/suspend.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/suspend.rs)
- [`crates/emela-types/src/sparse.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/sparse.rs)
- [`crates/emela-types/src/tests.rs`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/tests.rs)
