# emela-ai

Emela で分割、添字、集計、JSON Lines を扱うための独立したライブラリとローカルの開発ツールです。AI に渡す情報は関数名と引数順から始め、必要に応じて型、境界例、仕様の節、実装、Lean 定理までたどれます。

**[実測と反例をブラウザで見る（v0.1.0）](docs/index.html)　[複数モデル A/B 比較](docs/AB_BENCHMARK.md)　[実装と定理](docs/PROOFS.md)　[評価方法](docs/EVALUATION.md)　[別の Pome への導入](docs/AUTHORING.md)　[他言語との比較](docs/DESIGN.md)**

## 先に例を実行すると、AI に渡す問題を減らせる

横を x、縦を y とする画像なら、次の 1 行で型と引数の役割から候補を作り、期待する添字になる式を実際にテストできます。

```sh
./api image-plan --example '{"w":3,"h":2,"x":1,"y":0,"expect":2}'
```

この例では `Grid.transpose_index(h, w, Grid.offset(h, w, y, x))` が残ります。期待値を 1 にすると `Grid.offset(h, w, y, x)` です。`--function transposed_pixel` を加えると、必要な import と `fails` を含む公開関数を生成し、添えた例をテストしてから返します。[座標規約と入力例](docs/COORDINATES.md) では、候補が複数残る例、JSON の受け取り方、AI の返答を `./api --xy` で点検する方法も扱います。

候補が複数残るときは、`--probe` を使うと違いが出る入力と各候補の結果が返ります。例えば 2 行 4 列の右下は、転置しても添字 7 です。次のコマンドは 2 行 3 列の行 1、列 0 を提案し、通常なら 3、転置するなら 1 になることを実際の Emela で確かめます。

```sh
./api image-plan --probe --example '{"h":2,"w":4,"x":3,"y":1,"expect":7}'
```

| 実験 | 条件 | 最終正解 | モデル入出力の合計 |
|---|---|---:|---:|
| 分割・集計・変換・表の 30 問 | 短い指示と型情報、名前を制約 | 11 / 30 | 20,960 |
| 同じ 30 問 | 初回入力文を揃えて、型から式を制約 | 22 / 30 | 13,904 |
| 同じ 30 問 | より短い指示で、型から 5 問を直接選択 | 21 / 30 | 5,455 |
| 別の画像 36 問 | 型で絞って生成 | 21 / 36 | 8,339 |
| 同じ画像 36 問 | 公開例を先に試し、残り 12 問をモデルへ | 29 / 36 | 3,076 |

ローカルの `qwen2.5-coder:3b` で式 1 個を補完する v0.1.0 時点（14 関数・118 定理）の実測です。失敗と再試行を含み、検査の計算費用と Schema の転送量は含みません。画像の事前検査は 36 問の失敗を観察して作った追加実験です。生成後に引数順だけを直す方法は、同じ 36 問で 21 問のままでした。[全成績](docs/RESULTS.md) と [問題別ビュー](docs/index.html)（および `dist/emela-ai-0.1.0.zip`）は当時の記録として変更せず保存しています。

現行の 21 検証関数・`Data.Contract`・ジェネリック呼び出し例（`--brief` の `call:`）・構造化診断（`./api check - --json`）を用いた **10 課題 × 2 条件 × 3 モデル（計 60 ペア実行）** の比較は [docs/AB_BENCHMARK.md](docs/AB_BENCHMARK.md) にまとめています。3 モデル合計で初回正解 12/30 → 18/30、最終正解 29/30 → 30/30、失敗時フィードバック文字数 42,758 → 1,798（初回 -95.8%）、明示型引数 `explicit_type_args` は 0 件でした。

## まず 1 分で試す

ZIP は展開して `emela-ai` に移動してから実行します。検索には Emela と Python 3.11 以降、JS 実行には Node.js を使います。ライブラリ自体は標準 API だけに依存します。

```sh
export PATH="$HOME/.emela/bin:$PATH"
./api 添字から座標 --hint
./api Grid.offset
./api Grid.offset --run
./api Grid.offset --proof
./api Data.chunks --test | ./api check -
emela run examples
```

2 行 3 列の表で `Grid.offset(2, 3, 0, 3)` は `InvalidCell(0, 3)` です。単に `0 * 3 + 3` と計算すると次の行の先頭を読めてしまいます。`Grid.offset` は平坦化する前に両軸を検査します。

[実行例と 18 定理](examples/README.md) は 1 行 1 画素の JSON Lines を読み、2 行目を取り出して分割します。欠けた画素、列数 0、型違いの入力もテストします。

```text
[2,1,2]
[[2,1],[2]]
[[2,1],[1,2]]
```

## 普段は短い問い合わせで使う

| やりたいこと | コマンド |
|---|---|
| 名前を Python、Rust、C++ の用語や日本語から探す | `./api Counter`、`./api 'Rust windows'`、`./api 'views::chunk'`、`./api 転置` |
| モジュールの概要を得る | `./api Data`、`./api Grid --hint` |
| 引数の順と境界条件だけ知る | `./api slice_exact --hint` |
| import と型、ジェネリック関数の省略呼び出し例（`call:`）を見る | `./api Grid.get --brief`、`./api Data.JsonLines.decode --brief`、`./api --std Std.Map.empty --brief` |
| 正常例と失敗例をコード生成に渡す | `./api JsonLines.decode --usage` |
| そのまま使えるテストを取得・実行する | `./api zip_exact --test`、`./api zip_exact --run` |
| 仕様、実装、定理、適用範囲をたどる | `./api Grid.get --proof --json` |
| 標準 API の生成ドキュメントを見る | `./api --std Std.Array.get --full` |
| 型検査だけ行い、直す所と直し方を受け取る | `./api check examples`、`./api check - --json` |
| 型検査とテストの両方が通ったかを調べる（[書き終わりの検査](#書き終わりを検査する)） | `./api check examples --run` |
| 複数モデル A/B 比較の集計表を出力する | `python3 tools/eval_ab.py report --markdown --inputs bench/ab_results/*.json` |

`./api check -` は標準入力の Emela モジュールを使い捨ての利用側 Pome で型検査します。`./api 名前 --run` は JS 上でカードのテストを 1 つ、`./api check --run` は対象のテストを全て実行します。`image-plan --example` は候補のテスト、`./check` はこのプロジェクト自体の検証を実行します。自分が信頼する Pome にだけ使用してください。

## 書き終わりを検査する

AI が書いたプログラムの型検査とテストを続けて行い、両方通ったときだけ `ok` を返します。

```sh
./api check アプリのパス --run     # プロジェクト、フォルダー、ファイルのどれか
./api check - --run < answer.emel  # 標準入力の 1 モジュール
```

通らないときは、直す間違いを該当行と直し方を付けて返します。

- 互いに関係のない間違いは、1 回でまとめて直せるように 8 件まで並べます。
- 1 つの間違いに続いて出たエラーは、件数だけにまとめます。同じ直し方の間違いは 1 件にして、行番号を添えます。
- 構文が壊れていてコンパイラがまだ読めていない部分は、ソースだけで間違いと分かるものに `(not reported yet)` を付けて先に知らせます。

例えば次のプログラムには、Emela 0.30.0 のコンパイラが 15 件のエラーを出します。

```text
fn total(xs: List[Int]) -> Int {
  let sum = 0
  for x in xs { sum += x }
  return sum
}

fn is_big(pair: (String, Int)) -> Bool {
  if pair.1 > 100 {
    true
  } else {
    False
  }
}
```

モデルに返るのは次の部分です。

```text
failed: 15 errors, showing 4
src/main.emel:2:3 E1102 expected expression
  let sum = 0
fix: write `sum = 0`, without `let`
src/main.emel:3:9 E1101 expected `<-`
  for x in xs { sum += x }
fix: Emela has no `while` or `for ... in`; use `List.each(xs, |x| { ... })`, `List.fold(xs, 0, |sum, x| sum + x)`, or `loop go(i: 0) { if i < n { go(i + 1) } else { i } }`
src/main.emel:4:3 E1102 expected expression
  return sum
fix: drop `return`: a block ends with its value. To stop early, write `if c { a } else { b }`
src/main.emel:8:11 E1101 expected lower name
  if pair.1 > 100 {
fix: a tuple has no `.1`; take it apart: `(x, y) = pair`, or as a parameter `|(x, y)| ...`
src/main.emel:9:5 E2101 cannot find value `true` (not reported yet)
  true
fix: write `True`
+11 more, mostly caused by the above
```

型が通ってテストが失敗したときは、失敗した `assert` の場所と左右の値を返します。

| 終了コード | 意味 | 次にすること |
|---|---|---|
| 0 | 型検査とテストが通った | 完了 |
| 1 | まだ通っていない。テストが 1 つもない場合も含む | 出力をそのままモデルに返す |
| 2 | 検査できなかった。パスの間違いや Node.js がない場合など | 人が環境を直す |

`--run` を省くと型検査だけになります。`--limit` で件数を、`--timeout` でテストの制限時間（既定は 60 秒）を変えられます。時間切れのテストは、起動したプロセスも含めて止めます。`--json` は同じ内容を JSON で返します。まだ報告されていない間違いは `severity` が `next` です。

### 通るまで完了にしない

OpenCode のように [`AGENTS.md` を読むツール](https://opencode.ai/docs/instructions/) では、アプリの `AGENTS.md` に 1 行加えます。守るかどうかはモデル次第です。

```md
- 変更したら `/絶対パス/emela-ai/api check . --run` を実行し、`ok` から始まる行が返るまで直す。
```

Claude Code では、アプリの `.claude/settings.json` に [Stop hook](https://code.claude.com/docs/en/hooks-guide) を置くと、通るまで応答を終えられません。コード 1 のときだけ止め、コード 2 では止めません。

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "/絶対パス/emela-ai/api check \"$CLAUDE_PROJECT_DIR\" --run >&2; case $? in 1) exit 2;; 2) exit 1;; esac"
          }
        ]
      }
    ]
  }
}
```

質問に答えただけの応答でも動きます。書きかけのアプリでは外してください。ツールを使わずに 8 回続けて止められると、Claude Code が打ち切ります。

## AI の返答候補を絞る

```sh
./api Grid --schema --vars h,w,x,y
./api Data.count_by --forms --params 'xs: List[String]' \
  --returns 'List[(Int, Int)]' --include Std.Map.to_list --include String.length
```

後者では `Map.to_list(Data.count_by(xs, String.length))` が得られます。`--forms` を `--plan` に変えると、式が一意なら候補を返します。選択肢が残るときは関係する関数名と引数順だけを返します。`--plan --json` で受け取る場合は `candidate` が `null` のときだけ `context` と `schema` をモデルに渡します。候補は利用側のテストで検査してください。

`--forms` を `--schema` に変えると、構造化出力に使える JSON Schema が得られます。`{"expr":"..."}` の形で受け取ります。型を使うモードは公開シグネチャから呼び出し 1〜2 個の式を列挙します。`{w|h}` は同じ型の名前の選択肢です。引数の意味、同じ名前の重複、trait やエラー処理は、実際に型検査・実行して確かめます。[制約の詳細と再現手順](docs/EVALUATION.md) を参照してください。

## 自分のアプリで使う

[Data 0.2.0](data/README.md) の Lean 検証対象 15 関数（`Data.check_ranges` を追加）とテスト時契約補助の `Data.Contract` 5 関数（`data/src/contract.emel`、Lean 集計対象外）、および [Grid 0.1.0](grid/README.md) の 6 関数は独立した Pome です。v0.1.0 基準の 14 関数（配布済み `emela-data-0.1.0.zip` と同一）に `Data.check_ranges` と `Data.Contract` を加えています。前版のディレクトリは不要です。両方とも配布物内のローカル版です。名前は Pome の識別子です。リモート公開やタグ作成は行っていません。

アプリと `emela-ai` が隣り合う場合、必要な行をアプリの `Pome.toml` に追加し、アプリ側で `emela pome install` を実行します。配置が異なる場合は相対パスを調整してください。[同梱の利用例](examples/Pome.toml) も参照できます。

```toml
[dependencies]
"github.com/Nyanziba/emela-data" = "v0.2.0"
"github.com/Nyanziba/emela-grid" = "v0.1.0"

[replace]
"github.com/Nyanziba/emela-data" = { path = "../emela-ai/data" }
"github.com/Nyanziba/emela-grid" = { path = "../emela-ai/grid" }
```

利用側では `import Data`、`import Grid`、`import Data.JsonLines` とし、関数は `Data.chunks`、`Grid.position`、`JsonLines.decode` と呼びます。ライブラリ内部のテストでは自身のルートモジュールが `Lib` になります。

## 再検証する

[Data と Grid の 21 関数](docs/PROOFS.md)（`Data` 15 関数 + `Grid` 6 関数；`Data.Contract` 5 補助関数は集計外）に対して Lean の定理は計 110 件（`Data` 83 + `Grid` 27）です。実装との照合は実行対象ごとに 58,190 入力（`Data` 23,424 + `Grid` 34,766）です。JS では誤りを 29 種類（`Data` 22 + `Grid` 7）入れたコピーで差が出ることも確認しました。利用例は別に 18 定理・6,080 入力・1 種類の誤りです。`./certificate` はこの計 128 定理（計 64,270 入力・30 誤実装検出）の [書き出し記録](certificates/manifest.json) を照合し、保存した証明を Lean のカーネルに渡します。

| コマンド | 内容 |
|---|---|
| `./certificate` | Emela とモデルを使わず、保存した 128 定理の証明を再検査。指定版の Lean と Lake が必要 |
| `./check --quick` | ツールのテスト、整形、型検査、サンプルとライブラリの JS テスト。Lean は不要 |
| `./check --target js` | 上記に Lean のビルド、カーネルでの再検査、公理の点検、JS との照合を追加 |
| `./check` | JS・ネイティブ・Wasm の全てを照合 |
| `./check --fresh --mutations --record` | 依存する宣言も再検査し、コピーに入れた誤りを検出。全て成功したら検索用の照合記録を更新 |
| `./certificate --write` | 記録が最新の場合に 128 定理の証明を再出力し、検査してから置換 |
| `python3 tools/eval_ab.py --verify-ref` | 10 課題 A/B ベンチマークの模範解答を baseline・enhanced・hidden で検証 |
| `python3 tools/eval_ab.py report --markdown --inputs bench/ab_results/*.json` | 保存済みの 3 モデル A/B 結果を集計 |
| `./evaluate --reference` | 30 問の模範解答を 105 入力で実行 |
| `./evaluate --replay bench/results/typed.json` | 型で制約した 2 条件の保存済み回答をオフラインで再採点 |
| `./tools/run tools/image_trials.py` | 画像の事前選別とモデルに回した問題を再検査 |
| `./tools/run tools/image_trials.py --probe` | 変数の意味を明示した追加検査。モデルなしで選べた式と、候補を区別できる例を確認 |
| `./tools/run tools/scoreboard.py --xy --check` | 追加の診断を再採点し、記録と画面に差がないか確認 |
| `./tools/run tools/proofdocs.py --check` | 公開 API、定理、照合記録と対応表のずれを検査 |

- 動作確認は Emela `0.29.2+aa404b0` と [8f97d96](https://github.com/emela-lang/emela/tree/8f97d967f9156ca1f568ceeedcc8768b1d9bca08)、[d9a7064](https://github.com/emela-lang/emela/tree/d9a7064447c0ed3b7debae038975162e99bf07db)、[4fe285d](https://github.com/emela-lang/emela/tree/4fe285d3ee815328ae8397669f5d07f9cbd9ea83)、[公式 main の 8e113a0](https://github.com/emela-lang/emela/tree/8e113a0eb16fde5c127f7bf938da62393ae7cc33) で行いました。`EMELA=/absolute/path/to/emela ./check` で切り替えられます。通常は `EMELA`、`PATH`、`~/.emela/bin/emela` の順で探します。Python は `EMELA_AI_PYTHON` で指定できます。
- 照合には Lean 4.37.0 と Lake が必要です。各 `verification/lean-toolchain` に固定し、外部 Lean ライブラリは使いません。初めてのツールチェーン取得にはネットワークを使う場合があります。
- 実行環境は macOS arm64、Python 3.15、Node.js 26.8.1、Apple clang 21、Wasmtime 52.0.0 です。ネイティブには C コンパイラ、Wasm には Wasmtime を使います。モデルを使うのは評価の `--run` のみです。

[固定版の選び方とコンパイラ側の確認範囲](docs/UPSTREAM.md) も参照できます。[固定した仕様](https://github.com/emela-lang/spec/tree/47c373e26e09dc0f3d816dd233759e9ce6121cd5) の関連節と対応づけています。定理は Lean 上のモデルについて成立します。Emela での一致は入力を列挙した実行確認です。抽出器、標準ライブラリやコンパイラ全体の正しさは、この結果からは導けません。
