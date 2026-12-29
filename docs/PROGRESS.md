# 前回の検証からの変更

比較元は [`c8ca1959e1`](https://github.com/Nyanziba/emela-ai/tree/c8ca1959e1b7d5f0a92d26ffd847f58c3196bbaf) です。

- [emela `02b675477c` → `8021dc2e73`](https://github.com/emela-lang/emela/compare/02b675477c377b3e4341504c0b85946aec2e3016...8021dc2e73d1571a3f1e9e7fec500640ec75d68b)
- [spec `29cb3b07a9` → `b82d32ae9b`](https://github.com/emela-lang/spec/compare/29cb3b07a92c54a857a5b5591c907092fae75cb2...b82d32ae9b8b0d1da0820c9608b48553a1b50e10)

仕様 34 節、実装・テスト・ビルド入力 191 ファイルに変更があり、前回の対応のうち 42 組に直接、8 組に定理の参照を通じて関わります。

同名は前回と今回の両方に登録された名前の数です。命題や証明の内容は変わり得ます。改名は削除と追加に数えます。1 節に対応があっても、節全体の検証を意味しません。

## 版ごとの照合

現在のライブラリと評価手順に対応する[検証記録](../history/)です。入力数は 1 環境あたりです。分割の候補は公開例だけで選び、一意に決まって残りの例も通った数を対象数で割っています。

| 記録 | 仕様 | ライブラリと利用例の入力 | コンパイラ側の定理 | 分割の選択 | 回答の採点 |
|---|---|---:|---:|---:|---|
| [main `8021dc2e73`](../history/main-8021dc2e73-ef110548b8ba8497.json) | [`b82d32ae9b`](https://github.com/emela-lang/spec/tree/b82d32ae9b8b0d1da0820c9608b48553a1b50e10) | 68,950 | 569 | 4/5 | [typed](../bench/updates/main-8021dc2e73d1-typed.json)（同じ版）、[vocabulary](../bench/updates/main-8021dc2e73d1.json)（同じ版） |
| [v0.29.3 `6368ef0932`](../history/v0.29.3-6368ef0932-5dffe6d98118e269.json) | [`9411eb3d96`](https://github.com/emela-lang/spec/tree/9411eb3d968012375812430106fe83279205a3a9) | 68,950 | 対象外 | 4/5 | [typed](../bench/updates/installed-aa404b0-typed.json)（別の版から再採点）、[typed](../bench/updates/main-8021dc2e73d1-small.json)（別の版から再採点）、[typed](../bench/updates/main-8021dc2e73d1-typed.json)（別の版から再採点）、[vocabulary](../bench/updates/main-8021dc2e73d1.json)（別の版から再採点） |

## 同じ入力で確かめた版の違い

公開 API は Map と Set の `any` と `all` です。依存先の重複は拒否時の診断番号、[定数の束縛](../emela-lean/tests/bindings.emel)は定数の位置に出た E3108 の件数です。パターン全体に出る 1 件は除きます。

JS・ネイティブ・Wasm の欄は[値の自己比較](../emela-lean/tests/structural.emel)で Lean モデルと異なった組数です。最後の欄は、ライブラリの参照仕様と各版の同梱仕様で本文が異なる関連節です。[実例と解釈](UPSTREAM.md)も参照してください。

| コンパイラ | 公開 API | 依存先の重複 | 定数の束縛 | JS | ネイティブ | Wasm | 仕様の差 |
|---|---:|---|---:|---:|---:|---:|---|
| `emela 0.29.3+8021dc2` | 4/4 | E2308 | 3 | 0/48 | 0/48 | 0/48 | なし |
| `emela 0.29.3+6368ef0` | 0/4 | 番号なし | 0 | 6/48 | 0/48 | 0/48 | なし |

## 実測したモデル呼び出しと成績

同一の回答は再採点しても 1 回だけ集計します。トークンは失敗を含む入力と出力の合計です。呼び出しは再試行を含む生成回数です。直接選択は最初にモデルを使わず式を返した問数です。example-plan は公開例を実行して候補を選び、残りは plan と同じ条件で解きます。[測定条件と限界](../bench/updates/README.md)も参照してください。

| 生成時の Emela | モデル | 制約 | 方式 | 初回成功 | 最終成功 | 入出力トークン | 成功あたり | 呼び出し | 直接選択 |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [typed](../bench/updates/main-8021dc2e73d1-typed.json) | brief | 9/12 | 9/12 | 5,410 | 601.1 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [typed](../bench/updates/main-8021dc2e73d1-typed.json) | plan | 8/12 | 8/12 | 1,705 | 213.1 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [typed](../bench/updates/main-8021dc2e73d1-typed.json) | example-plan | 10/12 | 10/12 | 1,164 | 116.4 | 8 | 4 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/main-8021dc2e73d1.json) | brief | 3/12 | 3/12 | 5,560 | 1853.3 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/main-8021dc2e73d1.json) | hint | 2/12 | 2/12 | 5,233 | 2616.5 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/main-8021dc2e73d1.json) | usage | 1/12 | 1/12 | 11,624 | 11624.0 | 12 | 0 |
| `emela 0.29.2+aa404b0` | `qwen2.5-coder:3b` | [typed](../bench/updates/installed-aa404b0-typed.json) | plan | 8/12 | 8/12 | 1,705 | 213.1 | 12 | 0 |
| `emela 0.29.2+aa404b0` | `qwen2.5-coder:3b` | [typed](../bench/updates/installed-aa404b0-typed.json) | example-plan | 10/12 | 10/12 | 1,164 | 116.4 | 8 | 4 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:0.5b` | [typed](../bench/updates/main-8021dc2e73d1-small.json) | plan | 5/12 | 5/12 | 1,791 | 358.2 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:0.5b` | [typed](../bench/updates/main-8021dc2e73d1-small.json) | example-plan | 8/12 | 8/12 | 1,204 | 150.5 | 8 | 4 |

### [`qwen2.5-coder:3b` と `emela 0.29.3+8021dc2` の公開例による選択](../bench/updates/main-8021dc2e73d1-typed.json)

分割の対象だけを示します。残った式が 1 個なら直接採用し、それ以外は通常の候補で生成します。各欄の矢印は同じ課題の plan → example-plan です。成否には先頭の例以外の採点も含みます。

| 課題 | 残った数 / 試した数 | 公開例で選んだ式 | 成否 | 呼び出し | 入出力トークン |
|---|---:|---|---|---:|---:|
| `cut_points` | 2/3 | 保留 | 不合格 → 不合格 | 1 → 1 | 156 → 156 |
| `cut_reverse_args` | 1/3 | `Data.split_at_cuts(size, marks)` | 不合格 → 合格 | 1 → 0 | 134 → 0 |
| `cut_count` | 1/3 | `List.length(Data.split_at_cuts(limit, points))` | 不合格 → 合格 | 1 → 0 | 127 → 0 |
| `frames_count` | 1/3 | `List.length(Data.windows(data, n))` | 合格 → 合格 | 1 → 0 | 141 → 0 |
| `ranges_for_list` | 1/3 | `Data.chunk_ranges(List.length(tokens), stride)` | 合格 → 合格 | 1 → 0 | 139 → 0 |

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

## 分割の候補を先に実行した場合の試算

生成時と同じ版で最初の公開例から 1 式に決まった問は、誤答でもそのまま採用します。残りは保存した回答を使い、再試行や失敗を含むモデルの呼び出しだけを集計しました。新たにモデルを呼ぶ実験や、候補の実行時間を含む比較ではありません。

| 生成時の Emela | モデル | 制約 | 渡した情報 | 成功 | モデル呼び出し | 入出力トークン | 成功あたり |
|---|---|---|---|---:|---:|---:|---:|
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [typed](../bench/updates/main-8021dc2e73d1-typed.json) | brief | 10/12 | 8 | 3,790 | 379.0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [typed](../bench/updates/main-8021dc2e73d1-typed.json) | plan | 10/12 | 8 | 1,164 | 116.4 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/main-8021dc2e73d1.json) | brief | 6/12 | 8 | 3,935 | 655.8 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/main-8021dc2e73d1.json) | hint | 6/12 | 8 | 3,693 | 615.5 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/main-8021dc2e73d1.json) | usage | 5/12 | 8 | 8,225 | 1645.0 |

<details>
<summary>前回のどの証明に変更が関わったか</summary>

| 組 | 変わった節・ファイル、または参照先 |
|---|---|
| [`array-bounds`](../emela-lean/docs/PAIRS.md#array-bounds) | `crates/emela-codegen-c/src/emela_runtime.c`、`crates/emela-codegen-js/src/runtime.mjs` |
| [`array-update`](../emela-lean/docs/PAIRS.md#array-update) | `crates/emela-codegen-c/src/emela_runtime.c`、`crates/emela-codegen-js/src/runtime.mjs` |
| [`backend-words`](../emela-lean/docs/PAIRS.md#backend-words) | `crates/emela-codegen-js/src/emit.rs`、`crates/emela-codegen-js/src/runtime.mjs` |
| [`binding-const`](../emela-lean/docs/PAIRS.md#binding-const) | `diag.list`、`crates/emela-driver/src/diagnostic/code.rs`、`crates/emela-driver/src/diagnostic/types.rs`、`crates/emela-types/src/body.rs`、`crates/emela-types/src/check.rs`、`crates/emela-types/src/diagnostic.rs` |
| [`byte-match`](../emela-lean/docs/PAIRS.md#byte-match) | `diag.list` |
| [`checked-arithmetic`](../emela-lean/docs/PAIRS.md#checked-arithmetic) | `crates/emela-codegen-c/src/emela_runtime.c`、`crates/emela-codegen-js/src/runtime.mjs` |
| [`continuation`](../emela-lean/docs/PAIRS.md#continuation) | `crates/emela-syntax/src/syntax_kind.rs` |
| [`diagnostic-codes`](../emela-lean/docs/PAIRS.md#diagnostic-codes) | `diag`、`diag.list`、`crates/emela-driver/src/diagnostic/code.rs` |
| [`diagnostic-location`](../emela-lean/docs/PAIRS.md#diagnostic-location) | `diag`、`lsp`、`crates/emela-driver/src/command/compiler.rs`、`crates/emela-lsp/src/convert.rs` |
| [`diagnostic-transition`](../emela-lean/docs/PAIRS.md#diagnostic-transition) | `diag.list`、`effect.with`、`crates/emela-driver/src/diagnostic/code.rs`、`crates/emela-driver/src/diagnostic/types.rs`、`crates/emela-syntax/src/validation.rs` |
| [`editor-position`](../emela-lean/docs/PAIRS.md#editor-position) | `lsp`、`crates/emela-lsp/src/convert.rs`、`crates/emela-lsp/src/server.rs` |
| [`eliminate`](../emela-lean/docs/PAIRS.md#eliminate) | `crates/emela-core/src/opt/mod.rs` |
| [`exit`](../emela-lean/docs/PAIRS.md#exit) | `api.std.process` |
| [`feature-flags`](../emela-lean/docs/PAIRS.md#feature-flags) | `diag.list` |
| [`finite-match`](../emela-lean/docs/PAIRS.md#finite-match) | `diag.list` |
| [`format`](../emela-lean/docs/PAIRS.md#format) | `crates/emela-cli/src/main.rs`、`crates/emela-lsp/src/server.rs` |
| [`hidden-examples`](../emela-lean/docs/PAIRS.md#hidden-examples) | `diag.list` |
| [`index-expression`](../emela-lean/docs/PAIRS.md#index-expression) | `crates/emela-codegen-js/src/emit.rs`、`crates/emela-codegen-js/src/runtime.mjs`、`crates/emela-resolve/src/hir.rs`、`crates/emela-types/src/body.rs` |
| [`int-spelling`](../emela-lean/docs/PAIRS.md#int-spelling) | `diag.list`、`crates/emela-types/src/body.rs` |
| [`integer-alternative`](../emela-lean/docs/PAIRS.md#integer-alternative) | `type.rules` |
| [`integer-constraints`](../emela-lean/docs/PAIRS.md#integer-constraints) | `type.rules` |
| [`integer-rollback`](../emela-lean/docs/PAIRS.md#integer-rollback) | `diag.list`、`type.rules`、`crates/emela-types/src/body.rs` |
| [`keywords`](../emela-lean/docs/PAIRS.md#keywords) | `crates/emela-syntax/src/validation.rs` |
| [`literals`](../emela-lean/docs/PAIRS.md#literals) | `crates/emela-types/src/body.rs` |
| [`main`](../emela-lean/docs/PAIRS.md#main) | `crates/emela-codegen-c/src/emela_runtime.c`、`crates/emela-codegen-js/src/runtime.mjs`、`crates/emela-core/src/lower/host.rs` |
| [`manifest-code`](../emela-lean/docs/PAIRS.md#manifest-code) | `diag.list`、`crates/emela-cli/src/main.rs`、`crates/emela-driver/src/command/compiler.rs`、`crates/emela-driver/src/diagnostic/code.rs` |
| [`manifest-overlap`](../emela-lean/docs/PAIRS.md#manifest-overlap) | `diag.list` |
| [`match-guards`](../emela-lean/docs/PAIRS.md#match-guards) | `diag.list` |
| [`numerals`](../emela-lean/docs/PAIRS.md#numerals) | `crates/emela-resolve/src/hir.rs`、`crates/emela-resolve/src/resolve/lower/exprs.rs`、`crates/emela-types/src/body.rs` |
| [`pipeline`](../emela-lean/docs/PAIRS.md#pipeline) | `crates/emela-codegen-js/src/emit.rs`、`crates/emela-codegen-js/src/runtime.mjs` |
| [`process-parens`](../emela-lean/docs/PAIRS.md#process-parens) | `diag.list`、`effect.with`、`crates/emela-driver/src/diagnostic/code.rs`、`crates/emela-driver/src/diagnostic/types.rs`、`crates/emela-types/src/body/with.rs` |
| [`rounding`](../emela-lean/docs/PAIRS.md#rounding) | `crates/emela-codegen-js/src/runtime.mjs` |
| [`rows`](../emela-lean/docs/PAIRS.md#rows) | `effect.with`、`type.rules`、`crates/emela-types/src/body/effects.rs`、`crates/emela-types/src/body/errors.rs` |
| [`search-targets`](../emela-lean/docs/PAIRS.md#search-targets) | `crates/emela-codegen-c/src/emela_runtime.c`、`crates/emela-codegen-js/src/emit.rs`、`crates/emela-codegen-js/src/runtime.mjs` |
| [`structural-self`](../emela-lean/docs/PAIRS.md#structural-self) | `crates/emela-codegen-js/src/emit.rs`、`crates/emela-codegen-js/src/emit/equality.rs`、`crates/emela-codegen-js/src/runtime.mjs` |
| [`supply-form`](../emela-lean/docs/PAIRS.md#supply-form) | `effect.handler`、`effect.with`、`crates/emela-types/src/body/with.rs`、`crates/emela-types/src/decl/layer.rs` |
| [`tail`](../emela-lean/docs/PAIRS.md#tail) | `crates/emela-core/src/tail.rs` |
| [`targets`](../emela-lean/docs/PAIRS.md#targets) | `crates/emela-cli/src/main.rs` |
| [`text-expression`](../emela-lean/docs/PAIRS.md#text-expression) | `crates/emela-codegen-js/src/emit.rs`、`crates/emela-codegen-js/src/runtime.mjs`、`crates/emela-resolve/src/hir.rs`、`crates/emela-types/src/body.rs` |
| [`union-trace`](../emela-lean/docs/PAIRS.md#union-trace) | `type.rules` |
| [`unsigned-stage`](../emela-lean/docs/PAIRS.md#unsigned-stage) | `diag.list`、`crates/emela-resolve/src/lib.rs` |
| [`unwind`](../emela-lean/docs/PAIRS.md#unwind) | `dyn.with`、`effect.handler`、`effect.with`、`crates/emela-core/src/lower/with.rs` |
| [`array-fusion`](../emela-lean/docs/PAIRS.md#array-fusion) | 定理を参照　[`array-update`](../emela-lean/docs/PAIRS.md#array-update) |
| [`checked-index`](../emela-lean/docs/PAIRS.md#checked-index) | 定理を参照　[`checked-arithmetic`](../emela-lean/docs/PAIRS.md#checked-arithmetic)、[`literals`](../emela-lean/docs/PAIRS.md#literals) |
| [`intervals`](../emela-lean/docs/PAIRS.md#intervals) | 定理を参照　[`backend-words`](../emela-lean/docs/PAIRS.md#backend-words)、[`pipeline`](../emela-lean/docs/PAIRS.md#pipeline) |
| [`iterations`](../emela-lean/docs/PAIRS.md#iterations) | 定理を参照　[`eliminate`](../emela-lean/docs/PAIRS.md#eliminate) |
| [`match-lists`](../emela-lean/docs/PAIRS.md#match-lists) | 定理を参照　[`match-guards`](../emela-lean/docs/PAIRS.md#match-guards) |
| [`match-literals`](../emela-lean/docs/PAIRS.md#match-literals) | 定理を参照　[`match-guards`](../emela-lean/docs/PAIRS.md#match-guards) |
| [`match-matrix`](../emela-lean/docs/PAIRS.md#match-matrix) | 定理を参照　[`match-guards`](../emela-lean/docs/PAIRS.md#match-guards) |
| [`source`](../emela-lean/docs/PAIRS.md#source) | 定理を参照　[`continuation`](../emela-lean/docs/PAIRS.md#continuation) |

</details>

## 同名の定理で記述が変わった箇所

同名 684 件中、定理の宣言行と続く字下げ部分に差があるものは 3 件です。行の移動だけでは数えません。定義や仮定の変更で、同じ記述でも意味が変わることがあります。

- `Emela.DiagnosticCodes.cardinalities`　[前回](https://github.com/Nyanziba/emela-ai/blob/c8ca1959e1b7d5f0a92d26ffd847f58c3196bbaf/emela-lean/Emela/DiagnosticCodes.lean#L51) → [今回](../emela-lean/Emela/DiagnosticCodes.lean#L51)
- `Emela.Structural.inspect_all`　[前回](https://github.com/Nyanziba/emela-ai/blob/c8ca1959e1b7d5f0a92d26ffd847f58c3196bbaf/emela-lean/Emela/Structural.lean#L41) → [今回](../emela-lean/Emela/Structural.lean#L41)
- `Emela.Structural.shortcut_object`　[前回](https://github.com/Nyanziba/emela-ai/blob/c8ca1959e1b7d5f0a92d26ffd847f58c3196bbaf/emela-lean/Emela/Structural.lean#L33) → [今回](../emela-lean/Emela/Structural.lean#L33)

## 対応と定理の増減

| 対象 | 前回 | 同名 | 追加 | 削除 | 今回 |
|---|---:|---:|---:|---:|---:|
| 照合対象のライブラリ関数 | 22 | 22 | 0 | 0 | 22 |
| 仕様と実装の対応 | 76 | 76 | 4 | 0 | 80 |
| 対応する仕様の節 | 83 | 83 | 3 | 0 | 86 |
| 対応する実装 | 83 | 83 | 5 | 0 | 88 |
| コンパイラ・標準ライブラリの定理 | 548 | 547 | 22 | 1 | 569 |
| DataProof の定理 | 89 | 89 | 0 | 0 | 89 |
| GridProof の定理 | 27 | 27 | 0 | 0 | 27 |
| ExampleProof の定理 | 21 | 21 | 4 | 0 | 25 |

### 仕様と実装の対応の追加

- [`escape-tail`](../emela-lean/docs/PAIRS.md#escape-tail)
- [`named-supply`](../emela-lean/docs/PAIRS.md#named-supply)
- [`public-signature`](../emela-lean/docs/PAIRS.md#public-signature)
- [`shared-self`](../emela-lean/docs/PAIRS.md#shared-self)

### 対応する仕様の節の追加

- [`cmd.lint`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/tooling/commands.md#L259)
- [`module.pub-signature`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/04-modules.md#L89)
- [`module.resolution`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/04-modules.md#L100)

### 対応する実装の追加

- [`crates/emela-core/src/tests.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-core/src/tests.rs#L170)
- [`crates/emela-driver/src/check/lints.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/check/lints.rs#L32)
- [`crates/emela-driver/src/ide/actions.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/ide/actions.rs#L175)
- [`crates/emela-resolve/src/resolve/lower/loops.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-resolve/src/resolve/lower/loops.rs#L264)
- [`crates/emela-resolve/src/resolve/lower/types.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-resolve/src/resolve/lower/types.rs#L287)

### コンパイラ・標準ライブラリの定理の追加

- [`Emela.DiagnosticCodes.lint_registered`](../emela-lean/Emela/DiagnosticCodes.lean#L125)
- [`Emela.EscapeTail.detection`](../emela-lean/Emela/EscapeTail.lean#L20)
- [`Emela.EscapeTail.dispatch_correct`](../emela-lean/Emela/EscapeTail.lean#L28)
- [`Emela.EscapeTail.no_call_left`](../emela-lean/Emela/EscapeTail.lean#L24)
- [`Emela.EscapeTail.selected_jump`](../emela-lean/Emela/EscapeTail.lean#L36)
- [`Emela.EscapeTail.target_preserved`](../emela-lean/Emela/EscapeTail.lean#L42)
- [`Emela.NamedSupply.binds_iff`](../emela-lean/Emela/NamedSupply.lean#L15)
- [`Emela.NamedSupply.empty_opens`](../emela-lean/Emela/NamedSupply.lean#L32)
- [`Emela.NamedSupply.missing_iff`](../emela-lean/Emela/NamedSupply.lean#L27)
- [`Emela.NamedSupply.named_is_not_an_implicit_open`](../emela-lean/Emela/NamedSupply.lean#L36)
- [`Emela.NamedSupply.switches_iff`](../emela-lean/Emela/NamedSupply.lean#L10)
- [`Emela.PublicSignature.fails_iff`](../emela-lean/Emela/PublicSignature.lean#L31)
- [`Emela.PublicSignature.fixed`](../emela-lean/Emela/PublicSignature.lean#L45)
- [`Emela.PublicSignature.idempotent`](../emela-lean/Emela/PublicSignature.lean#L49)
- [`Emela.PublicSignature.registered`](../emela-lean/Emela/PublicSignature.lean#L23)
- [`Emela.PublicSignature.trigger`](../emela-lean/Emela/PublicSignature.lean#L25)
- [`Emela.PublicSignature.uses_iff`](../emela-lean/Emela/PublicSignature.lean#L36)
- [`Emela.Shared.bounded`](../emela-lean/Emela/Shared.lean#L156)
- [`Emela.Shared.hit`](../emela-lean/Emela/Shared.lean#L42)
- [`Emela.Shared.period`](../emela-lean/Emela/Shared.lean#L37)
- [`Emela.Shared.self_comparison`](../emela-lean/Emela/Shared.lean#L200)
- [`Emela.Shared.type_limit`](../emela-lean/Emela/Shared.lean#L39)

### コンパイラ・標準ライブラリの定理の削除

- `Emela.DiagnosticCodes.lint_not_listed`

### ExampleProof の定理の追加

- [`ExampleProof.calls_saved`](../examples/verification/ExampleProof.lean#L283)
- [`ExampleProof.choose_abstains`](../examples/verification/ExampleProof.lean#L274)
- [`ExampleProof.choose_iff`](../examples/verification/ExampleProof.lean#L259)
- [`ExampleProof.choose_intended`](../examples/verification/ExampleProof.lean#L267)

## 変更された箇所で、今回も直接の対応がないもの

### 節（24）

- [`api`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/library/api.md#L1)
- [`api.std`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/library/api.md#L262)
- [`api.std.command`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/library/api.md#L1016)
- [`dyn`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/14-dynamics.md#L1)
- [`effect`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/08-effects.md#L1)
- [`effect.escape`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/08-effects.md#L313)
- [`effect.external`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/08-effects.md#L502)
- [`effect.host`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/08-effects.md#L454)
- [`effect.label`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/08-effects.md#L408)
- [`effect.use`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/08-effects.md#L46)
- [`glossary`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/glossary.md#L1)
- [`glossary.terms`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/glossary.md#L51)
- [`grammar`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/grammar.md#L1)
- [`grammar.decl`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/grammar.md#L38)
- [`lib`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/library/15-stdlib.md#L1)
- [`lib.layers`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/library/15-stdlib.md#L24)
- [`lsp.code-action`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/tooling/lsp.md#L215)
- [`module`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/04-modules.md#L1)
- [`target.wasm`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/targets/wasm.md#L1)
- [`target.wasm.external`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/targets/wasm.md#L28)
- [`task`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/11-concurrency.md#L1)
- [`task.background`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/11-concurrency.md#L91)
- [`task.group`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/11-concurrency.md#L20)
- [`type`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/09-types.md#L1)

### 実装（62）

- [`crates/emela-codegen-js/src/emit/assert.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-codegen-js/src/emit/assert.rs)
- [`crates/emela-codegen-js/src/emit/effects.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-codegen-js/src/emit/effects.rs)
- [`crates/emela-core/lib/README.md`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-core/lib/README.md)
- [`crates/emela-core/src/ir.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-core/src/ir.rs)
- [`crates/emela-core/src/lib.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-core/src/lib.rs)
- [`crates/emela-core/src/lower.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-core/src/lower.rs)
- [`crates/emela-core/src/lower/expr.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-core/src/lower/expr.rs)
- [`crates/emela-core/src/opt/loop/split.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-core/src/opt/loop/split.rs)
- [`crates/emela-core/src/opt/reduce/mod.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-core/src/opt/reduce/mod.rs)
- [`crates/emela-core/src/opt/reduce/zeta.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-core/src/opt/reduce/zeta.rs)
- [`crates/emela-core/src/opt/suspension.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-core/src/opt/suspension.rs)
- [`crates/emela-core/src/opt/unmade.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-core/src/opt/unmade.rs)
- [`crates/emela-driver/src/backend/c.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/backend/c.rs)
- [`crates/emela-driver/src/backend/testing.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/backend/testing.rs)
- [`crates/emela-driver/src/backend/wasm.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/backend/wasm.rs)
- [`crates/emela-driver/src/check/analysis.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/check/analysis.rs)
- [`crates/emela-driver/src/check/mod.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/check/mod.rs)
- [`crates/emela-driver/src/command/doctor.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/command/doctor.rs)
- [`crates/emela-driver/src/command/lint.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/command/lint.rs)
- [`crates/emela-driver/src/command/mod.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/command/mod.rs)
- [`crates/emela-driver/src/diagnostic/mod.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/diagnostic/mod.rs)
- [`crates/emela-driver/src/diagnostic/render.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/diagnostic/render.rs)
- [`crates/emela-driver/src/diagnostic/resolve.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/diagnostic/resolve.rs)
- [`crates/emela-driver/src/frontend.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/frontend.rs)
- [`crates/emela-driver/src/ide/actions/quickfix.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/ide/actions/quickfix.rs)
- [`crates/emela-driver/src/ide/documentation.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/ide/documentation.rs)
- [`crates/emela-driver/src/ide/hints.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/ide/hints.rs)
- [`crates/emela-driver/src/ide/hover.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/ide/hover.rs)
- [`crates/emela-driver/src/ide/links.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/ide/links.rs)
- [`crates/emela-driver/src/ide/nav.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/ide/nav.rs)
- [`crates/emela-driver/src/lib.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/lib.rs)
- [`crates/emela-driver/src/library.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/library.rs)
- [`crates/emela-driver/src/pipeline.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-driver/src/pipeline.rs)
- [`crates/emela-fmt/src/printer.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-fmt/src/printer.rs)
- [`crates/emela-lir/src/opt/borrow_signature.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-lir/src/opt/borrow_signature.rs)
- [`crates/emela-lir/src/opt/field_reads.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-lir/src/opt/field_reads.rs)
- [`crates/emela-lir/src/opt/mod.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-lir/src/opt/mod.rs)
- [`crates/emela-lir/src/opt/reuse.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-lir/src/opt/reuse.rs)
- [`crates/emela-lir/src/opt/sra.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-lir/src/opt/sra.rs)
- [`crates/emela-lir/src/pipeline.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-lir/src/pipeline.rs)
- [`crates/emela-lsp/src/bundled.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-lsp/src/bundled.rs)
- [`crates/emela-lsp/src/cache.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-lsp/src/cache.rs)
- [`crates/emela-lsp/src/lib.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-lsp/src/lib.rs)
- [`crates/emela-resolve/src/builtins.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-resolve/src/builtins.rs)
- [`crates/emela-resolve/src/diagnostic.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-resolve/src/diagnostic.rs)
- [`crates/emela-resolve/src/dump.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-resolve/src/dump.rs)
- [`crates/emela-resolve/src/resolve.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-resolve/src/resolve.rs)
- [`crates/emela-resolve/src/resolve/delegations.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-resolve/src/resolve/delegations.rs)
- [`crates/emela-resolve/src/resolve/lower.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-resolve/src/resolve/lower.rs)
- [`crates/emela-syntax/src/ast.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-syntax/src/ast.rs)
- [`crates/emela-syntax/src/parser/grammar/items.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-syntax/src/parser/grammar/items.rs)
- [`crates/emela-types/src/body/calls.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-types/src/body/calls.rs)
- [`crates/emela-types/src/body/capabilities.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-types/src/body/capabilities.rs)
- [`crates/emela-types/src/body/delegations.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-types/src/body/delegations.rs)
- [`crates/emela-types/src/body/handlers.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-types/src/body/handlers.rs)
- [`crates/emela-types/src/body/items.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-types/src/body/items.rs)
- [`crates/emela-types/src/body/suspend.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-types/src/body/suspend.rs)
- [`crates/emela-types/src/check/host_use.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-types/src/check/host_use.rs)
- [`crates/emela-types/src/check/program_types.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-types/src/check/program_types.rs)
- [`crates/emela-types/src/decl/lower.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-types/src/decl/lower.rs)
- [`crates/emela-types/src/decl/signature.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-types/src/decl/signature.rs)
- [`crates/emela-types/src/decl/traits.rs`](https://github.com/emela-lang/emela/blob/8021dc2e73d1571a3f1e9e7fec500640ec75d68b/crates/emela-types/src/decl/traits.rs)
