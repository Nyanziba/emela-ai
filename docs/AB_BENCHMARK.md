# 複数モデル 10 課題 A/B ベンチマークとジェネリック呼び出し例の改善

[v0.1.0 の式補完 30 問実験](RESULTS.md)（`qwen2.5-coder:3b`・1 式の JSON 補完・118 定理時点）と [問題別ビュー](index.html) は当時の記録として変更せず保存しています。本資料は、`Data.check_ranges`・`Data.Contract`・ジェネリック呼び出し例 (`--brief` の `call:`)・構造化診断 (`./api check - --json`) を統合した後の、`src/lib.emel` モジュール全体を対象とする **10 課題 × 2 条件 × 3 モデル（計 60 ペア実行）** の実測記録です。

再現用の課題定義は [bench/ab_tasks.json](../bench/ab_tasks.json)、採点・集計器は [tools/eval_ab.py](../tools/eval_ab.py)、単体テストは [tests/test_eval_ab.py](../tests/test_eval_ab.py)、生ログは [bench/ab_results/](../bench/ab_results/) にあります。

## 実験設計と公平性

- **課題**: `Data`、`Data.JsonLines`、`Data.check_ranges`、`Grid` を組み合わせる 10 関数（`split_at_cuts`、`split_by_weight`、`equal_splits`、`run_ranges`、`partition_sums`、`jsonl_chunk_totals`、`grid_row_sums`、`grid_transpose_flat`、`jsonl_unique_counts`、`partition_by_breaks`）。
- **モデル**: すべてツール呼び出しなし（コードブロック 1 個のみ返答）で実行。
  - `opencode-go/glm-5.3`（[glm-5.3.json](../bench/ab_results/glm-5.3.json)）
  - `opencode-go/deepseek-v4.1-flash`（[deepseek-v4.1-flash.json](../bench/ab_results/deepseek-v4.1-flash.json)）
  - `antigravity/gemini-4-carbon (low)`（[gemini-4-carbon.json](../bench/ab_results/gemini-4-carbon.json)）
- **コンパイラ**: `emela 0.29.2+aa404b0`（JS ターゲットで採点）。
- **共通条件**: 両群（`baseline` / `enhanced`）に同じ 9 行の Emela 0.29.2 構文メモと課題仕様を渡します。最大 3 回試行し、コンパイル失敗または公開テスト失敗（`stage in ("compile", "public")`）のみ再試行します。非公開テストで失敗した場合（`stage == "hidden"`）や合格後は再試行せず、非公開テストの内容・診断・期待値は一切渡しません。
- **`fails` 署名の対等性**: 公開テスト（両群）と非公開テストのすべてで型付き `subject` ラッパーにより公開関数の `fails` 集合を厳密に検査し、余分なエラー宣言による片群だけのすり抜けを防ぎます。
- **静的ポリシー検査**: `Std.FileSystem` / `Std.Http` / `Std.Process` / `Std.Env` および `@external` / `@intrinsic` の使用をコメント・空白正規化の上で拒否します。
- **群の差（バンドル処置）**:
  - `baseline`: 構文メモと課題仕様のみ。失敗時は生の `emela` 診断を返却。
  - `enhanced`: 上記に加えて関連 API の `./api <name> --brief`（ジェネリック関数の `call:` 行を含む）を添付。失敗時は `./api check - --json` 系の要約診断と構造化修復ヒント（上限 3 件）を返却。

## ジェネリック呼び出し例の改善（予防＋検出）

Emela 0.29.2 では関数呼び出しの `[Type]` 明示が構文エラー `E1109` になります。従来の `--brief` は `fn decode[A: Decode](text: String) -> List[A] ...` のような宣言だけを返していたため、事前検証（`emela-data` 側の初期 GLM-5.3 試行）では `jsonl_chunk_totals [enhanced]` R1 で `JsonLines.decode[Int](text)` が生成され、`E1109` で失敗していました。

これに対して 2 層の対策を実装しています。

### 1. 予防: `./api <name> --brief` の `call:` 行

`tools/search.py` の `generic_call_hint` とカード側の `"call"` フィールドで、ジェネリック関数について `[Type]` を省略した呼び出し形（戻り値型だけで決まる関数では型注釈付き代入形）を表示します。非ジェネリック関数の出力は変わりません。

| API | 改善前（宣言のみ） | 改善後（`./api ... --brief` の追加行） |
|---|---|---|
| `Data.JsonLines.decode` | `fn decode[A: Decode](text: String) -> List[A] fails LineSyntax \| LineDecode` | `call: xs: List[Int] = JsonLines.decode(text)  # omit [A]; infer type from binding or return type` |
| `Std.Json.decode` | `fn decode[A: Decode](text: String) -> A fails DecodeError \| SyntaxError` | `call: x: Int = Json.decode(text)  # omit [A]; infer type from binding or return type` |
| `Std.Map.empty` | `fn empty[K, V]() -> Map[K, V]` | `call: m: Map.Map[String, Int] = Map.empty()  # omit [K, V]; infer from type annotation` |
| `Data.chunks` | `fn chunks[A](xs: List[A], size: Int) -> List[List[A]] fails InvalidSize` | `call: Data.chunks(xs, size)  # omit [A]` |

### 2. 検出: 構造化診断 Rule #8（`E1109` → `explicit_type_args` / `omit_type_args`）

`tools/diagnostics.py` は `E1109` 発生時に該当ソース行を安全なプロジェクト境界内で検証し、Emela 型構文パーサで `callee[TypeArgs](` を厳密に判定した場合のみ `explicit_type_args` と修復ヒント `omit_type_args` を返します（添字やコメント、通常の `match` 改行崩れは誤検知しません）。

```sh
printf 'import Data.JsonLines.{LineSyntax, LineDecode}\npub fn f(text: String) -> List[Int] fails LineSyntax | LineDecode {\n  JsonLines.decode[Int](text)\n}\n' | ./api check - --json
```

計測時点の実際の出力（抜粋せずそのまま。現在は要約の `summary` と該当行の `source` も付きます）:

```json
{"ok": false, "total": 2, "diagnostics": [{"severity": "error", "code": "E1109", "message": "expected newline or `}` after statement", "at": "src/main.emel:3:19", "notes": [], "detail": {"kind": "explicit_type_args", "callee": "JsonLines.decode", "type_args": "Int"}, "repairs": [{"action": "omit_type_args", "callee": "JsonLines.decode", "type_args": "Int", "hint": "Emela infers generic type arguments; omit `[Int]` in `JsonLines.decode(...)` and annotate the binding or return type instead"}]}]}
```

### 3. 実測での `explicit_type_args` 件数

今回の 3 モデル・60 ペア実行（10 課題 × 2 条件 × 3 モデル）では、**全 60 実行で `explicit_type_args = 0` 件**でした。

- `jsonl_chunk_totals`（仕様文に型注釈付き呼び出し例なし）の `enhanced` R1 は、3 モデルすべてが `xs: List[Int] = JsonLines.decode(text)` / `nums: List[Int] = JsonLines.decode(text)` として**初回合格**しました（事前検証の `emela-data` GLM-5.3 試行で発生した `JsonLines.decode[Int](text)` の `E1109` は解消）。
- `jsonl_unique_counts` では課題仕様文自体に `xs: List[String] = JsonLines.decode(text)` が含まれていたため、両群とも `explicit_type_args = 0` だった点は仕様文の効果も含みます。
- 下表の `E1109` 列（baseline 9 件・enhanced 7 件）はすべて構文回復由来の別原因（主に `match` アーム直後の改行 `if`、配列添字 `a[from]`、推論テキスト漏出）であり、`explicit_type_args_count` と分離して集計したことで誤認を防げています。

## 3 モデル比較結果

以下は `python3 tools/eval_ab.py report --markdown --inputs bench/ab_results/glm-5.3.json bench/ab_results/deepseek-v4.1-flash.json bench/ab_results/gemini-4-carbon.json` の出力と一致します。

| Model | Mode | Total | First-Try Pass | Final Pass | Hidden Pass | Retry Recoveries | Recovery Rate | Avg Attempts | E1109 | Explicit Type Args | Compile / Public / Hidden / Infra / Pass |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `opencode-go/glm-5.3` | baseline | 10 | 4 | 10 | 10 | 6 | 100.0% | 1.70 | 3 | 0 | 0 / 0 / 0 / 0 / 10 |
| `opencode-go/glm-5.3` | enhanced | 10 | 5 | 10 | 10 | 5 | 100.0% | 1.50 | 4 | 0 | 0 / 0 / 0 / 0 / 10 |
| `opencode-go/deepseek-v4.1-flash` | baseline | 10 | 2 | 10 | 10 | 8 | 100.0% | 2.00 | 5 | 0 | 0 / 0 / 0 / 0 / 10 |
| `opencode-go/deepseek-v4.1-flash` | enhanced | 10 | 6 | 10 | 10 | 4 | 100.0% | 1.40 | 3 | 0 | 0 / 0 / 0 / 0 / 10 |
| `antigravity/gemini-4-carbon (low)` | baseline | 10 | 6 | 9 | 9 | 3 | 75.0% | 1.50 | 1 | 0 | 1 / 0 / 0 / 0 / 9 |
| `antigravity/gemini-4-carbon (low)` | enhanced | 10 | 7 | 10 | 10 | 3 | 100.0% | 1.30 | 0 | 0 | 0 / 0 / 0 / 0 / 10 |
| **Combined** | baseline | 30 | 12 | 29 | 29 | 17 | 94.4% | 1.73 | 9 | 0 | 1 / 0 / 0 / 0 / 29 |
| **Combined** | enhanced | 30 | 18 | 30 | 30 | 12 | 100.0% | 1.40 | 7 | 0 | 0 / 0 / 0 / 0 / 30 |

## 失敗時フィードバック文字数の削減

再試行に返却したコンパイル・公開テスト失敗時の `feedback` 文字数（合格・`hidden` 時は 0 文字）です。

| Model | Baseline R1 (失敗数) | Enhanced R1 (失敗数) | R1 削減率 | Baseline 合計 (失敗数) | Enhanced 合計 (失敗数) | 合計削減率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `opencode-go/glm-5.3` | 8,181 (6) | 743 (5) | -90.9% | 8,695 (7) | 743 (5) | -91.5% |
| `opencode-go/deepseek-v4.1-flash` | 14,263 (8) | 760 (4) | -94.7% | 15,136 (10) | 760 (4) | -95.0% |
| `antigravity/gemini-4-carbon (low)` | 20,314 (4) | 295 (3) | -98.5% | 26,467 (6) | 295 (3) | -98.9% |
| **Combined** | **42,758 (18)** | **1,798 (12)** | **-95.8%** | **50,298 (23)** | **1,798 (12)** | **-96.4%** |

特に `enhanced` では **R2 の再試行失敗が 3 モデル合計で 0 件**（12/12 件が 2 回目で合格）となり、R3 が必要になったのは `baseline` のみ（計 5 試行、うち 1 件が未回復）でした。

## 課題別マトリクス

| Task | opencode-go/glm-5.3 (baseline) | opencode-go/glm-5.3 (enhanced) | opencode-go/deepseek-v4.1-flash (baseline) | opencode-go/deepseek-v4.1-flash (enhanced) | antigravity/gemini-4-carbon (low) (baseline) | antigravity/gemini-4-carbon (low) (enhanced) |
| --- | --- | --- | --- | --- | --- | --- |
| `split_at_cuts` | pass (1) | compile -> pass (2) | compile -> pass (2) | compile -> pass (2) | pass (1) | pass (1) |
| `split_by_weight` | compile -> pass (2) | compile -> pass (2) | compile -> pass (2) | pass (1) | compile -> pass (2) | compile -> pass (2) |
| `equal_splits` | pass (1) | pass (1) | pass (1) | pass (1) | pass (1) | pass (1) |
| `run_ranges` | compile -> pass (2) | compile -> pass (2) | compile -> pass (2) | compile -> pass (2) | pass (1) | pass (1) |
| `partition_sums` | compile -> pass (2) | pass (1) | compile -> pass (3) | pass (1) | pass (1) | compile -> pass (2) |
| `jsonl_chunk_totals` | pass (1) | pass (1) | pass (1) | pass (1) | pass (1) | pass (1) |
| `grid_row_sums` | compile -> pass (2) | pass (1) | compile -> pass (3) | pass (1) | compile -> compile (3) | pass (1) |
| `grid_transpose_flat` | pass (1) | pass (1) | compile -> pass (2) | compile -> pass (2) | compile -> pass (2) | compile -> pass (2) |
| `jsonl_unique_counts` | compile -> pass (3) | compile -> pass (2) | compile -> pass (2) | pass (1) | pass (1) | pass (1) |
| `partition_by_breaks` | compile -> pass (2) | compile -> pass (2) | compile -> pass (2) | compile -> pass (2) | compile -> pass (2) | pass (1) |

## 主な失敗・回復パターン

- **存在しない API の幻覚防止 (`grid_row_sums`)**: `enhanced` は **3 モデルすべて初回合格**。一方 `baseline` では GLM-5.3（`E3105`: `InvalidShape` のフィールド不一致）、DeepSeek V4.1 Flash（`Array.get` の戻り値型誤認で 3 回試行）、Gemini 4 Carbon（R1 で `Grid.row_offset`、R2 で `Grid.row` を幻覚して `E2102`、R3 で思考文漏出となり唯一の最終不合格）が発生しました。
- **診断スパムの抑制**: Gemini 4 Carbon の `split_by_weight` では関数名 `loop` が予約語と衝突し、`baseline` は 46 エラー・**12,860 文字**の生診断を返したのに対し、`enhanced` は要約 3 行 + `+44 more` の **195 文字**で同等に R2 回復しました。
- **修復ヒントの実例 (`jsonl_unique_counts`)**: GLM-5.3 `enhanced` R1 で `Map` を型として使って発生した `E2106` に対し、`fix: import the type directly: import Std.Map.{Map}` を返し、R2 で合格しました（`baseline` は `Ok`/`Err` 混同などを経て R3 まで要しました）。
- **戻り値型違いの減少 (`E3001`)**: `E3001` の出現数は `baseline` 10 件（特に DeepSeek の `Array.get` が `Option[Int]` を返す点や `Grid.size` を `Option` と誤認）に対し、`enhanced` では **0 件**でした。

## 制約と留意点

1. **各セル 1 回実行**: クラウドモデルを含む単発実行のため、分散・再現性の統計的有意性までは主張しません。
2. **バンドル処置**: `enhanced` は `--brief` 情報（ジェネリック `call:` を含む）と要約・構造化診断を同時に有効化しています。それぞれの単独寄与の切り分けは今後の課題です。
3. **共通構文メモの曖昧さ**: 共有の 9 行メモに書いた「`match` アーム内の `if` はブレースまたは改行が必要」の「改行」は Emela 0.29.2 では実際には不十分で、GLM-5.3 と DeepSeek の `E1102`/`E1109` 連鎖の主因になりました。次回改訂時は「必ず `{ ... }` で囲む」に修正すると、構文由来のノイズをさらに減らせます。
4. **プロンプトのヒント重複**: 上記の通り、`jsonl_unique_counts` では仕様文自体が型注釈付き `JsonLines.decode` 例を含んでいたため、両群の差を見る際は `jsonl_chunk_totals` と併せて読む必要があります。
5. **計測外のコスト**: ローカルのコンパイル・テスト実行時間や、`--brief` 添付による入力トークン増分は別指標です。

## 再現コマンド

```sh
export PATH="$HOME/.emela/bin:$PATH"
python3 tools/eval_ab.py --verify-ref
python3 tools/eval_ab.py report --markdown --inputs \
  bench/ab_results/glm-5.3.json \
  bench/ab_results/deepseek-v4.1-flash.json \
  bench/ab_results/gemini-4-carbon.json
```
