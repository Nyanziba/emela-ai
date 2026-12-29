# Emela の仕様と実装を Lean で確かめる

公式 [emela-lang/spec](https://github.com/emela-lang/spec) と [emela-lang/emela](https://github.com/emela-lang/emela) の各 `main` を、別々のコミットで固定する。仕様の節から実装の行と定理へ、実装ファイルから仕様と定理へたどれる。対象はコンパイラ本体、同梱ライブラリ、ドライバ、開発ツール。仕様全体とコンパイラ全体の検証を目指して、性質ごとに証明を増やしていく。

**[検索画面を開く](docs/index.html)　[Markdown の対応表](docs/PAIRS.md)　[見つかった差と反例](docs/FINDINGS.md)　[次の証明](docs/ROADMAP.md)**

検索画面は `docs/index.html` をローカルで開くだけで使える。節名、ファイル名、定理名を入力し、定理名を選ぶと命題と証明が開く。参照している定理から別の証明を開いたり、抽出した定義をその場で読んだりできる。定理へのリンクは `docs/index.html#theorem/Emela.Search.safe_iff` の形式で共有できる。`Emela.Search.safe_iff` は挿入位置の境界、`Emela.SearchLimit.safe_iff` は最初の一致を探すときの境界、`loop_correct` は末尾呼出し、`stable_sort` は安定ソートの例。`TextExpr.array_match` で添字式の文字列から配列の分岐までの証明を、`order_sensitive` で型推論の取り消しに関する反例を開ける。「診断番号」では番号、Rust の登録名や日本語の例を検索できる。たとえば `docs/index.html#diagnostic/E2308` に依存先重複の例と検査手順へのリンクがある。GitHub 上で読むときは Markdown 版を使う。

| 何を調べたいか | 入口 |
|---|---|
| 独立した修正候補の差分 | [型推論](candidates/integer-rollback.diff) · [配列](candidates/array-midpoint.diff) |
| 固定した2つのリビジョン | [sources.json](sources.json) |
| 公式索引の全節と未着手の範囲 | [SPEC.md](docs/SPEC.md) |
| 診断番号ごとの公式の行、実装の登録名、関連する例 | [DIAGNOSTICS.md](docs/DIAGNOSTICS.md) |
| 全クレートと実装ファイルごとの対応 | [COMPILER.md](docs/COMPILER.md) |
| テスト、メタデータも含む `crates/` の全追跡ファイル | [files.tsv](docs/files.tsv) |
| 仕様の節、実装位置、定理の機械可読データ | [catalog.json](docs/catalog.json) |
| Lean がたどった定理間の参照と抽出定義 | [DEPENDENCIES.md](docs/DEPENDENCIES.md) · [dependencies.json](docs/dependencies.json) |
| 検証対象の定理名と上流の内容の指紋 | [theorems.txt](docs/theorems.txt) · [inputs.json](docs/inputs.json) |

## 検証する

このディレクトリで実行する。Python 3.9 以降の標準ライブラリ、Git、`lean-toolchain` に指定した Lean 4.37.0 と Lake を使う。Mathlib などの追加パッケージは不要。`elan` を使う場合は最初の実行でツールチェーンを取得できる。

```sh
./check --proofs-only
./check
./check --full --main --export
```

| コマンド | 確認すること |
|---|---|
| `./check --proofs-only` | Lean、登録簿、定理の依存関係を検査。ツールチェーンが手元にあればオフラインで動く。上流のソースとの一致は確認しない |
| `./check` | 2つの固定版を `.sources/` に用意し、コミット、作業ツリー、仕様ミラー、抽出した定義、対応表の鮮度を確認した上で Lean を検査 |
| `./check --main` | 上に加えて、両方の公式 `main` の先端が固定値と同じか問い合わせる |
| `./check --full` | 固定したコンパイラのビルド、公式索引との照合、Rust 断片の実行、診断、JS・Wasm・ネイティブでの差分テスト、検査が誤りを見逃さないかのテストを追加 |
| `./check --export` | 登録定理と依存宣言を `leanexport` で書き出し、`leanchecker-paranoid` と `lean4lean` に通してから `dist/emela-proofs.ndjson.gz` に保存 |
| `./check --bundle` | `--full --main --export` を実行し、終了時にも両方の先端と作業中のファイルを確かめて `dist/emela-lean.zip` を作る |
| `./check --bundle-pinned` | 検討済みの固定コミットで同じ検査と配布物作成を行う。現在の先端との一致は主張しない |
| `./check --check-files` | 保存した検査記録を使って入力・証明ファイルのハッシュと集計を照合。Lean の再実行は省く |
| `./check --replay` | 展開した配布版で内容のハッシュと定理名を照合し、収録済みの証明を2つの検査器で再検査。上流への問い合わせも Emela のビルドも行わない |
| `./check --preview-main` | 最新の2つの先端で独立した作業コピーを `.scratch/preview-*/` に作り、影響を `REVIEW.md` にまとめ、再生成と Lean 検査を試す |
| `./check --render` | 今いるコピーで抽出定義と登録簿・対応表を更新し、Lean 検査を実行。固定コミット自体は変えない |

`--full` には Rust/Cargo、Node.js、WASI P3 対応の Wasmtime、C ツールチェーンが必要。確認した環境は macOS arm64、Rust 1.95、Node.js 24、Wasmtime 52、Apple clang 21。初回は Cargo の依存も取得する。`--full` は別の一時コピーにも2件の差分を適用して比較用にビルドし、両方で `emela-types` のテストを実行する。そのためコンパイラ2組のビルドに必要なディスク容量と時間がかかる。候補の差分は `.sources/` や手元の開発リポジトリに適用しない。`--export` の追加ツールは `lake env` から呼び出す。書き出したファイルには証明の依存宣言も入る。出力中の定理宣言を読み、登録した全定理が含まれることも確認する。

### 検証した版を渡すとき

`./check --bundle` を使う。ZIP には Lean ソース、対応表、検査用のコードと入力、固定コミット、圧縮した証明、`dist/VERIFICATION.json` が入る。この JSON に検査時のツールの版、対象件数、既知の反例、同梱ファイルの SHA-256 を記録する。ハッシュは手元での混在や書き換わりを検出するためのもの。配布元の認証には別途信頼できる経路が要る。作業中のリポジトリ、上流の複製、ビルド結果やツールチェーンは入らない。

```sh
unzip emela-lean.zip
cd emela-lean
./check --replay
./check --proofs-only
```

`--replay` は保存済みの証明を読み、`--proofs-only` はソースからビルドする。どちらも固定版のツールチェーンが必要。配布後にソースを編集して検査する場合は `./check` を使う。別の `--export` で証明を上書きした場合も、配布版の記録を作り直すには改めて `--bundle` を実行する。

**合格の意味**　登録した定理が Lean で成立し、選んだコマンドの照合が通ったことを表す。既知の反例を再現する定理も検査に含める。`--full` はその挙動を回帰テストとして確認する。依存先重複の `E2308`、定数を含む束縛の `E3108` とその位置、非公開の未網羅例、[共有がある値と NaN の自己比較](docs/PAIRS.md#shared-self)、[escape の末尾呼出し](docs/PAIRS.md#escape-tail)、[W3003 と自動修正](docs/PAIRS.md#public-signature)、[解放中の一時停止](docs/PAIRS.md#release-suspension) と [スケジューラ関数の選択](docs/PAIRS.md#release-roots)、[効果解析の再利用](docs/PAIRS.md#pipeline-cache)、Map・Set の短絡評価、型照合の失敗後に残る整数制約、二分探索の長さの制約、`UInt8` の全256値を列挙しても `E3102` が出る例、`unsigned-int`、ガード、丸括弧の移行時期の差を確認した。公式索引の実行時は原文で `E4108` が出た場合に限り、一時コピーの `with Process` に `()` を補う。[詳細と再現条件](docs/FINDINGS.md)を参照。

## 証明をどう読むか

- **抽出**　[tools/extract.py](tools/extract.py) と [tools/emitters.py](tools/emitters.py) が、対応している構文から表、数値、判定式、分岐の一部を [Emela/Extracted.lean](Emela/Extracted.lean) に変換する。区間と配列の規則は [tools/intervals.py](tools/intervals.py) から [Emela/RangeRules.lean](Emela/RangeRules.lean) に、パターンと機能の規則は [tools/checker.py](tools/checker.py) から [Emela/Checker.lean](Emela/Checker.lean) に移す。整数表記には [tools/digits.py](tools/digits.py) と [Emela/DigitRules.lean](Emela/DigitRules.lean)、型推論の整数制約には [tools/inference.py](tools/inference.py) と [Emela/InferenceRules.lean](Emela/InferenceRules.lean) を使う。式の字句分類は [tools/rawlex.py](tools/rawlex.py) と [Emela/SourceRules.lean](Emela/SourceRules.lean)、改行の継続判定は [tools/layout.py](tools/layout.py) と [Emela/LayoutRules.lean](Emela/LayoutRules.lean)、検査付き加減算は [tools/checked.py](tools/checked.py) と [Emela/CheckedRules.lean](Emela/CheckedRules.lean) にある。パターンに合わない変更は再検討する。抽出器と、抽出した演算を Lean でどう解釈したかは確認が必要。
- **モデル**　実装を読み、対象を限定して Lean で規則を書いた。定理の前提、観測できる値、対象外の処理は各項にある。**抽出＋モデル** は抽出した定義をこのモデルで使用する。
- **反例**　前提を満たす入力でも意図した性質が成り立たないことを示す。**修正候補** は別の定義についての証明。公式のコードは変更しない。
- **版による差**　仕様の記述、提案が予定する移行時期、開発中のコンパイラの挙動を照合する。パッケージ版だけでは採用している言語版を決められない。
- **実行テスト**　対応表の「実装との照合」に [tools/evidence.py](tools/evidence.py) の登録例と検査位置がある。実際のプログラムで結果や診断を比較する。対象の入力、環境、テストで観測した値に限定される。
- **未着手**　その節・ファイルを直接参照する登録定理がない。対応があっても、その節の全要件やファイル全体の証明が済んだことにはならない。

例えば [二項演算の構文解析](docs/PAIRS.md#pratt) は、演算子と項が交互に現れる入力で木が一意になる条件を扱う。[算術式の処理](docs/PAIRS.md#pipeline) ではそのうち符号付き整数の式について、読出しの順序、値、演算の失敗が後段でも一致することを示した。どちらも Lean 上で扱う木の範囲を限定している。実際のパーサで比較した演算子列と、3ターゲットで結果を照合した式は、それぞれの項からたどれる。

[改行の継続判定](docs/PAIRS.md#continuation) では、括弧内、コメントを挟む場合、エラー集合をまたぐ場合の判定を調べる。[先読み位置の再利用](docs/PAIRS.md#continuation-cache) は、末尾の空スライスを含む位置の範囲と、毎回探し直す手順との一致を示す。実際の字句解析器と7,580例を照合する。

[実験機能の表](docs/PAIRS.md#markup-stage) に追加された `markup` を、この版のコンパイラは未登録の名前として扱う。設定とフラグに対する W2304、および E1501〜E1503 の登録状況を確認した。

[二分探索](docs/PAIRS.md#search-limit) は、全入力で正しい長さの上限が `lower_bound` で 1,073,741,824、`binary_search` で 1,073,741,825 になる。整列済みで比較と等値判定が整合する場合の結果。未整列でも、同じ添字の比較結果が決まるときは [3ターゲットの算術モデル](docs/PAIRS.md#search-targets) で対数回以内に同じ位置に到達する。[反例の条件と境界例](docs/FINDINGS.md) も参照。

[検査付き加減算](docs/PAIRS.md#checked-arithmetic) は整数5型の型に収まるすべての引数を扱い、3ターゲットであふれるときだけ `None` が返ることを証明した。`UInt8` の全組合せとほかの4型の境界例は `Some` の値まで実行して照合する。[中央位置の計算](docs/PAIRS.md#checked-index) では、この判定から二分探索で和が表現可能になる条件も導ける。

[整数リテラル](docs/PAIRS.md#numerals) では候補となる1個のトークンの文字列から型の範囲判定までを扱う。[配列の添字](docs/PAIRS.md#index-expression) では、これを二項演算列の解析、定数畳み込み、区間解析、`Array.get` の結果による分岐につないだ。演算子は字句解析済みで、他の読出しはホストが値か失敗を提供する。

[文字列からの検証](docs/PAIRS.md#text-expression) では、その前提のうち演算子と項の切り分けも扱う。対象は `Array.get` の第2引数のうち、整数リテラル、`x`、`y`、5種類の算術演算子、空白や行コメント、改行からなる式。式内の括弧や単項演算子は扱わない。[字句の切り分け](docs/PAIRS.md#source) から元のテキストとUTF-8の境界を復元できる。`--full` では字句解析器と16,230例を照合する。このうち125式は変数に3通りの値を与え、同じ文字列を実際にコンパイルして結果を比較する。

[診断番号](docs/PAIRS.md#diagnostic-codes) は、[仕様と実装の読取り](tools/diagnostic_codes.py) と [抽出した表](Emela/DiagnosticRules.lean) を使う。仕様の付録Aと2つの公開コード表の差を証明し、[Pomeの依存先が重複する場合](docs/PAIRS.md#manifest-code) は、実際のコマンドの結果も検査する。

[診断の位置](docs/PAIRS.md#diagnostic-location) と [LSPの列番号](docs/PAIRS.md#editor-position) では、同じ文字境界から、コンパイラのJSONに返すコードポイント数とエディタのUTF-16単位を計算する。行索引がLFの個数と行頭を正しく返すと仮定し、[tools/positions.py](tools/positions.py) が抽出した [変換規則](Emela/PositionRules.lean) と手書きの `line-index` のモデルを使う。`emela compiler check` と `emela lsp` に実際のソースも渡し、絵文字・結合文字やCRLFを含む診断範囲と定義への移動を照合する。

[配列参照の最適化](docs/PAIRS.md#eliminate) は `Array.get` と2分岐の融合、および条件がそろった場合の範囲検査の削除を扱う。後者の `bounds` は固定版では既定で無効。`--full` では Rust の公開関数を使って区間・反復回数・パターンの判定を比較し、公式 `emela-core` の範囲解析・配列融合・境界判定のテストも実行する。

`lake build` の後、`leanchecker` が宣言を再検査する。[Audit.lean](Audit.lean) は `Emela` モジュール内の非公開・生成定理を含めて依存公理をたどり、`propext`、`Classical.choice`、`Quot.sound` だけを許す。`sorryAx`、独自公理、未登録名への壊れた参照は検査で止まる。`docs/theorems.txt` は明示的な定理を数える。Lean の自動生成定理は件数に含めない。カーネルの検査で保証されるのは形式化した命題。Rust 全体の意味論、全バックエンドの変換、OS、メモリ管理、並行性全体との対応は未完了。

## 上流が変わったら

1. `./check --main` で差を検出する。以前の再現には `./check` を使う。
2. `./check --preview-main` が表示した作業コピーで `REVIEW.md` を読む。子見出しを含む節本文、実装ファイル、テストなどのハッシュが変わった箇所を確認する。[依存関係](docs/DEPENDENCIES.md) は Lean が型と証明に利用した宣言をたどり、直接のリンクに加えて、関連する定理を参照する組も挙げる。Rust の呼出し関係や前提の変化、同じ定義を共有するだけの組は別途調べる。提案やツールなど節外の追跡ファイルの差分も `REVIEW.md` に載る。
3. 仕様ミラーが一致しないときは差を確認する。抽出で止まったときは式と分岐の変更を読み、定義と定理、対象範囲を見直す。抽出結果は直接編集しない。
4. 作業コピーで `./check --render`、`./check --full --main --export` を実行する。差をレビューしてから、新しい固定版と検証済みのプロジェクトを一緒に採用する。既存の作業ツリーと旧版の `.sources/` はそのまま残せる。

新しい定理は `Emela/名前.lean` の `namespace Emela.名前` に `theorem` で書く。[tools/pairs.py](tools/pairs.py) に、重複しないキー、安定した節名、ファイル内で一意に見つかる文字列、定理名、保証範囲を登録する。`*` は一つの主張だけを扱うモジュールに使う。異なる前提や反例が混じるときは定理を明示して分ける。[tests](tests) に実装側の観測例や変更を検出するテストを追加し、[tools/evidence.py](tools/evidence.py) にテスト名と観測範囲を登録してから `./check --render` を実行する。

`Emela/Line.lean` は既存の独立プロジェクト `emela-concurrency-lean` の同名ファイルを再利用した。ここでの再検証に元のディレクトリは不要。Emela の実装から抽出した箇所やテスト用に利用した断片については [上流のライセンス](docs/EMELA-LICENSE.txt) を同梱した。
