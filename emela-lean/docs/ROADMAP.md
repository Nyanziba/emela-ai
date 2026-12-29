# 仕様全体とコンパイラ全体に向けた検証順

[検証手順](../README.md) · [全節](SPEC.md) · [全クレート](COMPILER.md) · [証明と反例](PAIRS.md)

## 進め方

最初に、固定した版で観測できる動作と、再現できた差を記録した。一つの主張を、仕様で求める性質、実装の位置、Lean の命題、成立に必要な前提に分ける。次に同じ入力を実装にも与えられる場合は、成否や値、エラー、効果の順番を比較する。最後に、別々の定理の間で入力と出力の型、前提、観測がそろう部分をつなぐ。

次の優先順は、既に証明した性質の前提を減らし、ソースから実行結果までに残る空白を埋めることを基準にした。索引の「未着手」は直接の対応を持たない節・ファイル。大きい節は要件が混在するので、節名を消し込むだけで完了にしない。

| 順 | 起点 | 既にある根拠 | 次に確かめること |
|---|---|---|---|
| 1 | `[api.std.array]`、`[target.number]`、`[diag.list]` | [既知の反例](FINDINGS.md)、[診断番号](PAIRS.md#diagnostic-codes)、[公開関数の注釈](PAIRS.md#public-signature)、[実験機能と版](PAIRS.md#unsigned-stage) | 上流の修正時に、旧版の反例と新版の性質を版ごとに残す。配列の実装上の長さ制約と、対象の言語版を明示する |
| 2 | `[lex.source]`、`[grammar.expr]`、`[fn.operator]` | [文字列の切り分け](PAIRS.md#source)、[字句表](PAIRS.md#keywords)、[改行](PAIRS.md#continuation)、[整数表記](PAIRS.md#numerals)、[優先順位](PAIRS.md#precedence) | [二項演算列の一意性](PAIRS.md#pratt) と [文字列から添字式まで](PAIRS.md#text-expression) を括弧や単項演算子、構文エラーの回復へ拡張する |
| 3 | `[module.resolution]`、`[type.judgment]`、`[type.rules]`、`[trait.call]` | [名前の区別](PAIRS.md#names)、[型変数の結合と取り消し](PAIRS.md#integer-constraints)、[エラーと効果](PAIRS.md#rows)、[ガード](PAIRS.md#match-guards)、[束縛と定数](PAIRS.md#binding-const)、[不透明型の例](PAIRS.md#hidden-examples)、[有限列挙型の組](PAIRS.md#match-matrix)、[リスト](PAIRS.md#match-lists)、[リテラル](PAIRS.md#match-literals) | 入れ子のパターンと具体的な未被覆値へ広げる。構文木の束縛と型付き IR の対応を定義し、置換、分岐の型保存と型引数を検証する |
| 4 | `[fn.loop]`、`[dyn.order]`、`[dyn.memory]` | [定数畳み込み](PAIRS.md#constant-folding)、[末尾呼出し](PAIRS.md#tail)、[escape の枝](PAIRS.md#escape-tail)、[効果解析の再利用](PAIRS.md#pipeline-cache)、[短絡評価](PAIRS.md#bool-lowering)、[区間解析](PAIRS.md#intervals)、[反復回数](PAIRS.md#iterations)、[配列の最適化](PAIRS.md#eliminate) | [算術式の一貫性](PAIRS.md#pipeline) と [添字処理の接続](PAIRS.md#index-expression) を起点に実際の中間表現からの変換を拡張する。呼出し、束縛の置換、共有、所有権、効果のある式に対する各最適化の前後をつなぐ |
| 5 | `[effect.with]`、`[task.group]`、`[task.interrupt]`、`[dyn.suspend]` | [解放順](PAIRS.md#unwind)、[一時停止の判定](PAIRS.md#release-suspension)、[初期化が止まる位置](PAIRS.md#release-roots)、[Queue](PAIRS.md#queue)、[Semaphore](PAIRS.md#semaphore) | ハンドラの依存順、待機者、競合、割り込みとキャンセルを状態遷移に含める。安全性と進行性を分け、後者の公平性の仮定を明示する |
| 6 | `[api.list]`、`[api.string]`、`[api.std]` | [List](PAIRS.md#lists)、[安定ソート](PAIRS.md#stable-sort)、[Map・Set の短絡](PAIRS.md#ordered-predicates)、[二分探索の境界](PAIRS.md#search-limit) と [停止・各ターゲットの一致](PAIRS.md#search-targets) | 各 API について正常値、領域外、停止条件、時間と空間の保証を分ける。文字列の位置表現、外部入力、時計やファイルの仮定を含める |
| 7 | `[target]`、`[ext.boundary]`、`[dyn.error]` | [共有のある自己比較](PAIRS.md#shared-self)、[配列の境界判定](PAIRS.md#array-bounds)、[検査付き加減算](PAIRS.md#checked-arithmetic)、[終了結果](PAIRS.md#main)、[NaN と自己比較](PAIRS.md#structural-self) | JS、Wasm、C の値表現、制御フロー、実行時のエラーを同じ観測へ写す。外部関数とホストが守る契約を明文化する |
| 8 | `[cmd]`、`[fmt]`、`[lsp]`、`[pome.lock]` | [ターゲット](PAIRS.md#targets)、[整形](PAIRS.md#format)、[編集中の文書](PAIRS.md#buffers)、[診断の位置](PAIRS.md#diagnostic-location)、[UTF-16列](PAIRS.md#editor-position)、[依存の重複](PAIRS.md#manifest-overlap)、[版選択](PAIRS.md#versions) | 診断対象の選択、編集操作、整形の冪等性、版文字列の比較と依存情報の読出し失敗を扱う。単独ファイルとワークスペースの差を検証する |

## 全体の主張に必要なもの

- 仕様の全節から拘束力のある要件、参考情報、未決事項、変更履歴、実装依存の選択を区別する。条件付き・実験機能には対象版と有効化条件を付ける。
- 実装側はクレート単位の一覧から、言語機能が通る関数、IR 変換、組込み関数、生成コード、ランタイムを追跡する。付随するテストは [files.tsv](files.tsv) にも含まれる。
- 結果の等しさに加えて、欠陥、失敗、途中までに観測した効果、終了・非終了、資源制限をどこまで扱うかを定義する。仮定を満たさない入力の扱いも記録する。
- 抽出器そのものの正しさ、手書きの翻訳と実装の対応、外部ツールの意味論に残る仮定を縮める。実行例の一致を任意入力の定理に置き換えるには追加の証明が要る。
- 上流を更新した都度、直接の対応に加えて共通の定義・呼出し元・依存する規則を見直す。変更後の証明と実行結果がそろった時点で、新しい版に対する記録を作る。
