# 前回の検証からの変更

比較元は [`ea0a0a2f21`](https://github.com/Nyanziba/emela-ai/tree/ea0a0a2f2185e1310fbb8d6c5b114cbcf55cbcb8) です。

- [emela `8021dc2e73` → `4cbafa0e89`](https://github.com/emela-lang/emela/compare/8021dc2e73d1571a3f1e9e7fec500640ec75d68b...4cbafa0e896970a7aa1e94787584645f00a56a8e)
- [spec `b82d32ae9b` → `b82d32ae9b`](https://github.com/emela-lang/spec/compare/b82d32ae9b8b0d1da0820c9608b48553a1b50e10...b82d32ae9b8b0d1da0820c9608b48553a1b50e10)

仕様 0 節、実装・テスト・ビルド入力 15 ファイルに変更があり、前回の対応のうち 2 組に直接、3 組に定理の参照を通じて関わります。

同名は前回と今回の両方に登録された名前の数です。命題や証明の内容は変わり得ます。改名は削除と追加に数えます。1 節に対応があっても、節全体の検証を意味しません。

## 版ごとの照合

現在のライブラリと評価手順に対応する[検証記録](../history/)です。入力数は 1 環境あたりです。分割の候補は公開例だけで選び、一意に決まって残りの例も通った数を対象数で割っています。

| 記録 | 仕様 | ライブラリと利用例の入力 | コンパイラ側の定理 | 分割の選択 | 回答の採点 |
|---|---|---:|---:|---:|---|
| [main `4cbafa0e89`](../history/main-4cbafa0e89-26fa3d4b5b0f2712.json) | [`b82d32ae9b`](https://github.com/emela-lang/spec/tree/b82d32ae9b8b0d1da0820c9608b48553a1b50e10) | 68,950 | 586 | 4/5 | [typed](../bench/updates/installed-aa404b0-typed.json)（別の版から再採点）、[typed](../bench/updates/main-8021dc2e73d1-small.json)（別の版から再採点）、[typed](../bench/updates/main-8021dc2e73d1-typed.json)（別の版から再採点）、[vocabulary](../bench/updates/main-8021dc2e73d1.json)（別の版から再採点） |
| [v0.29.3 `6368ef0932`](../history/v0.29.3-6368ef0932-5dffe6d98118e269.json) | [`9411eb3d96`](https://github.com/emela-lang/spec/tree/9411eb3d968012375812430106fe83279205a3a9) | 68,950 | 対象外 | 4/5 | [typed](../bench/updates/installed-aa404b0-typed.json)（別の版から再採点）、[typed](../bench/updates/main-8021dc2e73d1-small.json)（別の版から再採点）、[typed](../bench/updates/main-8021dc2e73d1-typed.json)（別の版から再採点）、[vocabulary](../bench/updates/main-8021dc2e73d1.json)（別の版から再採点） |

## 同じ入力で確かめた版の違い

公開 API は Map と Set の `any` と `all` です。依存先の重複は拒否時の診断番号、[定数の束縛](../emela-lean/tests/bindings.emel)は定数の位置に出た E3108 の件数です。パターン全体に出る 1 件は除きます。

JS・ネイティブ・Wasm の欄は[値の自己比較](../emela-lean/tests/structural.emel)で Lean モデルと異なった組数です。最後の欄は、ライブラリの参照仕様と各版の同梱仕様で本文が異なる関連節です。[実例と解釈](UPSTREAM.md)も参照してください。

| コンパイラ | 公開 API | 依存先の重複 | 定数の束縛 | JS | ネイティブ | Wasm | 仕様の差 |
|---|---:|---|---:|---:|---:|---:|---|
| `emela 0.29.3+4cbafa0` | 4/4 | E2308 | 3 | 0/48 | 0/48 | 0/48 | なし |
| `emela 0.29.3+6368ef0` | 0/4 | 番号なし | 0 | 6/48 | 0/48 | 0/48 | なし |

## 実測したモデル呼び出しと成績

同一の回答は再採点しても 1 回だけ集計します。トークンは失敗を含む入力と出力の合計です。呼び出しは再試行を含む生成回数です。直接選択は最初にモデルを使わず式を返した問数です。example-plan は公開例を実行して候補を選び、残りは plan と同じ条件で解きます。[測定条件と限界](../bench/updates/README.md)も参照してください。

| 生成時の Emela | モデル | 制約 | 方式 | 初回成功 | 最終成功 | 入出力トークン | 成功あたり | 呼び出し | 直接選択 |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `emela 0.29.2+aa404b0` | `qwen2.5-coder:3b` | [typed](../bench/updates/installed-aa404b0-typed.json) | plan | 8/12 | 8/12 | 1,705 | 213.1 | 12 | 0 |
| `emela 0.29.2+aa404b0` | `qwen2.5-coder:3b` | [typed](../bench/updates/installed-aa404b0-typed.json) | example-plan | 10/12 | 10/12 | 1,164 | 116.4 | 8 | 4 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:0.5b` | [typed](../bench/updates/main-8021dc2e73d1-small.json) | plan | 5/12 | 5/12 | 1,791 | 358.2 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:0.5b` | [typed](../bench/updates/main-8021dc2e73d1-small.json) | example-plan | 8/12 | 8/12 | 1,204 | 150.5 | 8 | 4 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [typed](../bench/updates/main-8021dc2e73d1-typed.json) | brief | 9/12 | 9/12 | 5,410 | 601.1 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [typed](../bench/updates/main-8021dc2e73d1-typed.json) | plan | 8/12 | 8/12 | 1,705 | 213.1 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [typed](../bench/updates/main-8021dc2e73d1-typed.json) | example-plan | 10/12 | 10/12 | 1,164 | 116.4 | 8 | 4 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/main-8021dc2e73d1.json) | brief | 3/12 | 3/12 | 5,560 | 1853.3 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/main-8021dc2e73d1.json) | hint | 2/12 | 2/12 | 5,233 | 2616.5 | 12 | 0 |
| `emela 0.29.3+8021dc2` | `qwen2.5-coder:3b` | [vocabulary](../bench/updates/main-8021dc2e73d1.json) | usage | 1/12 | 1/12 | 11,624 | 11624.0 | 12 | 0 |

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
| [`eliminate`](../emela-lean/docs/PAIRS.md#eliminate) | `crates/emela-core/src/opt/mod.rs` |
| [`unwind`](../emela-lean/docs/PAIRS.md#unwind) | `crates/emela-lir/src/from_core/control.rs` |
| [`index-expression`](../emela-lean/docs/PAIRS.md#index-expression) | 定理を参照　[`eliminate`](../emela-lean/docs/PAIRS.md#eliminate) |
| [`iterations`](../emela-lean/docs/PAIRS.md#iterations) | 定理を参照　[`eliminate`](../emela-lean/docs/PAIRS.md#eliminate) |
| [`text-expression`](../emela-lean/docs/PAIRS.md#text-expression) | 定理を参照　[`eliminate`](../emela-lean/docs/PAIRS.md#eliminate) |

</details>

## 同名の定理で記述が変わった箇所

同名 710 件中、定理の宣言行と続く字下げ部分に差があるものは 0 件です。行の移動だけでは数えません。定義や仮定の変更で、同じ記述でも意味が変わることがあります。


## 対応と定理の増減

| 対象 | 前回 | 同名 | 追加 | 削除 | 今回 |
|---|---:|---:|---:|---:|---:|
| 照合対象のライブラリ関数 | 22 | 22 | 0 | 0 | 22 |
| 仕様と実装の対応 | 80 | 80 | 3 | 0 | 83 |
| 対応する仕様の節 | 86 | 86 | 2 | 0 | 88 |
| 対応する実装 | 88 | 88 | 6 | 0 | 94 |
| コンパイラ・標準ライブラリの定理 | 569 | 569 | 17 | 0 | 586 |
| DataProof の定理 | 89 | 89 | 0 | 0 | 89 |
| GridProof の定理 | 27 | 27 | 0 | 0 | 27 |
| ExampleProof の定理 | 25 | 25 | 0 | 0 | 25 |

### 仕様と実装の対応の追加

- [`pipeline-cache`](../emela-lean/docs/PAIRS.md#pipeline-cache)
- [`release-roots`](../emela-lean/docs/PAIRS.md#release-roots)
- [`release-suspension`](../emela-lean/docs/PAIRS.md#release-suspension)

### 対応する仕様の節の追加

- [`dyn.suspend`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/14-dynamics.md#L56)
- [`task.interrupt`](https://github.com/emela-lang/spec/blob/b82d32ae9b8b0d1da0820c9608b48553a1b50e10/spec/language/11-concurrency.md#L164)

### 対応する実装の追加

- [`crates/emela-codegen-js/src/emit/effects.rs`](https://github.com/emela-lang/emela/blob/4cbafa0e896970a7aa1e94787584645f00a56a8e/crates/emela-codegen-js/src/emit/effects.rs#L249)
- [`crates/emela-core/src/ir.rs`](https://github.com/emela-lang/emela/blob/4cbafa0e896970a7aa1e94787584645f00a56a8e/crates/emela-core/src/ir.rs#L1567)
- [`crates/emela-core/src/opt/fusion/law.rs`](https://github.com/emela-lang/emela/blob/4cbafa0e896970a7aa1e94787584645f00a56a8e/crates/emela-core/src/opt/fusion/law.rs#L48)
- [`crates/emela-core/src/opt/fusion/list.rs`](https://github.com/emela-lang/emela/blob/4cbafa0e896970a7aa1e94787584645f00a56a8e/crates/emela-core/src/opt/fusion/list.rs#L827)
- [`crates/emela-core/src/opt/fusion/mod.rs`](https://github.com/emela-lang/emela/blob/4cbafa0e896970a7aa1e94787584645f00a56a8e/crates/emela-core/src/opt/fusion/mod.rs#L290)
- [`crates/emela-core/src/opt/unmade.rs`](https://github.com/emela-lang/emela/blob/4cbafa0e896970a7aa1e94787584645f00a56a8e/crates/emela-core/src/opt/unmade.rs#L416)

### コンパイラ・標準ライブラリの定理の追加

- [`Emela.PipelineCache.hit`](../emela-lean/Emela/PipelineCache.lean#L41)
- [`Emela.PipelineCache.no_change`](../emela-lean/Emela/PipelineCache.lean#L23)
- [`Emela.PipelineCache.preserves`](../emela-lean/Emela/PipelineCache.lean#L50)
- [`Emela.PipelineCache.read_agrees`](../emela-lean/Emela/PipelineCache.lean#L45)
- [`Emela.PipelineCache.same_checks`](../emela-lean/Emela/PipelineCache.lean#L83)
- [`Emela.PipelineCache.same_trace`](../emela-lean/Emela/PipelineCache.lean#L74)
- [`Emela.ReleaseRoots.failure_iff`](../emela-lean/Emela/ReleaseRoots.lean#L39)
- [`Emela.ReleaseRoots.held_has_release`](../emela-lean/Emela/ReleaseRoots.lean#L58)
- [`Emela.ReleaseRoots.hold_iff`](../emela-lean/Emela/ReleaseRoots.lean#L44)
- [`Emela.ReleaseRoots.paired`](../emela-lean/Emela/ReleaseRoots.lean#L51)
- [`Emela.ReleaseRoots.prefix_only`](../emela-lean/Emela/ReleaseRoots.lean#L30)
- [`Emela.ReleaseRoots.stopped`](../emela-lean/Emela/ReleaseRoots.lean#L24)
- [`Emela.Suspension.changes_iff`](../emela-lean/Emela/Suspension.lean#L68)
- [`Emela.Suspension.context_iff`](../emela-lean/Emela/Suspension.lean#L57)
- [`Emela.Suspension.lambda_opaque`](../emela-lean/Emela/Suspension.lean#L75)
- [`Emela.Suspension.scan_iff`](../emela-lean/Emela/Suspension.lean#L34)
- [`Emela.Suspension.step_iff`](../emela-lean/Emela/Suspension.lean#L28)

## 変更された箇所で、今回も直接の対応がないもの

### 節（0）


### 実装（5）

- [`crates/emela-core/src/opt/fusion/array.rs`](https://github.com/emela-lang/emela/blob/4cbafa0e896970a7aa1e94787584645f00a56a8e/crates/emela-core/src/opt/fusion/array.rs)
- [`crates/emela-core/src/opt/fusion/string.rs`](https://github.com/emela-lang/emela/blob/4cbafa0e896970a7aa1e94787584645f00a56a8e/crates/emela-core/src/opt/fusion/string.rs)
- [`crates/emela-core/src/opt/reduce/beta.rs`](https://github.com/emela-lang/emela/blob/4cbafa0e896970a7aa1e94787584645f00a56a8e/crates/emela-core/src/opt/reduce/beta.rs)
- [`crates/emela-core/src/opt/reduce/subst.rs`](https://github.com/emela-lang/emela/blob/4cbafa0e896970a7aa1e94787584645f00a56a8e/crates/emela-core/src/opt/reduce/subst.rs)
- [`crates/emela-core/src/opt/reduce/zeta.rs`](https://github.com/emela-lang/emela/blob/4cbafa0e896970a7aa1e94787584645f00a56a8e/crates/emela-core/src/opt/reduce/zeta.rs)
