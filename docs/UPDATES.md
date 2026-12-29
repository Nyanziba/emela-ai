# Emela の版が変わったら

普段はリポジトリ直下で `./update` を実行します。実行時に公式の 2 本の `main` と正式版を調べます。自動で常駐したり、コミットや公開を行ったりする処理はありません。

[今回の比較](PROGRESS.md) · [版によって変わった挙動](UPSTREAM.md) · [AI 評価と失敗例](../bench/updates/README.md) · [検証した版の一覧](../history/)

## 1　何が変わったか調べる

```sh
./update
./update --json
```

Python 3.11 以降、Git、GitHub への接続を使います。公開された [Emela のリリース](https://github.com/emela-lang/emela/releases) のうち `v0.29.3` からの `vMAJOR.MINOR.PATCH` が対象です。ドラフト、プレリリース、リリースを伴わないタグは含めません。タグが移動したり記録した正式版が消えたりした場合は照合を止めます。

- `target/upstream/REVIEW.md` には以前の仕様・実装からの差、直接関わる定理の組、そこを参照する別の組、変更された未対応箇所と全体の残りが並びます。仕様の本文は節ごと、実装とテストはファイルごとに比較します。節の移動だけでは変更に数えません。依存は Lean の型と証明からたどり、Rust の呼び出し関係は含めません。
- `--json` は要約を標準出力に返します。初めて検証する正式版は `pending_releases`、以前の構成でだけ検証した版は `recheck_releases` で区別します。全件は `target/upstream/review.json` にあります。
- 調査は専用の複製を読み、ダウンロードしたコンパイラを実行しません。両方の `spec/` の本文に差があれば終了コード 2 で止まり、差のあるパスを示します。片方の更新だけが先に届いた場合も、同じ組として採用する前に本文を確認できます。

## 2　更新候補を別の作業場所に作る

```sh
./update --prepare
```

両方の先端が固定版と一致すれば、そのまま終了します。変更があれば Git の現在のコミットから別の作業場所を作り、場所を表示します。先端のコミット、ライブラリの参照仕様、前回の比較元をそこで更新し、規則の抽出と対応表の作成を試します。ここから Lean 4.37.0 と Lake が必要です。未コミットの作業は元の場所に残ります。比較の基準になる対応表自体に未コミットの変更があれば、先にその表の内容を確定してください。

調査と候補作成の間に公式の `main` が進むことがあります。調査時点の組を後で使うには、短い JSON を別名で保存します。

```sh
mkdir -p target
./update --json > target/selected-main.json
# 差分を確認してから実行
./update --prepare --from-review target/selected-main.json
```

`--from-review` には調査で作った `target/upstream/review.json` のコピーも使えます。保存した日時と両方のコミットを使い、比較元と差分の詳細を再確認します。先端が動いても、選んだ組でだけ候補を作ります。正式版の一覧は再取得します。比較元、影響する証明やその理由、同梱仕様との一致に問題があれば、作業場所を作る前に止まります。ハッシュは意図しない変更の検出用です。自身で取得した調査結果を使ってください。候補を見直したあとは `./update --verify pinned` で検証します。

候補の `REVIEW.md` を読み、表示された作業場所で `git switch -c` に新しいブランチ名を指定します。失敗した候補も残ります。原文が変わった引用や移動先が複数ある引用は `emela-lean/docs/FINDINGS.md` で見直します。抽出器が新しいコードに対応していなければ、そこで修正して `./emela-lean/check --render` を再実行します。

レビューする変更には次の関係を残します。

| 対象 | 追加・変更するもの |
|---|---|
| 仕様と実装 | 仕様の節 ID、実装ファイルと一意な行の目印、前提と対象外の範囲を [pairs.py](../emela-lean/tools/pairs.py) に記録 |
| Lean | [Emela](../emela-lean/Emela/) に命題と証明を置き、抽出可能な条件は読み取り器で元の式と対応させる。以前の失敗を再現する例も残す |
| 実行照合 | [tests](../emela-lean/tests/) に入力と期待する観測を置き、[evidence.py](../emela-lean/tools/evidence.py) に結び付ける。実装に誤りを入れた場合の検出も試す |
| 足りないライブラリ機能 | [Data](../data/README.md)・[Grid](../grid/README.md) に必要な関数、短い例、境界例、型検査、Lean モデル、照合と誤実装の検査を加える。[ライブラリ側の手順](AUTHORING.md) を参照 |
| AI の出力 | [課題](../bench/updates/tasks.json) で参考解答、モデルに渡す例、採点用の追加例を分ける。型が同じでも間違う組には、複数の候補を区別する入力を加える |

`./update` が担当するのは差分の抽出、検証と記録です。新しい命題が仕様の意図を捉えているか、API や評価課題をどう増やすかは、変更ごとにレビューします。

### 検証中に main が進んだ例

Emela `4cbafa0` を検証中に、[仕様 `6242b6c`](https://github.com/emela-lang/spec/tree/6242b6cafc397cc1192b4ceb1358adcc04acf474) と [Emela `85a1898`](https://github.com/emela-lang/emela/tree/85a1898f2164b74ef728de9f913a87dc31f4afbf) を別に調べました。仕様 29 節、実装・テスト等 112 ファイルに変更があり、直接関わる証明は 45 組、依存を通じて関わる証明はさらに 8 組でした。

同梱仕様 31 ファイルは一致しましたが、候補で `./emela-lean/check --render` を実行すると `continuation` で止まりました。[以前の `postfix_match_follows`](https://github.com/emela-lang/emela/blob/4cbafa0e896970a7aa1e94787584645f00a56a8e/crates/emela-syntax/src/lexer/continuation.rs#L86) は改行の次から走査します。[新しい `starts_postfix_match`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/continuation.rs#L99) は呼び出し側が見つけた位置から始まるスライスを受け取ります。目印の名前を直すだけでは、空行やコメントを挟んでも正しい位置を再利用するか確認できません。そこで、位置を計算する比較条件と加算を Rust から読み取り、[先読みのモデルと定理](../emela-lean/Emela/LayoutCache.lean) を追加しました。`next <= i` の等号を落とすと、最初のトークンが改行で `next = i = 0` の場合に再探索されません。この変更と `+ 1` を落とした変更は、どちらも [検査用の誤実装](../emela-lean/tests/test_guardrails.py) として残しています。

## 3　正式版と確認した main を検証する

最初の `./check --quick` は手元の Emela を使います。`./update --verify` は選んだ版のソースからコンパイラをビルドし、各プログラムを実行します。取得元と対象の変更を確認してから実行してください。Rust と Cargo、Lean 4.37.0 と Lake、Node.js、C コンパイラ、WASI P3 に対応した Wasmtime を使います。比較用の複製とビルド結果には空きディスク容量が必要です。

```sh
./check --quick
./update --verify v0.29.3
./update --verify main
```

| 選択 | 仕様とコンパイラ | 確認する内容 |
|---|---|---|
| `--verify v0.29.3` など | 正式版のタグが指すコミットと同梱 `spec/.source` | Data、Grid、利用例の証明と 3 環境の実行、短い用例、意図的な誤実装、標準関数、依存重複と定数束縛の診断、NaN の自己比較、評価課題の参考解答と式の絞り込み |
| `--verify main` | 検査開始時の両方の先端と固定値が一致する場合 | 上記に加えて [別冊の検証](../emela-lean/README.md) 全体、公式索引、Lean の依存と公理、証明ファイルの書き出しと再検査、対応表の更新 |
| `--verify pinned` | レビューした固定コミット | `main` と同じ検査。作業中に上流が先行していても、対象のコミットがどれかを記録できる |

正式版の全コンパイラを main 向けの定理で検証したことにはなりません。固定したライブラリ仕様と、各コンパイラが同梱する仕様の違いは履歴に残ります。既知の差を正しく検出する検査も含みます。例えば JS が NaN を含む構造の中を調べない旧挙動と一致したら、その差を検査結果に明記します。

### モデルを呼ぶ場合と、回答を再利用する場合

AI の新規測定は明示的に `--measure` を付けたときです。モデルはローカル Ollama の `qwen2.5-coder:3b` です。指定先はループバックで、ポートは既定値 11434 か `--port` で選びます。検証が通ってから入力文を作るので、古い照合状態を示す注意書きが混ざるのを防げます。

```sh
./update --verify pinned --measure
EMELA="$PWD/emela-lean/.sources/emela/target/debug/emela" \
  ./tools/run tests/compare_selection.py
```

小さいモデルでも追加で測るときは、検証したコンパイラを指定します。新しいログには `bench/updates/` の下に未使用の名前を付けてください。同じ条件で中断した測定を続けるときだけ、同じ名前で `--resume` を付けます。

```sh
EMELA="$PWD/emela-lean/.sources/emela/target/debug/emela" \
  ./evaluate --run --suite updates --typed --concise --attempts 1 --seed 42 \
  --modes plan example-plan --model qwen2.5-coder:0.5b \
  --output bench/updates/new-small.json
```

既存の回答を再採点する場合は、次のコマンドだけを使います。例では `8021dc2` で生成した回答と、配布版 `0.29.2+aa404b0` での試走を正式版に適用します。固定した開発版で再採点する場合は `v0.29.3` を `pinned` に置き換えます。

```sh
./update --verify v0.29.3 \
  --answers bench/updates/main-8021dc2e73d1.json \
  --answers bench/updates/main-8021dc2e73d1-typed.json \
  --answers bench/updates/main-8021dc2e73d1-small.json \
  --answers bench/updates/installed-aa404b0-typed.json
```

`--answers` は生成済みの式を対象コンパイラで再採点します。生成時と同じコンパイラなら入力文のハッシュも照合します。別のコンパイラで再採点しても、新しくモデルを呼んだ回数には加えません。課題やライブラリのソースが変わって再現できない場合は、新しい条件で測定し直します。`--measure` と `--answers` の両方を省いても、参考解答とモデルを使わない分割の候補選択を検査します。

別の版で測るときは、新しい検証記録の `assessment.answers[].file` にある名前を使います。`--measure` では既存の測定と入力が違う場合、ファイル名に識別用のハッシュが付きます。

`--measure` は従来の 5 条件に `example-plan` を加え、12 問を各 1 回試します。これは毎回 72 回生成するという意味ではありません。公開例で決められた問の生成は省き、型と候補だけで解く `plan` と同じ入力文を用意して残りを比較します。[比較だけを行う手順](EVALUATION.md) もあります。

分割候補の選択は、証明の目録とライブラリの入力、対象コンパイラでの 3 環境の照合と誤実装の検出を確認した後に行います。ログには目録のハッシュ、試した式の数、例を通った候補、選択した式を記録します。`--replay` では公開例で選択をやり直し、保存した結果と違えば停止します。`--report` はモデルやコンパイラを使わず記録を集計します。

## 4　履歴を見直して PR に含める

```sh
./update --check
mkdir -p target
./update --progress > target/progress.md && cp target/progress.md docs/PROGRESS.md
./certificate
./emela-lean/check --replay
```

成功した検査だけが `history/` に JSON として追加されます。タグまたは main、コンパイラのコミット、記録内容のハッシュでファイルを区別します。同じ内容は再利用し、以前の内容は上書きしません。正式版のタグが検査中に動いた場合も、新しい履歴を書きません。途中の個別検査が通った場合、各ライブラリの `results.json` や証明ファイルは全工程の完了前に更新されることがあります。

- `--check` はネットワークを使わず、過去の記録と回答ログの整合、現在の固定コミットとライブラリに対応する検査記録、保存した証明のハッシュを確かめます。ハッシュはファイルの混在を検出するためのもので、第三者による署名ではありません。
- `--progress` は `docs/upstream.json` の `review_base` が指す Git コミットの対応表と現在の表を比較します。比較元のコミットが手元に必要です。共通の定理名、追加、削除、照合対象になった関数、まだ直接検証していない変更箇所を区別します。同名の定理は前後の宣言と証明の記述を比較します。定義やライブラリの意味が同じかどうかは別に確認してください。版ごとの成績では同じ回答ファイルを一度だけ数えます。結果を確認し `docs/PROGRESS.md` へ反映します。
- `./certificate` と `./emela-lean/check --replay` は保存した Lean 証明を実際に再検査します。

`--progress` は版ごとに、標準 API の有無、診断の変化、自己比較でモデルと異なった件数、ライブラリが参照する仕様の差も表にまとめます。回答の採点件数は、生成時と同じ版での確認と別の版での再採点に分けます。モデルを使わず直接選んだ式も、再試行の回答も 1 件ずつ数えます。括弧内の番号を成績表でたどると、どのモデルをどの版で使ったか分かります。同じログを複数の版で再採点しても、実測した呼び出し回数とトークン数は 1 回だけ集計します。

回答ログがある場合は、実測した正答とトークンに加えて、先に公開例を実行して候補が 1 つに決まった問でモデルを呼ばなかった場合の試算も示します。生成した版の照合記録がある場合だけ計算します。例で選んだ式が追加例で失敗したら、モデルの答えが正解でも失敗に数えます。

PR には実装、証明、短い用例、照合記録、対応表、更新した証明ファイル、新しい履歴と使用した回答ログを含めます。作業用の `target/`、`.sources/`、モデル本体は含めません。
