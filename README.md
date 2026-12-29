# emela-ai

Emela で分割、添字、集計、JSON Lines を扱うための独立したライブラリとローカルの開発ツールです。AI に渡す情報は関数名と引数順から始め、必要に応じて型、境界例、仕様の節、実装、Lean 定理までたどれます。

**[実測と反例をブラウザで見る（v0.1.0）](docs/index.html)　[複数モデル A/B 比較](docs/AB_BENCHMARK.md)　[実装と定理](docs/PROOFS.md)　[評価方法](docs/EVALUATION.md)　[別の Pome への導入](docs/AUTHORING.md)　[他言語との比較](docs/DESIGN.md)**

## 公式の変更を追う

`./update` で公式 spec と Emela の `main` を別々に比較し、影響のある証明、未対応の節・ファイル、検査待ちの正式版を表示します。確認だけなら Python 3.11 以降と Git があれば使えます。リポジトリのルートで実行してください。

```sh
./update                 # GitHub を確認して、差分と未検証版を表示
./update --check         # 保存した記録と手元の検証対象を照合
./update --progress      # 版ごとの照合、回答の成績、定理や関数の増減を表示
```

公式の更新が続くときは、調査結果を保存しておくと、あとからその時点の組を検証できます。次のコマンドは保存した差分を照合し直して、別の作業場所に更新候補を作ります。

```sh
mkdir -p target
./update --json > target/selected-main.json
./update --prepare --from-review target/selected-main.json
```

`85a1898` までの [コンパイラ側の 600 定理](emela-lean/docs/PAIRS.md) は、仕様 297 節のうち 89 節にある規則の一部を扱います。たとえば [改行の先読み](emela-lean/docs/PAIRS.md#continuation-cache) では、空行やコメントを飛ばすとき、再利用する位置が末尾を越えず、毎回探し直した場合と同じ判定になることを示しました。

[更新の進め方と AI 評価](docs/UPDATES.md) · [最初の差分と実測](https://github.com/Nyanziba/emela-ai/blob/ea0a0a2f2185e1310fbb8d6c5b114cbcf55cbcb8/docs/PROGRESS.md) · [解放処理の変更](https://github.com/Nyanziba/emela-ai/blob/f23f8c39592617d21135cae4bdaf799946e41bdd/docs/PROGRESS.md) · [改行の先読みと実験機能の変更](docs/PROGRESS.md) · [検証記録](history/) · [コンパイラと仕様の対応](emela-lean/docs/PAIRS.md)

## 一定の幅と切れ目の位置を区別する

`Data.split_at_cuts(7, [5, 2, 5, 0, 9])` は `[(0, 2), (2, 5), (5, 7)]` を返します。切れ目は順不同で、重複、両端、範囲外は無視します。一定幅で区切るときは `Data.chunk_ranges(length, width)` を使います。

```sh
./api split-plan --probe --example '{"n":9,"points":[6,3,6],"expect":[[0,3],[3,6],[6,9]]}'
```

この例では、切れ目の個数 3 を幅にした式もテストを通ります。`--probe` は `n=3`、`points=[2]` で両方の式を試します。切れ目で分けると 2 区間、個数を幅にすると 3 区間です。期待する結果で絞り込めます。[区別できる理由を示した Lean 定理](examples/README.md) と [AI の回答とトークンの比較](bench/updates/README.md) も参照できます。

```sh
./api split-plan --verified --example '{"n":3,"points":[2],"expect":[[0,2],[2,3]]}'
# Data.split_at_cuts(n, points)
./api Data.split_at_cuts --proof
```

`--verified` は Lean の証明ファイルと、使用中の Emela での JS・ネイティブ・Wasm の照合記録を確認します。公開例に合う式が 1 個なら、その式を返します。別の入力でも意図どおりかテストしてください。

`--ask-local` を付けると、複数の式が残った場合だけローカルの Ollama に選択を頼みます。この例では 1 式に決まるので、Ollama を起動せず試せます。

```sh
./api split-plan --ask-local '指定位置で区切る' --json \
  --example '{"n":3,"points":[2],"expect":[[0,2],[2,3]]}'
```

`--json` を外すと、選んだ式だけを返します。[12 問での実測](bench/updates/README.md) では、Qwen2.5-Coder の 3B・0.5B とも生成が **12 回から 8 回** に減りました。追加例まで合格した問数は 3B で 8 → 10、0.5B で 5 → 8 でした。これは各 1 回の比較です。意図した式が候補にない場合もあるので、[保証の条件と失敗例](docs/EVALUATION.md) を確認してください。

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

前回の 21 検証関数・`Data.Contract`・ジェネリック呼び出し例（`--brief` の `call:`）・構造化診断（`./api check - --json`）を用いた **10 課題 × 2 条件 × 3 モデル（計 60 ペア実行）** の比較は [docs/AB_BENCHMARK.md](docs/AB_BENCHMARK.md) にまとめています。3 モデル合計で初回正解 12/30 → 18/30、最終正解 29/30 → 30/30、失敗時フィードバック文字数 42,758 → 1,798（初回 -95.8%）、明示型引数 `explicit_type_args` は 0 件でした。

## まず 1 分で試す

このページの例は Git で取得した版を使い、リポジトリ直下で実行します。[公開済み v0.1.0](https://github.com/Nyanziba/emela-ai/tree/v0.1.0) の使い方は同タグの README を参照してください。検索には Emela と Python 3.11 以降、JS 実行には Node.js を使います。ライブラリ自体は標準 API だけに依存します。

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

[実行例と 25 定理](examples/README.md) は 1 行 1 画素の JSON Lines を読み、2 行目を取り出して分割します。欠けた画素、列数 0、型違いの入力もテストします。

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
| 既存 Pome の構造化診断と修復ヒント（`E1109` 明示型引数等）を受け取る | `./api check examples`、`./api check - --json` |
| 複数モデル A/B 比較の集計表を出力する | `python3 tools/eval_ab.py report --markdown --inputs bench/ab_results/*.json` |

`./api check -` は標準入力の Emela モジュールを使い捨ての利用側 Pome で型検査します。`--run` は JS 上でカードのテストを 1 つ実行します。`image-plan --example` は候補のテスト、`./check` はプロジェクトの検証を実行します。自分が信頼する Pome にだけ使用してください。

## AI の返答候補を絞る

```sh
./api Grid --schema --vars h,w,x,y
./api Data.count_by --forms --params 'xs: List[String]' \
  --returns 'List[(Int, Int)]' --include Std.Map.to_list --include String.length
```

後者では `Map.to_list(Data.count_by(xs, String.length))` が得られます。`--forms` を `--plan` に変えると、式が一意なら候補を返します。選択肢が残るときは関係する関数名と引数順だけを返します。`--plan --json` で受け取る場合は `candidate` が `null` のときだけ `context` と `schema` をモデルに渡します。候補は利用側のテストで検査してください。

`--forms` を `--schema` に変えると、構造化出力に使える JSON Schema が得られます。`{"expr":"..."}` の形で受け取ります。型を使うモードは公開シグネチャから呼び出し 1〜2 個の式を列挙します。`{w|h}` は同じ型の名前の選択肢です。引数の意味、同じ名前の重複、trait やエラー処理は、実際に型検査・実行して確かめます。[制約の詳細と再現手順](docs/EVALUATION.md) を参照してください。

## 自分のアプリで使う

[Data 0.2.0](data/README.md) と [Grid 0.1.0](grid/README.md) は独立したローカル Pome です。Data には配布済み v0.1.0 の 14 関数に加えて、区間の検査 `Data.check_ranges` と切れ目による分割 `Data.split_at_cuts` があります。テストで使う `Data.Contract` の補助関数 5 件は Lean の集計から除いています。下記の名前と版はローカルの依存を解決する識別子です。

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

[Data の 16 関数と Grid の 6 関数](docs/PROOFS.md) について、Lean の定理は計 116 件、実行対象ごとの照合入力は 62,870 件です。JS では 33 種類の誤実装を検出しました。利用例は別に 25 定理・6,080 入力・1 種類の誤実装です。`./certificate` は合計 141 定理の [記録](certificates/manifest.json) を照合し、保存した証明を再検査します。コンパイラの定理は [別冊](emela-lean/README.md) に分けています。

| コマンド | 内容 |
|---|---|
| `./certificate` | Emela とモデルを使わず、保存した 141 定理の証明を再検査。指定版の Lean と Lake が必要 |
| `./check --quick` | ツールのテスト、整形、型検査、サンプルとライブラリの JS テスト。Lean は不要 |
| `./check --target js` | 上記に Lean のビルド、カーネルでの再検査、公理の点検、JS との照合を追加 |
| `./check` | JS・ネイティブ・Wasm の全てを照合 |
| `./check --fresh --mutations --record` | 依存する宣言も再検査し、コピーに入れた誤りを検出。全て成功したら検索用の照合記録を更新 |
| `./certificate --write` | 記録が最新の場合に 141 定理の証明を再出力し、検査してから置換 |
| `python3 tools/eval_ab.py --verify-ref` | 10 課題 A/B ベンチマークの模範解答を baseline・enhanced・hidden で検証 |
| `python3 tools/eval_ab.py report --markdown --inputs bench/ab_results/*.json` | 保存済みの 3 モデル A/B 結果を集計 |
| `./evaluate --reference` | 30 問の模範解答を 105 入力で実行 |
| `./evaluate --replay bench/updates/v0.29.3-typed.json` | 今回の分割課題で、型で制約した 2 条件の保存済み回答をオフラインで再採点 |
| `./evaluate --report bench/updates/v0.29.3.json` | 語彙を制約した 3 条件の初回成功数と消費トークンを集計 |
| `./tools/run tools/image_trials.py --probe` | 変数の意味を明示した追加検査。モデルなしで選べた式と、候補を区別できる例を確認 |
| `./evaluate --reference --suite updates` | 今回の 12 問で 47 件の期待値を検査 |
| `./tools/run tools/proofdocs.py --check` | 公開 API、定理、照合記録と対応表のずれを検査 |

- 動作確認の対象は Emela `0.29.2+aa404b0`、[正式版 v0.29.3](https://github.com/emela-lang/emela/releases/tag/v0.29.3)、[公式 main の 8021dc2](https://github.com/emela-lang/emela/tree/8021dc2e73d1571a3f1e9e7fec500640ec75d68b)、[4cbafa0](https://github.com/emela-lang/emela/tree/4cbafa0e896970a7aa1e94787584645f00a56a8e)、[85a1898](https://github.com/emela-lang/emela/tree/85a1898f2164b74ef728de9f913a87dc31f4afbf) です。`EMELA=/absolute/path/to/emela ./check` で切り替えられます。通常は `EMELA`、`PATH`、`~/.emela/bin/emela` の順で探します。Python は `EMELA_AI_PYTHON` で指定できます。
- 照合には Lean 4.37.0 と Lake が必要です。各 `verification/lean-toolchain` に固定し、外部 Lean ライブラリは使いません。初めてのツールチェーン取得にはネットワークを使う場合があります。
- 実行環境は macOS arm64、Python 3.15、Node.js 26.8.1、Apple clang 21、Wasmtime 52.0.0 です。ネイティブには C コンパイラ、Wasm には Wasmtime を使います。`./api split-plan --ask-local` は候補が複数残るときだけローカルモデルを呼びます。評価でモデルを呼ぶのは `./evaluate --run` と `./update --verify … --measure` です。

[固定版の選び方とコンパイラ側の確認範囲](docs/UPSTREAM.md) も参照できます。[固定した仕様](https://github.com/emela-lang/spec/tree/6242b6cafc397cc1192b4ceb1358adcc04acf474) の関連節と対応づけています。定理は Lean 上のモデルについて成立します。Emela での一致は入力を列挙した実行確認です。抽出器、標準ライブラリやコンパイラ全体の正しさは、この結果からは導けません。
