# 固定した版で見つかった差

[対応表](PAIRS.md) · [検証手順](../README.md) · [検索画面](index.html)

以下は [spec の 6242b6c](https://github.com/emela-lang/spec/tree/6242b6cafc397cc1192b4ceb1358adcc04acf474) と [emela の 85a1898](https://github.com/emela-lang/emela/tree/85a1898f2164b74ef728de9f913a87dc31f4afbf) についての結果。両リポジトリの内容は変更していない。

## 整列済み配列の二分探索

[配列 API の記述](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L428-L433) には、全要素が検索値より小さい場合は配列の長さを返すという条件と、中央位置を `(low + high) / 2` で求める手順がある。[実装](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L222-L247) も同じ式を使う。[整数演算の規則](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11-L20) どおりに `Int` の加算を32ビットで折り返すと、両方の条件を満たせない長さがある。

### 挿入位置の境界

[`Emela.Search.safe_iff`](../Emela/Search.lean) は、長さを非負の `Int` に限定し、配列の比較結果が一つの境界で切り替わるとき、あらゆる境界で正しく答えられる長さがちょうど **0 から 1,073,741,824 まで** であることを示す。各探索は最大31回の比較で結果に到達するという命題を使った。範囲外の参照は `None` になり、実装と同じく上端を動かす。

- `low < high ≤ 2^30` なら、`low + high ≤ 2^31 − 1`。有効な中央位置を計算でき、探索区間は縮む。
- `2^30 < n ≤ 2^31 − 1` の各長さに対し、全要素を0にして1を探す。加算が収まっている間に下端は `n` まで届かず、やがて負の中央位置が生じる。探索は未完了のまま止まることもなく、`n` より小さい位置を返す。[反例の族](PAIRS.md#midpoint)

たとえば長さが15億なら、最初の比較で `low = 750000001` になる。次の和 `2250000001` は `−2044967295` に折り返し、0に向かう除算で `mid = −1022483647` になる。範囲外の参照により `high` が負になり、`750000001` を返す。

| 全要素が0の仮想配列の長さ | 現行式で1を挿入する位置 | 修正候補 |
|---:|---:|---:|
| 1,073,741,823 | 1,073,741,823 | 1,073,741,823 |
| 1,073,741,824 | 1,073,741,824 | 1,073,741,824 |
| 1,073,741,825 | 1,073,741,824 | 1,073,741,825 |
| 1,073,741,826 | 1,073,741,823 | 1,073,741,826 |
| 1,500,000,000 | 750,000,001 | 1,500,000,000 |
| 2,147,483,647 | 1,073,741,824 | 2,147,483,647 |

### 存在する値の見落とし

`binary_search` で、すべての整列済み入力に対して正しい結果を保証できる長さの上限は **1,073,741,825**。`lower_bound` より1つ大きい。

同じ長さで全要素が検索値より小さい場合の戻り値を `b`、調べたい配列で正しい挿入位置を `c` とする。[`clamp`](../Emela/SearchLimit.lean) は、現行式が必ず `min(c, b)` を返すことを示す。`binary_search` はその位置で等しいかを確かめる。値が存在しなければ答えは常に `None`。存在するとき、最初の一致位置が `b` を超えた場合に限って見落とす。重複があっても同じ結論になる。

- 長さ 1,073,741,825 では `b = 1,073,741,824`。全要素が小さい場合は挿入位置を誤るが、存在する要素の添字はすべて `b` 以下になる。
- 長さ 1,073,741,826 では `b = 1,073,741,823`。最後だけが検索値なら、添字 1,073,741,825 の要素を見落とす。
- これ以降 `Int` の最大値まで、すべての長さで `b ≤ 1,073,741,824 < n − 1`。[`missed_family` と `safe_iff`](PAIRS.md#search-limit) は、どの長さでも最後だけにある値を見落とすことと、保証が成立する範囲を証明する。

長さ15億で、先頭から1,499,999,999個が0、最後だけが1のとき、`binary_search` で1を探すと、現行式は `None` を返す。正解は `Some(1499999999)`。[`missed_last`](../Emela/BinarySearch.lean) は、入力の整列、最後が最初の一致であること、不在という答えが誤りであること、両方の式での戻り値を証明する。

### 未整列の場合と計算量

[`Emela.SearchRun.logarithmic`](../Emela/SearchRun.lean) は、同じ添字で比較結果が決まるなら、未整列でも探索部分の比較が空配列で0回、それ以外で最大 `⌊log₂ n⌋ + 1` 回になることを示す。ここで数えるのは比較回数の上限。`binary_search` は終了後に最大1回の等値判定を加える。

[ターゲットとの対応](PAIRS.md#search-targets) では、各反復に現れる32ビットの加算、除算、添字の増分を、抽出した命令選択と各演算のモデルで計算した。JS、Wasm、ネイティブで同じ位置に到達する。各ターゲットから抽出した配列の範囲判定も使っている。範囲内で正しい要素を読めることと、比較結果が添字ごとに同じになることを仮定する。未整列の場合は、返った位置が挿入に適することや、存在する要素が見つかることは保証しない。

### 修正候補と確認範囲

`low + (high - low) / 2` を [別の定義](PAIRS.md#alternative) として検証した。`0 ≤ low < high ≤ 2147483647` では差も最終的な和も範囲内に収まる。無限精度で計算した中央位置と一致するため、負でない `Int` の全域で正しい挿入位置を返す。比較結果が検索値に対して単調で、等値判定がその比較と整合すれば、[最初の一致または不在](PAIRS.md#binary-alternative) も正しい。公式仕様の手順と同梱ライブラリの式を合わせて検討する必要がある。

`./check --full` では [整数の長さと添字から要素を返すテスト](../tools/targets.py) を組み立てる。`lower_bound`、`bisect`、`binary_search` の本体を読み、配列の型、長さの取得と要素の参照を仮想列用に置き換える。長さは14種類、整列済み160例と未整列23例を含む。これを現行式と修正候補でコンパイルし、JS、Wasm、ネイティブで [Lean の予測](../tests/SearchOracle.lean) および上記の結果を照合する。実際に巨大な配列を確保できるか、実メモリを使った各ターゲットの上限はいずれも未確認。

## 引数のないレイヤーを開く丸括弧

公式の [索引ツール](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/tools/spec/src/main.emel#L52-L58) はハンドラを個別に指定している。別途、丸括弧を省いた最小例を同じコンパイラに渡すと、`with Process {` で `E4108` になる。[診断表](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L227-L228) は0.30より前を `W4101`、0.30以降を `E4108` とする。同名の組み込み効果を束縛する `x = Tasks` などの例外が明記された。この検査の対象は `Process` レイヤーに限る。

[`Emela.Supplies.disagreement_iff`](../Emela/Supplies.lean) は、引数が不要な宣言について、丸括弧が必要で省略され、言語版が0.30より前という条件で差が生じることを示す。Cargo のパッケージ版と開発中のコンパイラが採用する言語版を同じとみなす場合の差である。開発版の意図は判定していない。[対応する実装箇所](PAIRS.md#process-parens)

`./check --full` はツールを一時ディレクトリにコピーし、この固定版の原文をそのまま実行する。`check` と `index` を実行し、全節の名前、見出し、ファイル、行番号がこのプロジェクトの一覧と一致することを確認する。別の診断テストでは元の書き方のまま `E4108` を確認する。

### 同じ開発版にある別の移行

[ガードの条件](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L105-L109) を `if` の後に書くと、[この入力](../tests/guard.emel) は `W1401` を出して受理される。`where` にすると警告が消える。`with Process` の例と同じコンパイラで確認した。

| 入力 | 0.30より前の指定 | 0.30以降の指定 | 固定した実装 |
|---|---|---|---|
| `n if n > 0 -> n` | W1401 | E1406 | W1401 |
| `with Process { … }` | W4101 | E4108 | E4108 |

[`no_single_minor`](../Emela/Transitions.lean) は2つの診断に対応する単一の0.xの版番号が存在しないことを示す。移行中の `main` を調べた結果で、リリース時の方針については結論を出していない。

## 束縛の中の定数の診断位置

[`data.const`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L91-L105) では、定数をパターンで使うときは値を比較する。束縛ではその比較ができない。[小さな入力](../tests/bindings.emel) の 6 行目の `UNIT = ()` は必ず値が一致するが、ここにも `E3108` が出る。7 行目の `(UNIT, UNIT)` は同じ名前が 2 回現れ、4 列目と 10 列目の両方が対象になる。

8 行目の `(LIMIT, UNIT)` はパターン自体が失敗し得るので、全体に 1 件だけ出る。`match` の分岐に書いた `UNIT` は受理される。[実行検査](../tools/diagnostic_checks.py) は `check` の表示と `compiler check` の JSON を照合し、4 件の始点と終点を確認する。

[`changed_iff`](../Emela/BindingCheck.lean) で以前の判定と結果が異なる条件を、[`all_occurrences`](../Emela/BindingCheck.lean) で出現順と重複が保たれることを示した。[実装との対応](PAIRS.md#binding-const) では、型検査と網羅性の結果、名前解決済みの定数の位置列を前提にしている。

## NaN を含む値の自己比較

[組み込みの等値比較](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/10-traits.md#L197-L208) では、NaN は自分自身とも等しくない。たとえば `x` が NaN のとき、`xs = [1.0, x]` に対する `xs == xs` は `False` になる。参照が同じという理由で比較を打ち切ると、中の NaN を見落とす。

JS では、[型から Float の可能性を調べる処理](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit/equality.rs#L23-L67) がフラグを渡し、[ランタイムの分岐](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L508-L535) が同じオブジェクトの内部を引き続き調べるか決める。

[`typed_self` と `omitted_flag_iff`](../Emela/Structural.lean) は有限二分木で自己比較をモデル化し、スタックがすべての子を調べる場合の結果と、フラグを省いたときに答えが変わる条件を示す。葉で区別するのは NaN かどうかだけ。実際の型解析が Float を見落とさないことは前提に置き、再帰型の解析や別々のオブジェクトの比較は扱っていない。

[実行例](../tests/structural.emel) は実行時に文字列から浮動小数点値を作り、タプル、リスト、Option、導出した Eq、ジェネリック関数などで比較する。[Lean 側の期待値](../tests/StructuralOracle.lean) と `==`・`!=` の結果の組は、固定版の JS・Wasm・ネイティブで各 48 組一致した。

共有のある自己比較では、同じ参照を何度も展開すると、少数のオブジェクトでも比較回数が膨らむ。[共有のモデル](../Emela/Shared.lean) は、アドレスごとに同じ子や値を返す有限の二分構造で、8回ごとに比較中の参照を記憶する。子を調べる前に記憶しても、NaN を含むときにフラグが立つなら判定は変わらず、子へ展開する回数はオブジェクト数の8倍以下になる。実行時間全体の上限は扱っていない。[実際の JS](../tests/shared.mjs) で配列とオブジェクト各420例の判定と展開回数を照合する。

## 効果解析を再利用する条件

ループをまとめる最適化で効果解析の結果を再利用するときは、解析をまだ呼んでいない状態と、解析して対象が見つからなかった状態を区別する。規則がモジュールを書き換えた時点で結果を捨てる。

[変換列の証明](../Emela/PipelineCache.lean) は、適用数が 0 の規則がモジュールを変更しないと仮定する。この前提の下で、上限や設定による絞り込みを終えた規則の列に対し、各段階で再計算しても同じモジュールと適用数が得られる。最初のモジュールが検査を通るなら、書き換え後だけデバッグ検査を行っても、毎回調べた場合と合否が一致する。各規則が前提を満たすこと、効果解析自体の正しさ、融合後のプログラムの評価順については別途検証が要る。

## 解放処理の一時停止

解放中の割り込みを保留するかを決めるため、JS と LIR は Core の `Expr::may_suspend` を使う。一時停止し得る呼び出しをラムダの中に書いても、そのラムダを作る時点で本体は実行されない。[検出規則](../Emela/Suspension.lean) は、ラムダの外に一時停止の印があることと判定結果が同値であることを示す。印のない部分を印のある式に替えて判定が変わるのは、ラムダに隠されず、それ以外の場所に独立した印がない場合に限る。

[Rust 側のテスト](../tests/suspension.rs) は式の形だけを構成して判定し、[Lean の出力](../tests/SuspensionOracle.lean) と比較する。呼び出しの印を決める型検査、実際の待機、スケジューラ全体の動作までは検証していない。

### 初期化の途中で止まる場合

解放する処理を登録するには、そこまでの各初期化が値を返し得る必要がある。[初期化の列の証明](../Emela/ReleaseRoots.lean) は、最初にこの条件を満たさない位置とそれ以降の解放からは直接の要求が出ないことを示す。残った解放に一時停止の印があれば `hold` と `released` がそろって必要になり、いずれの解放にも `release_failed` を要求する。別の式や関数からの要求もあり得るので、ここにない関数を消してよいとは結論できない。

[公式のテスト](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/tests/reduce/unmade.rs#L153) は、ホストを待つプログラムについて、解放なし、通常の解放、解放中にもホストを待つ場合を検査する。[照合手順](../tools/core_checks.py) にこのテストを含めた。

## escape の末尾呼び出し

[枝の変換](../Emela/EscapeTail.lean) は、パターンとガードの評価後の分岐、束縛、状態と履歴が同じなら、枝の末尾の再帰呼び出しをジャンプに変えても対応する結果が保たれることを示す。[3ターゲットでの検査](../tests/escape_tail.emel) にはガードの両側と入れ子のループを含めた。

## 通常依存とテスト依存の重複

同じPomeを両方に指定した場合、[モジュールの規定](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L255) と [診断一覧](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L148) が指定する番号は `E2308`。[以前の検証](https://github.com/Nyanziba/emela-ai/blob/v0.1.0/emela-lean/docs/FINDINGS.md) と正式版 v0.29.3 の通常の検査では番号が付かなかった。今回の開発版では次の結果を確認した。

[再現用マニフェスト](../tests/duplicate.toml) を `Pome.toml` に置き、`src/main.emel` の内容を `fn main() { () }` とした。[検査コード](../tools/diagnostic_checks.py) は一時ディレクトリで両方のコマンドを実行し、設定を空にした対照例も検査する。

| 出力 | 固定版での観測 |
|---|---|
| `emela check` の標準エラー | `error` に続いて番号 E2308、重複した依存先、Pome.toml の位置が表示される |
| `emela compiler check` の標準出力 | JSON の `ok` は `false`。診断は1件で `severity` は `error`、`code` は `E2308`、`location.path` は Pome.toml |
| `emela compiler check` の `rendered` | `emela check` の標準エラーと一致 |

[重複の検出](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/manifest.rs#L183-L188) から [診断番号の選択](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/pome.rs#L124-L133)、[CLI の表示](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-cli/src/main.rs#L1004-L1013) までを追跡する。

[code_matches](../Emela/ManifestCheck.lean) は、重複の検査に到達した任意の正規化済みキー列について、処理の継続と番号の選択が仕様の判定に一致することを示す。[changed_exactly_on_duplicates](../Emela/ManifestCheck.lean) は共通キーがあるときに限って旧モデルと異なることを示す。公開 API に依存先4種類の全部分集合を渡し、256対で最初の重複キーと番号を照合した。TOML の解析全体は証明の対象外。

### 同名の組み込み効果を束縛する場合

[`with tasks = Tasks`](../tests/named.emel) は外側にある効果を束縛し、`with tasks = Tasks()` はハンドラを開く。後者から括弧を取り除くと、この例では呼び出し側の `main` で効果が足りず E4301 が出る。一方、名前を付けない `with Tasks` はハンドラとして解決され、その場で E4108 が出る。[名前解決の条件](../Emela/NamedSupply.lean) は、効果とハンドラが同名で、ハンドラに引数が不要な場合にこの区別を扱う。

### 診断表の差分

[`difference`](../Emela/DiagnosticCodes.lean) は仕様の `Code` 欄214件と、構文解析器の50種類およびドライバの158定数が参照する204番号の差を示す。付録の `Earlier` 欄は除いた。2表にある全番号を仕様で確認した。

| 仕様にあり2表にない番号 | 確認範囲 |
|---|---|
| E3206、E3207、E4004、E4305 | 一覧に廃止と明記された4件。現行2表での再利用なし |
| E1501、E1502、E1503 | 新設された markup の字句、終了タグ、要素名と属性名に関する診断。実験機能自体が未登録 |
| E1406、W4101 | 上記の2つの版移行に関係する。ガードとProcessの例を実行した |
| W9001 | 公開時の版の更新幅に関する警告。2つのコード表だけを確認し、公開操作は行っていない |

W3003 がドライバに登録された。[公開関数のモデル](../Emela/PublicSignature.lean) は可視なエラーと効果を入力し、警告の条件と補う注釈を調べ、一度補うと同じ警告が消えることを示す。[実例](../tests/annotations.emel) では `check` が通り、`lint` が4件を指摘する。`lint --fix` を2回かけて、1回目の編集内容と2回目に変化がないことを検査する。

仕様で廃止とされた番号のうち、ドライバに定数が残っているのは E4202 だけである。定数から診断が発生するかは別の問題として残る。

同じ番号を参照するのは E1101、E1109、E1111、E1213。構文上の別の形が同じ番号になる場合と、複数のモジュールが一つの宣言を共有する場合を含む。2表にある番号すべてについて診断の発生条件を検証したわけではない。

## UInt8 の値をすべて列挙した match

[基本型の範囲](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L15-L31) から、`UInt8` の値は0〜255の256種類。[パターンの規則](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L129-L149) では、ガードのない分岐を上から調べ、覆われない場合を `E3102`、先の分岐に完全に含まれる場合を `W3101` とする。

`fn by_byte(x: UInt8) -> Int` に `x match { ... }` を書き、整数 `i` ごとに `i -> i` を1行ずつ並べて調べた。[入力生成と診断の検査](../tools/targets.py) は `./check --full` で実行できる。

| 書いたパターン | 実際に覆っていない値 | 固定したコンパイラの判定 |
|---|---|---|
| 0〜254 | 255 | E3102、例は `_` |
| 0〜255 | なし | E3102、例は `_` |
| 0〜254 と `_` | なし | 受理 |
| 0〜255 と `_` | なし | 受理、末尾への W3101 なし |

[型の分類](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness/coverage.rs#L39-L69) は `UInt8` を `Opaque` にする。[分割処理](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L367-L381) は、出てきたリテラルに「その他」も加える。この分類ではワイルドカードしか「その他」を覆えない。全列挙時の「その他」には、対応する `UInt8` の値が一つもない。

[`byte_gap` と `unreachable_wildcard`](PAIRS.md#byte-match) はこの差を示す。[`opaque_sound`](PAIRS.md#match-literals) により、この1列モデルで網羅的と判定した場合は実際にすべての値を覆う。未記載の値が存在すれば逆向きも成り立つ。今回の例で問題になるのは、すでに全域を覆う記述の拒否と追加した分岐への警告漏れ。実行時に分岐が抜けた事例ではない。仕様がこのような保守的な判定をどこまで許容するかは別の論点になる。

現行実装では末尾の `_` が回避策になる。[別案の証明](PAIRS.md#finite-match) では、相異なるリテラルの個数が型の値の総数より少ないときだけ「その他」を作る。この方法は値を全列挙した判定と任意の `Fin n` で一致する。入力は等値パターンとワイルドカードの1列に限った。32ビットや64ビットの値をすべて列挙する処理は必要ない。実装に追加する場合は型の有限性を判定器へ渡す方法や、タプル・入れ子への適用も検証する必要がある。

## unsigned-int の段階

[仕様の実験機能表](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/01-principles.md#L35-L52) と [ドライバが持つ機能の表](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/experimental.rs#L50-L76) の差を抽出した。仕様にある4機能のうち、実験扱いで有効にできるのは `ensure` と `option-error-operators`。残りは安定化済みの `unsigned-int` と未登録の `markup` である。実装だけにある実験機能はない。[定理と前提](PAIRS.md#unsigned-stage)

固定したコンパイラでは `Pome.toml` に何も指定せずに `UInt8` を使える。`[experimental]` の `unsigned-int` に `true` または `false` を書く場合も `--experimental-unsigned-int` を指定する場合も `W2304` が出る。[採択済み提案の互換性の節](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/proposals/unsigned-int.md#L119-L127) は0.30.0での安定化を予定しており、この挙動は開発版の移行と整合する。`0.29.3` というパッケージ版だけでリリース済みの言語版の挙動を断定できない。

## markup の仕様と実装の段階

[実験機能の照合](PAIRS.md#markup-stage) では、同じ W2304 でも意味が異なる。`unsigned-int` は常に有効だが、`markup` は [名前の検索](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/experimental.rs#L209-L220) で見つからず、有効にならない。`Pome.toml` の `true`、`false` と `--experimental-markup` は W2304、文字列の設定値は W2304 と W2305 を出す。

[仕様の E1501〜E1503](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L106-L108) は構文解析器とドライバの2表にない。[対応する定理](../Emela/DiagnosticCodes.lean) は表への登録を調べるもので、`.emelx` の文法や個別の診断の正しさは対象に含めない。

## 型照合の失敗後に残る整数制約

[整数リテラルの規則](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L39) は整数の型変数が取る型を5つに制限している。[型推論器の `unify`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L685-L749) は、失敗したら表を呼出し前に戻す。表の接続を戻しても、`is_int_var` の答えまで元に戻るとは限らない。[証明と前提](PAIRS.md#integer-rollback)

### 公開APIでの再現

`i` を整数リテラル由来の新しい型変数、`x` を制約のない新しい型変数とする。前半が変数、後半が一致しない具象型のタプルを照合する。どちらの順でもタプル全体の照合は失敗し、`i` と `x` は別の変数に戻る。

| 照合する組 | 取り消し後の `is_int_var(x)` | 続けて `x` と `Bool` を照合 |
|---|---|---|
| `(i, Int)` と `(x, Bool)` | true | 失敗 |
| `(x, Int)` と `(i, Bool)` | false | 成功 |

[変数同士の照合](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L897-L925) は、どちらかに整数制約があれば、新しい代表を `int_vars` に追加する。固定版の `ena 0.14.4` は同順位で右を代表にする。上の例では前者だけ `x` が追加される。型変数の表を戻す処理は `int_vars` に追加した要素を消さない。

[`leak_iff`](../Emela/IntegerVars.lean) で、1回の結合を取り消したときに新たな制約が残る変数を特徴づけた。[`rollback_safe_iff`](PAIRS.md#integer-constraints) は、任意の有限な結合列に対し、追加された代表がすべて開始時点で整数制約を持っていた場合に限り、全変数の判定が元に戻ることを示す。

### 通常のコンパイルでの再現

[再現コード](../tests/rollback.emel) を `emela check` に渡す。2つの空リストの要素型を先にそろえると、5行目のタプルで両側が同順位になる。

```emel
fn main() {
  xs = []
  ys = []
  _ = if True { xs } else { ys }
  _ = if True { ([1], True) } else { (xs, "a") }
  test: List[Bool] = xs
  dbg(test)
  ()
}
```

| 例 | 固定版で `E3001` が出る行 | 修正候補 |
|---|---|---|
| 上のコード | 5、6 | 5 |
| 5行目の両方の枝を交換 | 5 | 5 |
| `"a"` を `True` に変更 | 6 | 6 |
| さらに `[1]` を `[True]` に変更 | なし | なし |

元のプログラムには `Bool` と `String` の不一致がある。ここで再現したのは診断の連鎖と公開APIの状態差。正しいプログラムが誤って拒否されることや、生成コードの異常までは確認していない。表を一時的にまとめる他の箇所にも検討の余地がある。

### 修正候補の根拠

[型推論の差分](../candidates/integer-rollback.diff) は、変数同士の結合時に代表を記録する処理だけを取り除く。`is_int_var` は元の整数リテラルの変数と同じグループに属するか調べるので、成功時は元の記録だけで同じ答えになる。失敗時も接続を戻せば整数制約が戻る。[任意の結合列での証明](PAIRS.md#integer-alternative) と [代表・順位を含む比較](PAIRS.md#union-trace) は、新しい変数を途中で割り当てず、未束縛の型変数をまとめる操作を対象にしている。値の束縛、効果制約、エラー回復全体は保証範囲に含まない。

`./check --full` は [Rust の公開API](../tests/unions.rs) と [Lean の計算](../tests/UnionOracle.lean) を比較する。3変数の初期制約8通りと、順序付きの組を1〜3回選ぶ全列を組み合わせ、`8 × (9 + 81 + 729) = 6,552` 通り。各列で成功時と後半の型不一致で取り消したときの代表、整数判定、次の `Bool` との照合を観測する。6,552通りすべてで成功後の観測は同じで、取り消し後は1,992通りで現行版と候補版が異なった。この割合から一般のプログラムでの発生頻度は推定できない。

[再検証用のコード](../tools/candidates.py) は一時コピーにこの差分と [二分探索の差分](../candidates/array-midpoint.diff) を適用して別のコンパイラを作る。型推論器の公開APIを調べるドライバは `emela-types` だけにリンクする。CLIの比較は両方の候補が入った版で行う。公式の履歴や仕様は変更しない。
