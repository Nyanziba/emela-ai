# 自分の Pome から同じ情報を返す

## 1　既存の公開 API を探す

```sh
./api --pome ./templates/bounds Bounds
./api --pome ./templates/bounds Bounds.contains --brief
./api --pome ./templates/bounds 範囲内 --test
./api --pome ./templates/bounds Bounds.contains --run
./api --pome ./templates/bounds Bounds.contains --proof --json
```

`--pome` は同梱 2 件の代わりに使うローカル Pome を指定します。複数なら繰り返します。`--std` は標準 API だけを検索します。同名のパッケージまたはルートモジュールがある場合は 1 件に絞ります。標準 API の手書き補足は [tools/std.json](../tools/std.json) です。

入力は `Pome.toml` と `src/` を持ち、`emela doc --format md` が成功するライブラリです。名前、型、ドキュメントはコンパイラの出力から取得します。実行エントリの `Main` は対象外です。`[pome].module` があればそれを使い、なければ末尾の `/vN` を除いてパッケージ名の最後の部分から推定します。`src/lib.emel` はルートモジュール、`src/deep/read_one.emel` は `Deep.ReadOne` として検索できます。[Emela のモジュール規則](https://github.com/emela-lang/spec/blob/47c373e26e09dc0f3d816dd233759e9ce6121cd5/spec/language/04-modules.md#L191-L201) を確認してください。

検索だけなら `cards.json` も Lean も不要です。標準 API と同梱 Pome の生成ドキュメントは `target/` にキャッシュし、コンパイラとソースで区別します。`--refresh` で再生成できます。外部 Pome はローカルの置換先も変わりうるため毎回生成します。

## 2　短い説明と例を付ける

初めて導入する Pome では、次の操作で公開関数ごとの空のカードを作れます。既存のファイルは上書きしません。テンプレートには既にカードがあります。

```sh
./api init --pome ../my-library
```

カードのキーはコンパイラが公開する完全修飾名です。最初は `tags` と `note` だけでも使えます。次は [Data の実例](../data/cards.json) を短くしたものです。

```json
{
  "Data.chunks": {
    "tags": ["分割", "itertools.batched", "views::chunk"],
    "note": "正の幅で分割。最後の端数を残す。",
    "using": ["InvalidSize"],
    "example": "Data.chunks([1, 2, 3], 2) == [[1, 2], [3]]",
    "failure": ["Data.chunks([1], 0)", "InvalidSize(0)"]
  }
}
```

| キー | 内容 |
|---|---|
| `tags`、`note` | 検索用の別名と、呼び出す前に必要な条件・結果の短い説明 |
| `call` | 呼び出し方の短いヒント（`--brief` や JSON 出力に表示。型推論で型引数を省く書き方など） |
| `using` | 同じモジュールから追加 import するエラーやデータコンストラクタの名前 |
| `extra` | ほかの import 先。例は `["Std.Array", "Std.Map"]` |
| `example` | 成功時の真偽式。`assert` はツールが付加 |
| `failure` | 失敗する式と `escape` で照合するエラーパターンの 2 要素 |
| `edge` | 別の境界例を検査する真偽式。全域関数や空入力にも利用できる |
| `proofs` | 検証用の Lean 名前空間を除いた定理名の配列 |
| `sections`、`scope` | 関連する仕様の節 ID と、モデル化した範囲・前提 |
| `test_helper` | テスト時補助関数を示す真偽値。`proofs` と併用不可。同梱 Pome では `data/` の `Data.Contract.*` のみ許可 |

`failure` と `edge` には `example` が必要です。`proofs` を指定するときは `sections`、`scope`、`note`、`example` も必要です。`test_helper` は `proofs` と併用できず、同梱 Pome では `data/` の `Data.Contract.*` 以外で指定すると検証エラーになります。重複キー、消えた公開名、壊れた型の項目はエラーになります。

```sh
./api --pome ../my-library MyLibrary.name --test | ./api --pome ../my-library check -
./api --pome ../my-library MyLibrary.name --run
./check --pome ../my-library --quick
```

型検査は `check -`、カードごとの JS 実行は `--run` です。`./check` は利用側の Pome に例を分けて生成し、標準のカード例も一緒に検査します。`--quick` は Lean を実行せず、照合済みの表示も更新しません。

一時的な利用側 Pome には指定したライブラリを `[replace]` で登録します。ローカルの依存だけで解決できる構成を想定しています。外部パッケージをさらに取得する構成や独自の置換規則が必要なときは、既に解決済みのアプリで `./api check アプリのパス` を使えます。カードや検証用プログラムが信頼できることを確認してからテストを実行してください。

## 3　Lean の定理を結び付ける

最小の完成例は [templates/bounds](../templates/bounds/README.md) です。`Bounds.contains` の同じ契約を [Emela](../templates/bounds/src/lib.emel) と [Lean](../templates/bounds/verification/BoundsProof.lean) で記述しています。まずコピーで試すと、同梱版の結果を保ったまま変更できます。

```sh
mkdir -p target
cp -R templates/bounds target/my-bounds
./check --pome target/my-bounds --target js --record
./api --pome target/my-bounds Bounds.contains --proof
```

`verification/` の中には次を用意します。

| ファイル | 役割 |
|---|---|
| `contract.json` | `module` は 1 つの Lean モジュール名兼名前空間。`spec` は固定する仕様のコミット 40 桁。`cases` はルートを除く各関数名と想定件数 |
| `lean-toolchain`、`lakefile.toml`、`lake-manifest.json` | Lake がビルドできる Lean ライブラリ。マニフェストは初回作成可能 |
| `BoundsProof.lean` など | モデル・定理。監査対象は指定したモジュールとその配下。カードの定理は `namespace BoundsProof` の直下に置く |
| [Cases.lean](../templates/bounds/verification/Cases.lean) | `lake env lean --run Cases.lean` でモデルの入出力を 1 行 1 件出力 |
| [runner](../templates/bounds/verification/runner/src/main.emel) | 親 Pome を `[replace]` で参照する利用側。Emela で独立に同じ入力群を作り、同形式で実行結果を出力 |
| `bridge.py` | 任意。`contract.json` に `"bridge": true` と書くと、検証時に Pome を作業ディレクトリとして Python で起動。抽出結果が古い場合は異常終了する |

照合行は `contains 3 2<TAB>True` の形式で、`<TAB>` は実際のタブ 1 文字です。最初の単語を `cases` のキーに合わせます。キー全体は一意で、改行やタブを含むデータは JSON などでエスケープします。行の順序は不問です。件数、キーの集合、各結果を比較し、重複、欠落、余計な入力、値の違いを検出します。`proofs` を指定したカードの集合と `cases` のキーの集合も照合します。

## 4　変更を反映する

1. 公開ソース、カード、Lean の命題、モデルの前提、比較入力をレビューします。特に空入力、境界ちょうど、境界の両隣、同じ型の引数の取り違えを含めます。
2. 同梱の Data と Grid は、それぞれの Pome から `python3 verification/bridge.py` で抽出の差分を確認します。変更を確認して再生成する場合だけ `--write` を付けます。
3. `Pome.toml`、`Pome.lock` または `src/*.emel` 以下を変更したら `./api bind --pome 対象` で確認済みのソースのハッシュを更新します。これだけでは照合済みになりません。
4. `./check --pome 対象 --fresh --record` が成功したら `./api --pome 対象 関数名 --proof` で確認します。同梱の 2 件は `./check --fresh --mutations --record` で意図的な誤りの検出も確認できます。
5. 複数のコンパイラを使う場合は `EMELA` を変えて同じ手順で検証します。記録はコンパイラのバージョン文字列と対象別に保持します。

`sources.json` はソースの結び付け、`results.json` は手元の照合記録です。実装、カード、検証コード、検査対象のツール類が変わると以前の記録は使われません。変更前に作った実行バイナリの真正性、同じ版名でのコンパイラの差、外部依存や手動で改変した照合記録までは検知しません。信頼の起点を更新するときは自分の環境で再実行してください。

## 5　同梱の証明、対応表、実測ページの更新

公式の版を更新するときは [版ごとの手順](UPDATES.md) から始めます。`./update --verify main` はコンパイラの検証からライブラリ、利用例、回答評価まで実行します。個別の検査を行う場合は次のコマンドも使えます。

新規 Pome 単体の `--pome` の利用には、この節の操作は不要です。以下は配布する Data、Grid と [両方を使う例](../examples/README.md) を対象とします。利用例のソースが変わったときは、確認後に `./api bind --pome examples` を実行します。Data と Grid の検証入力が変わると、利用例も再検査が必要になります。

```sh
./check --fresh --mutations --record
./check --pome templates/bounds --record
./certificate --write
./certificate
./tools/run tools/proofdocs.py --spec /path/to/spec --main
./evaluate --reference --suite updates
```

- `--fresh` は依存する Lean 宣言も再検査します。`--mutations` は使い捨てのコピーで入力と期待値の差が実際に出るかを調べます。ソース、参照する仕様、比較対象や監査する定理の一覧を更新したら、新しいコンパイラの版名も確認します。
- `./certificate --write` は [記録した定理名](../certificates/manifest.json) と実際にビルドした宣言を照合し、Lean の `leanexport` で依存する宣言ごと書き出します。`leanchecker-paranoid --from-export` が受理したものを圧縮します。`./certificate` は同じツールチェーンと保存済みの証明を使い、ハッシュ、定理名、許可された公理、カーネルの受理を確認します。許可するのは `propext`、`Quot.sound`、`Classical.choice` です。利用する Lean は `lean-toolchain` に合わせます。
- `proofdocs.py` の `--main` と `--spec` は省略できます。固定した main の版で少なくとも 1 回は全対象の照合が必要です。新しい main に合わせるときは、まず [更新範囲](UPSTREAM.md) を精査します。
- AI への短い用例と非公開例を増やす場合は [更新版の課題](../bench/updates/README.md) に沿って参考解答を先に検査します。`--measure` で測定したログは、測定後のコンパイラ、ソース、入力文と結び付きます。以前の測定はその条件のまま残してください。

## 6　配布物とレビュー用のソース

現在の更新コマンドは Git で取得したリポジトリと同梱の `emela-lean/` を使います。検証用 PR では `./update --check` と `./update --progress` で履歴と差分を確認します。

過去の実測画面と ZIP を再生成する場合は [公開済み v0.1.0 の手順](https://github.com/Nyanziba/emela-ai/blob/v0.1.0/docs/AUTHORING.md) をそのタグの作業場所で使ってください。`tools/scoreboard.py` は当時のソースと測定条件を検査し、`tools/package.py` は `dist/emela-ai-0.1.0.zip` に書き出します。今回の更新によって既存のリリースが置き換わることはありません。
