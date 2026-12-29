# 仕様、実装、Lean定理の対応

[検索画面](index.html) · [全節](SPEC.md) · [全クレート](COMPILER.md) · [検査方法](../README.md)

各行は限定した主張を示す。節やファイル全体の適合を認定するものではない。
「抽出」は固定したソースの一部を変換したもの。「モデル」は人が規則を写したもの。どちらも前提と範囲を各項に記した。

| 対応 | 根拠 | 証明する性質 |
|---|---|---|
| [names](#names) | モデル | 字句解析と名前解決が型名を同じ条件で判定 |
| [source](#source) | 抽出＋モデル | 添字式の文字列を一意に分割し、UTF-8の各区間から元の文字を復元する |
| [continuation](#continuation) | 抽出＋モデル | 継続する改行の判定、括弧の優先順位、エラー集合の続きとコメントの扱い |
| [continuation-cache](#continuation-cache) | 抽出＋モデル | 空行やコメントをまたいで次のトークンの位置を再利用しても、範囲内に収まり改行の判定を保つ |
| [keywords](#keywords) | 抽出 | 予約語・文脈キーワード・将来予約される語の区別 |
| [precedence](#precedence) | 抽出 | 二項演算子の結合順と比較の連鎖禁止 |
| [pratt](#pratt) | 抽出＋モデル | すべての二項演算列の解析、比較の連鎖、構文木の一意性 |
| [numerals](#numerals) | 抽出＋モデル | 10進・16進・2進の整数表記から値と5つの型の範囲判定まで |
| [int-spelling](#int-spelling) | 抽出＋モデル | Int の値を例に書くとき、最小値だけを減算で表すと全範囲を正確に復元できる |
| [literals](#literals) | 抽出 | 整数リテラルの5型の境界と符号反転の順序 |
| [integer-constraints](#integer-constraints) | 抽出＋モデル | 型変数をまとめた後の整数リテラル制約と、型照合の失敗で元の制約に戻る条件 |
| [integer-rollback](#integer-rollback) | 反例 | 型照合の取り消し後に整数制約だけが残り、後続のBoolとの照合に失敗する |
| [integer-alternative](#integer-alternative) | 修正候補 | 型変数をまとめるたびに整数の印を追加しなくても、成功後の判定を保ち、取り消すと元に戻る |
| [union-trace](#union-trace) | 抽出＋モデル | 代表の優先順位と同値類の変化を追跡し、現行版と修正候補の判定を比較 |
| [rows](#rows) | モデル | エラー集合と必要な効果の健全性、ガード付きescape |
| [supply-form](#supply-form) | 抽出＋モデル | ハンドラを開くときに丸括弧が必要となる条件 |
| [match-guards](#match-guards) | 抽出＋モデル | ガード付きの分岐を除いた網羅性、先に覆われた分岐の警告、例の上限 |
| [hidden-examples](#hidden-examples) | 抽出＋モデル | 外部の不透明型の欠けたコンストラクタを隠し、重複を除いても未網羅の判定を保つ |
| [binding-const](#binding-const) | 抽出＋モデル | 束縛の定数を出現ごとに E3108 で示し、失敗し得るパターンでは全体に一度だけ出す |
| [match-matrix](#match-matrix) | モデル | 任意個の列挙型の組に対するパターン行列の特殊化と網羅性 |
| [match-lists](#match-lists) | 抽出＋モデル | リストの長さの全域を有限個の代表で判定できる条件 |
| [match-literals](#match-literals) | 抽出＋モデル | リテラルとその他の値の分割は未記載の値があるときに完全 |
| [byte-match](#byte-match) | 反例 | UInt8の全256値を書いても、その他の値があるとしてE3102になる |
| [finite-match](#finite-match) | 修正候補 | 全値を作らずに有限型の1列の網羅性と重複を正しく判定 |
| [feature-flags](#feature-flags) | 抽出＋モデル | 実験機能を有効にする設定とフラグ、W2304・W2305の条件 |
| [unsigned-stage](#unsigned-stage) | 版による差 | 仕様の実験機能表にあるunsigned-intが実装では既に常時有効 |
| [markup-stage](#markup-stage) | 版による差 | 仕様の実験機能で実装のスイッチにないものは安定化済みの unsigned-int と未登録の markup |
| [named-supply](#named-supply) | 抽出＋モデル | 組み込み効果と同名のハンドラを括弧と文脈で区別し、E4108 が出る場合を特定 |
| [process-parens](#process-parens) | 版による差 | 言語版をパッケージ版とそろえた場合の警告とエラーのずれ |
| [bool-lowering](#bool-lowering) | 抽出＋モデル | 短絡式の分岐変換が結果・状態・呼出順を保存 |
| [escape-tail](#escape-tail) | 抽出＋モデル | escape の各枝で末尾自己呼出しを検出し、分岐後の値・ジャンプ・状態・履歴を保存 |
| [tail](#tail) | 抽出＋モデル | 末尾自己呼出しをループに変えた後の値、失敗、状態、呼出順 |
| [signed](#signed) | 抽出＋モデル | Int・Int64の四則演算・剰余・大小比較 |
| [unsigned](#unsigned) | 抽出＋モデル | UInt8・UInt・UInt64の計算とマスク |
| [backend-words](#backend-words) | 抽出＋モデル | 符号付き算術の演算選択とゼロ検査、最小値の除算、ターゲット間の一致 |
| [structural-self](#structural-self) | 抽出＋モデル | NaN を含み得る同一オブジェクトを比較するとき、内部の NaN を見落とさない |
| [shared-self](#shared-self) | 抽出＋モデル | 共有がある自己比較でも NaN を検出し、展開回数はオブジェクト総数の8倍以下 |
| [rounding](#rounding) | モデル | JSで整数除算の丸めが商の整数部分を変えない条件 |
| [pipeline](#pipeline) | 抽出＋モデル | 二項算術式の構文解析から定数畳み込みと各ターゲットの演算までの値・読出順・最初の失敗 |
| [constant-folding](#constant-folding) | モデル | 定数畳み込みが観測を保ち、式を増やさず、2回目で変わらない |
| [release-suspension](#release-suspension) | 抽出＋モデル | 解放処理の一時停止の印を拾う条件と、部分式を差し替えたときに判定が変わる条件 |
| [release-roots](#release-roots) | 抽出＋モデル | 解放処理に由来するスケジューラ関数の選択と、初期化が止まる位置 |
| [unwind](#unwind) | モデル | 初期化済みのハンドラだけを逆順に解放し、最初の欠陥を保つ |
| [exit](#exit) | 抽出 | ExitCodeの全入力の範囲判定とホストへの受け渡し |
| [main](#main) | モデル | mainの正常終了と未処理のエラー・欠陥を区別 |
| [interval-corners](#interval-corners) | モデル | 符号付き整数区間の積・商・剰余と中間計算の範囲 |
| [intervals](#intervals) | 抽出＋モデル | 区間の結合・共通部分と、最適化前後の整数式の値の範囲 |
| [iterations](#iterations) | 抽出＋モデル | 符号付きカウンタの正確な反復回数と、終了時の値を含む区間 |
| [array-fusion](#array-fusion) | 抽出＋モデル | Array.getの2分岐を条件式と直接読出しに変換しても結果が一致 |
| [pipeline-cache](#pipeline-cache) | 抽出＋モデル | 融合の各段階で効果解析を再利用しても、再計算した場合と同じ変換列と検査結果になる条件 |
| [eliminate](#eliminate) | 抽出＋モデル | 条件が成立するときだけ配列の範囲検査を省き、効果と失敗を保つ |
| [index-expression](#index-expression) | 抽出＋モデル | 整数トークン列から配列参照の分岐までの一意性・評価順・失敗の保存 |
| [text-expression](#text-expression) | 抽出＋モデル | 文字列から一意な構文木、最適化とArray.getの分岐結果まで |
| [checked-arithmetic](#checked-arithmetic) | 抽出＋モデル | 検査付き加減算は範囲外のときだけNoneを返し、成功時は元の値を復元できる |
| [checked-index](#checked-index) | 抽出＋モデル | 検査付き演算で二分探索の加算限界と安全な中央値の式を照合 |
| [array-bounds](#array-bounds) | 抽出 | 3ターゲットの配列アクセスの成否が一致 |
| [array-update](#array-update) | モデル | 配列更新後の長さと全添字の読出し |
| [bisect](#bisect) | 抽出＋モデル | 二分探索の比較回数と正しい挿入位置 |
| [midpoint](#midpoint) | 反例 | 大きい配列で中央の添字が負になる |
| [alternative](#alternative) | 修正候補 | 桁あふれを避ける中央位置の計算法 |
| [binary-search](#binary-search) | 抽出＋モデル | 整列した配列から最初の一致位置または不在を求める |
| [search-limit](#search-limit) | 抽出＋モデル | 挿入位置がずれる条件と、binary_searchが値を見落とす境界 |
| [search-targets](#search-targets) | 抽出＋モデル | 未整列でも全ターゲットで同じ探索結果になり、比較回数は対数で抑えられる |
| [missed-match](#missed-match) | 反例 | 末尾だけにある検索値を見落とす場合 |
| [binary-alternative](#binary-alternative) | 修正候補 | 桁あふれを避けた二分探索で最初の一致を返す |
| [ordered-predicates](#ordered-predicates) | 抽出＋モデル | Map と Set の any・all は中順の最初の決定または失敗で止まる |
| [lists](#lists) | モデル | Listの畳み込み、順序、分割、添字、長さ |
| [stable-sort](#stable-sort) | 抽出＋モデル | Listの安定ソートの停止、整列、要素と同順位の順序の保存 |
| [option](#option) | 抽出 | Optionの6関数と合成則、失敗時の値 |
| [result](#result) | 抽出 | 実験機能Resultの5関数とペイロード保存 |
| [bool-text](#bool-text) | 抽出 | Boolの表示と解析、失敗時の入力保存 |
| [line](#line) | モデル | 2本のリストで表す待ち列とFIFOの一致 |
| [queue](#queue) | モデル | 受理、取り出し、閉鎖の任意の操作列で順序と容量を保存 |
| [semaphore](#semaphore) | モデル | 許可数の保存、先着順、追い越し禁止 |
| [targets](#targets) | 抽出＋モデル | ターゲット名と外部言語名の対応、CLIフラグの優先順位 |
| [format](#format) | モデル | 整形後の検査と、CLI・エディタ・プレイグラウンドの結果 |
| [public-signature](#public-signature) | 抽出＋モデル | 公開関数で W3003 が生じる条件と補う注釈、補完後に再適用しても変わらないこと |
| [diagnostic-codes](#diagnostic-codes) | 抽出＋モデル | 診断番号の範囲と重複、廃止番号、公式一覧と2つの公開コード表の差分 |
| [manifest-overlap](#manifest-overlap) | 抽出＋モデル | 通常依存とテスト依存に共通のPomeがあるときだけ重複として拒否する |
| [manifest-code](#manifest-code) | 抽出＋モデル | 通常依存とテスト依存の重複をE2308で拒否し、共通のキーがある場合に限って旧版と結果が変わる |
| [diagnostic-transition](#diagnostic-transition) | 版による差 | ガードのifと引数のないProcessの診断は異なる改訂段階に対応する |
| [diagnostic-location](#diagnostic-location) | 抽出＋モデル | UTF-8の同じ位置をコマンドの診断とエディタの範囲に変換 |
| [editor-position](#editor-position) | 抽出＋モデル | UTF-16列から元のバイト位置への往復と桁あふれの条件 |
| [buffers](#buffers) | モデル | 未保存の編集、最新の更新、閉じた後の読出し |
| [versions](#versions) | モデル | 依存グラフの到達範囲と最小バージョン選択 |

## names

**字句解析と名前解決が型名を同じ条件で判定**　モデル

予約語を除いた文字クラスと、分割済みの名前を扱う。数字で始まる区間による衝突も証明。ディレクトリ走査は含まない。

### 仕様

- [`[lex.name]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L18)　2.3 Lexical classes of names
- [`[module.name]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L5)　4.1 Module names

### 実装

- [`crates/emela-syntax/src/lexer/name.rs:10`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/name.rs#L10)
- [`crates/emela-resolve/src/naming.rs:67`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/naming.rs#L67)
- [`crates/emela-resolve/src/naming.rs:35`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/naming.rs#L35)

### 定理

- [`Emela.Names.no_lower`](../Emela/Names.lean#L30)
- [`Emela.Names.lexer_resolver_agree`](../Emela/Names.lean#L39)
- [`Emela.Names.needs_lowercase`](../Emela/Names.lean#L50)
- [`Emela.Names.word_length`](../Emela/Names.lean#L65)
- [`Emela.Names.segment_length`](../Emela/Names.lean#L68)
- [`Emela.Names.digit_collision`](../Emela/Names.lean#L76)
- [`Emela.Names.http_collision`](../Emela/Names.lean#L83)

### 実装との照合

- Rustの名前判定で文字クラス5種から長さ5までの3,906語と、http2とhttp_2の変換を照合。 [`tests/tools.rs`](../tests/tools.rs#L9)

## source

**添字式の文字列を一意に分割し、UTF-8の各区間から元の文字を復元する**　抽出＋モデル

空白、タブ、LFとCRLF、行コメント、英数字と下線の連続、算術記号5種。候補の語は後段で検査する。引数リスト内。文字列リテラル、文書コメントの添付、入れ子、エラー回復、巨大ファイルでの位置変換を除く。

### 仕様

- [`[lex.source]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L5)　2.1 Source files
- [`[lex.comment]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L12)　2.2 Comments
- [`[lex.continuation]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L84)　2.5 Line continuation rules
- [`[grammar.lex]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L11)　17.2 Lexical grammar
- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators

### 実装

- [`crates/emela-syntax/src/lexer.rs:31`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer.rs#L31)
- [`crates/emela-syntax/src/lexer.rs:304`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer.rs#L304)
- [`crates/emela-syntax/src/lexer.rs:406`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer.rs#L406)
- [`crates/emela-syntax/src/lexer.rs:409`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer.rs#L409)
- [`crates/emela-syntax/src/lexer.rs:259`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer.rs#L259)
- [`crates/emela-syntax/src/lexer/continuation.rs:7`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/continuation.rs#L7)

### 定理

- [`Emela.Source.alphabet`](../Emela/Source.lean#L24)
- [`Emela.Source.horizontal`](../Emela/Source.lean#L29)
- [`Emela.Source.classify_exact`](../Emela/Source.lean#L47)
- [`Emela.Source.stays_exact`](../Emela/Source.lean#L65)
- [`Emela.Source.longest`](../Emela/Source.lean#L82)
- [`Emela.Source.split_iff`](../Emela/Source.lean#L114)
- [`Emela.Source.source_cons`](../Emela/Source.lean#L139)
- [`Emela.Source.loop_iff`](../Emela/Source.lean#L143)
- [`Emela.Source.scan_iff`](../Emela/Source.lean#L183)
- [`Emela.Source.unique`](../Emela/Source.lean#L186)
- [`Emela.Source.lone_cr`](../Emela/Source.lean#L191)
- [`Emela.Source.unsupported_space`](../Emela/Source.lean#L193)
- [`Emela.Source.comment_crlf`](../Emela/Source.lean#L195)
- [`Emela.Source.in_argument`](../Emela/Source.lean#L214)
- [`Emela.Source.line_agreement`](../Emela/Source.lean#L226)
- [`Emela.Source.byte_length`](../Emela/Source.lean#L234)
- [`Emela.Source.byte_boundaries`](../Emela/Source.lean#L242)
- [`Emela.Source.extract_bytes`](../Emela/Source.lean#L252)

### 実装との照合

- 空白、改行、コメント、名前、演算子、Unicode文字の11文字から長さ0〜4の全列と添字式125件。emela_syntax::lexの拒否、トークン種類とバイト長を照合。 [`tools/source_checks.py`](../tools/source_checks.py#L22) · [`tests/SourceOracle.lean`](../tests/SourceOracle.lean#L4) · [`tests/source.rs`](../tests/source.rs#L7)

## continuation

**継続する改行の判定、括弧の優先順位、エラー集合の続きとコメントの扱い**　抽出＋モデル

任意の有限トークン列。コメント・空白・改行の読み飛ばしを区別し、意味のあるトークンと行末からの判定を比較。型名の前に大文字名と点を置いた不正な形や、機能無効時のinsteadにも実装の回復規則を含める。字句の切出しと構文エラーの報告は別。

### 仕様

- [`[lex.continuation]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L84)　2.5 Line continuation rules
- [`[grammar.type]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L125)　17.4 Types
- [`[grammar.notation]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L5)　17.1 Notation
- [`[lex.comment]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L12)　2.2 Comments

### 実装

- [`crates/emela-syntax/src/lexer/continuation.rs:7`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/continuation.rs#L7)
- [`crates/emela-syntax/src/lexer/continuation.rs:71`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/continuation.rs#L71)
- [`crates/emela-syntax/src/lexer/continuation.rs:128`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/continuation.rs#L128)
- [`crates/emela-syntax/src/lexer/continuation.rs:118`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/continuation.rs#L118)
- [`crates/emela-syntax/src/lexer/continuation.rs:99`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/continuation.rs#L99)
- [`crates/emela-syntax/src/lexer/continuation.rs:109`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/continuation.rs#L109)
- [`crates/emela-syntax/src/syntax_kind.rs:473`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/syntax_kind.rs#L473)
- [`crates/emela-syntax/src/lexer.rs:65`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer.rs#L65)

### 定理

- [`Emela.Layout.phase_correct`](../Emela/Layout.lean#L25)
- [`Emela.Layout.item_finishes`](../Emela/Layout.lean#L45)
- [`Emela.Layout.clause_finishes`](../Emela/Layout.lean#L51)
- [`Emela.Layout.recovered_prefix`](../Emela/Layout.lean#L57)
- [`Emela.Layout.starts_exact`](../Emela/Layout.lean#L70)
- [`Emela.Layout.adjust_eq`](../Emela/Layout.lean#L86)
- [`Emela.Layout.innermost`](../Emela/Layout.lean#L93)
- [`Emela.Layout.one_line`](../Emela/Layout.lean#L108)
- [`Emela.Layout.across_lines`](../Emela/Layout.lean#L111)
- [`Emela.Layout.clause_start`](../Emela/Layout.lean#L146)
- [`Emela.Layout.lookahead`](../Emela/Layout.lean#L151)
- [`Emela.Layout.correct`](../Emela/Layout.lean#L187)
- [`Emela.Layout.newlines`](../Emela/Layout.lean#L202)
- [`Emela.Layout.continue_error_list`](../Emela/Layout.lean#L204)
- [`Emela.Layout.bracket_priority`](../Emela/Layout.lean#L210)
- [`Emela.Layout.leading_trivia`](../Emela/Layout.lean#L215)
- [`Emela.Layout.comments`](../Emela/Layout.lean#L219)
- [`Emela.Layout.count_breaks`](../Emela/Layout.lean#L233)

### 実装との照合

- 空白、改行、コメント、名前、演算子、Unicode文字の11文字から長さ0〜4の全列と添字式125件。emela_syntax::lexの拒否、トークン種類とバイト長を照合。 [`tools/source_checks.py`](../tools/source_checks.py#L22) · [`tests/SourceOracle.lean`](../tests/SourceOracle.lean#L4) · [`tests/source.rs`](../tests/source.rs#L7)
- emela-syntax の lex_with と Lean の参照規則・位置再利用・再走査で7,580例の改行を照合。トークン連結、ensure 有効・無効、全二項演算子、補間、コメント、空行、LF・CRLF、エラー集合、末尾を含む。 [`tests/LayoutOracle.lean`](../tests/LayoutOracle.lean#L50) · [`tests/layout.rs`](../tests/layout.rs#L5) · [`tools/targets.py`](../tools/targets.py#L181)

## continuation-cache

**空行やコメントをまたいで次のトークンの位置を再利用しても、範囲内に収まり改行の判定を保つ**　抽出＋モデル

任意の有限トークン列。末尾は空のスライス。位置を更新する take_while が読み飛ばすトークンの総数は列の長さ以下。位置の計算は自然数でモデル化。括弧の先読みを含む総実行時間や Rust 全体のメモリ安全性は対象外。

### 仕様

- [`[lex.continuation]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L84)　2.5 Line continuation rules
- [`[lex.comment]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L12)　2.2 Comments
- [`[lex.source]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L5)　2.1 Source files

### 実装

- [`crates/emela-syntax/src/lexer/continuation.rs:7`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/continuation.rs#L7)
- [`crates/emela-syntax/src/lexer/continuation.rs:86`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/continuation.rs#L86)
- [`crates/emela-syntax/src/lexer/continuation.rs:91`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/continuation.rs#L91)
- [`crates/emela-syntax/src/lexer/continuation.rs:35`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/continuation.rs#L35)

### 定理

- [`Emela.LayoutCache.refresh`](../Emela/LayoutCache.lean#L9)
- [`Emela.LayoutCache.hold`](../Emela/LayoutCache.lean#L14)
- [`Emela.LayoutCache.skip_one`](../Emela/LayoutCache.lean#L30)
- [`Emela.LayoutCache.keep`](../Emela/LayoutCache.lean#L34)
- [`Emela.LayoutCache.reuse`](../Emela/LayoutCache.lean#L40)
- [`Emela.LayoutCache.bounds`](../Emela/LayoutCache.lean#L51)
- [`Emela.LayoutCache.suffix`](../Emela/LayoutCache.lean#L61)
- [`Emela.LayoutCache.after_skip`](../Emela/LayoutCache.lean#L78)
- [`Emela.LayoutCache.agrees`](../Emela/LayoutCache.lean#L100)
- [`Emela.LayoutCache.newlines`](../Emela/LayoutCache.lean#L115)
- [`Emela.LayoutCache.remaining`](../Emela/LayoutCache.lean#L131)
- [`Emela.LayoutCache.skipped_bound`](../Emela/LayoutCache.lean#L158)

### 実装との照合

- emela-syntax の lex_with と Lean の参照規則・位置再利用・再走査で7,580例の改行を照合。トークン連結、ensure 有効・無効、全二項演算子、補間、コメント、空行、LF・CRLF、エラー集合、末尾を含む。 [`tests/LayoutOracle.lean`](../tests/LayoutOracle.lean#L50) · [`tests/layout.rs`](../tests/layout.rs#L5) · [`tools/targets.py`](../tools/targets.py#L181)

## keywords

**予約語・文脈キーワード・将来予約される語の区別**　抽出

仕様とRustから別々に語を抽出。0.29系のensure有効・無効の双方で任意の単語を扱う。警告の表示位置は範囲外。

### 仕様

- [`[kw.reserved]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/03-keywords.md#L5)　3.1 Reserved words
- [`[kw.contextual]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/03-keywords.md#L19)　3.2 Contextual keywords
- [`[kw.future]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/03-keywords.md#L33)　3.3 Reserved for the future

### 実装

- [`crates/emela-syntax/src/lexer/name.rs:35`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer/name.rs#L35)
- [`crates/emela-syntax/src/validation.rs:43`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/validation.rs#L43)

### 定理

- [`Emela.Frontend.keyword_tables`](../Emela/Frontend.lean#L17)
- [`Emela.Frontend.all_words`](../Emela/Frontend.lean#L23)
- [`Emela.Frontend.contextual_never_reserved`](../Emela/Frontend.lean#L30)

### 実装との照合

- 診断番号とコマンドの成否を固定コンパイラで確認。E4108は現行の挙動を検出する例。 [`tools/targets.py`](../tools/targets.py#L402)

## precedence

**二項演算子の結合順と比較の連鎖禁止**　抽出

表の順位3〜8とPratt法の右辺のしきい値、連鎖判定。構文木全体やエラー回復は範囲外。

### 仕様

- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators

### 実装

- [`crates/emela-syntax/src/parser/grammar/expressions.rs:512`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/expressions.rs#L512)
- [`crates/emela-syntax/src/parser/grammar/expressions.rs:525`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/expressions.rs#L525)

### 定理

- [`Emela.Frontend.binding_power`](../Emela/Frontend.lean#L37)
- [`Emela.Frontend.rhs_tighter`](../Emela/Frontend.lean#L41)
- [`Emela.Frontend.same_rank_returns`](../Emela/Frontend.lean#L48)
- [`Emela.Frontend.comparison_guard`](../Emela/Frontend.lean#L52)
- [`Emela.Frontend.chained_comparison`](../Emela/Frontend.lean#L56)

### 実装との照合

- Rustのemela-syntaxで14演算子の1〜4個の列を全列挙。41,370件の木と比較連鎖の有無を照合。 [`tests/parse.rs`](../tests/parse.rs#L20) · [`tests/PrattOracle.lean`](../tests/PrattOracle.lean#L8) · [`tools/targets.py`](../tools/targets.py#L193)
- 診断番号とコマンドの成否を固定コンパイラで確認。E4108は現行の挙動を検出する例。 [`tools/targets.py`](../tools/targets.py#L402)

## pratt

**すべての二項演算列の解析、比較の連鎖、構文木の一意性**　抽出＋モデル

解析済みの項と順位3〜8の二項演算子を交互に並べた列。全消費、順序、結合、E1106の有無、適格な木の往復を証明。字句の誤り、項の欠落、型検査は含まない。

### 仕様

- [`[grammar.expr]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L150)　17.5 Expressions
- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators

### 実装

- [`crates/emela-syntax/src/parser/grammar/expressions.rs:525`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/expressions.rs#L525)
- [`crates/emela-syntax/src/parser/grammar/expressions.rs:512`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/expressions.rs#L512)
- [`crates/emela-syntax/src/lib.rs:102`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lib.rs#L102)

### 定理

- [`Emela.Pratt.atom_ready`](../Emela/Pratt.lean#L75)
- [`Emela.Pratt.comparison_rank`](../Emela/Pratt.lean#L78)
- [`Emela.Pratt.left_guard`](../Emela/Pratt.lean#L82)
- [`Emela.Pratt.ready_again`](../Emela/Pratt.lean#L95)
- [`Emela.Pratt.done`](../Emela/Pratt.lean#L110)
- [`Emela.Pratt.combine`](../Emela/Pratt.lean#L114)
- [`Emela.Pratt.climb_correct`](../Emela/Pratt.lean#L134)
- [`Emela.Pratt.parse_correct`](../Emela/Pratt.lean#L163)
- [`Emela.Pratt.stop_now`](../Emela/Pratt.lean#L183)
- [`Emela.Pratt.right_ends`](../Emela/Pratt.lean#L195)
- [`Emela.Pratt.replay`](../Emela/Pratt.lean#L208)
- [`Emela.Pratt.roundtrip`](../Emela/Pratt.lean#L240)
- [`Emela.Pratt.unique`](../Emela/Pratt.lean#L250)
- [`Emela.Pratt.tokens_append`](../Emela/Pratt.lean#L256)
- [`Emela.Pratt.linear_head_tail`](../Emela/Pratt.lean#L261)
- [`Emela.Pratt.tokens_injective`](../Emela/Pratt.lean#L267)
- [`Emela.Pratt.split_exact`](../Emela/Pratt.lean#L279)
- [`Emela.Pratt.accepted_iff`](../Emela/Pratt.lean#L286)

### 実装との照合

- Rustのemela-syntaxで14演算子の1〜4個の列を全列挙。41,370件の木と比較連鎖の有無を照合。 [`tests/parse.rs`](../tests/parse.rs#L20) · [`tests/PrattOracle.lean`](../tests/PrattOracle.lean#L8) · [`tools/targets.py`](../tools/targets.py#L193)
- IntとInt64で3演算子の組合せ250件。3ターゲットで値と2つの読出しの順番を比較。 [`tools/targets.py`](../tools/targets.py#L271) · [`tests/PipelineOracle.lean`](../tests/PipelineOracle.lean#L11)

## numerals

**10進・16進・2進の整数表記から値と5つの型の範囲判定まで**　抽出＋モデル

整数トークン候補の全文字列。区切りの除去、桁の重み、i128の途中の桁あふれ、パターンの負号を扱う。式の単項マイナスは後段。周囲の文字との最長一致やRust標準ライブラリの内部は含めない。

### 仕様

- [`[grammar.lex]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L11)　17.2 Lexical grammar
- [`[lex.literal]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L39)　2.4 Literals
- [`[grammar.pattern]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L224)　17.6 Patterns
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers

### 実装

- [`crates/emela-syntax/src/lexer.rs:304`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer.rs#L304)
- [`crates/emela-syntax/src/lexer.rs:414`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer.rs#L414)
- [`crates/emela-resolve/src/hir.rs:310`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/hir.rs#L310)
- [`crates/emela-resolve/src/resolve/lower/exprs.rs:114`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/resolve/lower/exprs.rs#L114)
- [`crates/emela-resolve/src/resolve/lower/exprs.rs:1709`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/resolve/lower/exprs.rs#L1709)
- [`crates/emela-types/src/body.rs:2001`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body.rs#L2001)

### 定理

- [`Emela.Numerals.alphabet`](../Emela/Numerals.lean#L34)
- [`Emela.Numerals.radix_exact`](../Emela/Numerals.lean#L37)
- [`Emela.Numerals.token_iff`](../Emela/Numerals.lean#L39)
- [`Emela.Numerals.split_valid`](../Emela/Numerals.lean#L42)
- [`Emela.Numerals.restore`](../Emela/Numerals.lean#L56)
- [`Emela.Numerals.grammar_iff`](../Emela/Numerals.lean#L60)
- [`Emela.Numerals.strip_exact`](../Emela/Numerals.lean#L72)
- [`Emela.Numerals.checked_exact`](../Emela/Numerals.lean#L125)
- [`Emela.Numerals.conversion`](../Emela/Numerals.lean#L148)
- [`Emela.Numerals.read_iff`](../Emela/Numerals.lean#L159)
- [`Emela.Numerals.accepts`](../Emela/Numerals.lean#L181)
- [`Emela.Numerals.minus_position`](../Emela/Numerals.lean#L193)

### 実装との照合

- 候補の字句分類、HIRの値、5型の範囲判定を両符号で照合。12文字から長さ1〜4の全列と各基数の境界値。整数型のタグを縮小し、int_literal_fitsは原文を使う。 [`tools/targets.py`](../tools/targets.py#L156) · [`tests/numerals.rs`](../tests/numerals.rs#L19) · [`tests/NumeralOracle.lean`](../tests/NumeralOracle.lean#L11)
- 2進・10進・16進混在の添字に対する32例を3ターゲットで実行。2演算子の25通り、配列・添字・各分岐の失敗と零除算。評価順と終了値、両出力を照合。boundsの有効化はLean側だけ。 [`tools/targets.py`](../tools/targets.py#L491) · [`tests/index.emel`](../tests/index.emel#L5) · [`tests/IndexOracle.lean`](../tests/IndexOracle.lean#L13)

## int-spelling

**Int の値を例に書くとき、最小値だけを減算で表すと全範囲を正確に復元できる**　抽出＋モデル

十進の数字を復号した後の値について、負号の前に絶対値を検査。最小値に限り -2147483647 から 1 を引く。文字列生成や構文解析全体は対象外。

### 仕様

- [`[lex.literal]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L39)　2.4 Literals
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers
- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-types/src/body.rs:2001`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body.rs#L2001)
- [`crates/emela-core/src/opt/reduce/fold.rs:152`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/fold.rs#L152)

### 定理

- [`Emela.IntSpelling.direct_iff`](../Emela/IntSpelling.lean#L12)
- [`Emela.IntSpelling.exception_iff`](../Emela/IntSpelling.lean#L17)
- [`Emela.IntSpelling.minimum`](../Emela/IntSpelling.lean#L31)
- [`Emela.IntSpelling.exact_range`](../Emela/IntSpelling.lean#L36)

### 実装との照合

- 診断番号とコマンドの成否を固定コンパイラで確認。E4108は現行の挙動を検出する例。 [`tools/targets.py`](../tools/targets.py#L402)
- 3ターゲットで整数5型の309組を計算。0で割る組は行内で印に置き換え、Intの除算と剰余の欠陥は別プロセスで実行。 [`tools/targets.py`](../tools/targets.py#L242) · [`tools/targets.py`](../tools/targets.py#L26) · [`tests/Oracle.lean`](../tests/Oracle.lean#L26) · [`tests/main.emel`](../tests/main.emel#L83)

## literals

**整数リテラルの5型の境界と符号反転の順序**　抽出

デコード済み整数と失敗を入力とする。文字列からの変換、型推論、診断文の構築は含まない。

### 仕様

- [`[lex.literal]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L39)　2.4 Literals
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers

### 実装

- [`crates/emela-types/src/body.rs:2001`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body.rs#L2001)

### 定理

- [`Emela.Frontend.exact_limits`](../Emela/Frontend.lean#L78)
- [`Emela.Frontend.literal_fits`](../Emela/Frontend.lean#L81)
- [`Emela.Frontend.no_reinterpretation`](../Emela/Frontend.lean#L85)
- [`Emela.Frontend.int_min_literal`](../Emela/Frontend.lean#L90)

### 実装との照合

- 候補の字句分類、HIRの値、5型の範囲判定を両符号で照合。12文字から長さ1〜4の全列と各基数の境界値。整数型のタグを縮小し、int_literal_fitsは原文を使う。 [`tools/targets.py`](../tools/targets.py#L156) · [`tests/numerals.rs`](../tests/numerals.rs#L19) · [`tests/NumeralOracle.lean`](../tests/NumeralOracle.lean#L11)
- 診断番号とコマンドの成否を固定コンパイラで確認。E4108は現行の挙動を検出する例。 [`tools/targets.py`](../tools/targets.py#L402)

## integer-constraints

**型変数をまとめた後の整数リテラル制約と、型照合の失敗で元の制約に戻る条件**　抽出＋モデル

型変数の同値類と整数制約の表を対象とする。成功中は同値類が大きくなる。新しいリテラルの変数を割り当てない結合列に限る。値の束縛や効果集合は含めない。

### 仕様

- [`[type.inference]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L59)　9.3 Annotations and inference in declarations
- [`[type.rules]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L89)　9.4 Typing rules
- [`[lex.literal]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L39)　2.4 Literals
- [`[data.basic]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L15)　5.2 Basic types

### 実装

- [`crates/emela-types/src/infer.rs:435`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L435)
- [`crates/emela-types/src/infer.rs:442`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L442)
- [`crates/emela-types/src/infer.rs:897`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L897)
- [`crates/emela-types/src/ty.rs:105`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/ty.rs#L105)

### 定理

- [`Emela.IntegerVars.member_iff`](../Emela/IntegerVars.lean#L20)
- [`Emela.IntegerVars.coarser_trans`](../Emela/IntegerVars.lean#L24)
- [`Emela.IntegerVars.inherit_mark`](../Emela/IntegerVars.lean#L27)
- [`Emela.IntegerVars.record_iff`](../Emela/IntegerVars.lean#L32)
- [`Emela.IntegerVars.committed`](../Emela/IntegerVars.lean#L51)
- [`Emela.IntegerVars.old_marks`](../Emela/IntegerVars.lean#L116)
- [`Emela.IntegerVars.rollback_safe_iff`](../Emela/IntegerVars.lean#L127)

### 実装との照合

- 公開InferCtxで3変数、整数制約の8通り、1〜3回の結合の全6,552列。成功と失敗の両方で代表、整数制約、次のBool判定を現行版・候補版と照合。 [`tests/unions.rs`](../tests/unions.rs#L6) · [`tests/UnionOracle.lean`](../tests/UnionOracle.lean#L14) · [`tools/candidates.py`](../tools/candidates.py#L86)

## integer-rollback

**型照合の取り消し後に整数制約だけが残り、後続のBoolとの照合に失敗する**　反例

同順位ではena 0.14.4の既定どおり右を代表にする。タプル後半の不一致で失敗した後の状態と診断を比較。正しいプログラムの誤拒否までは示していない。

### 仕様

- [`[type.inference]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L59)　9.3 Annotations and inference in declarations
- [`[type.rules]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L89)　9.4 Typing rules
- [`[lex.literal]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L39)　2.4 Literals
- [`[fn.if]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L78)　6.4 if
- [`[data.tuple]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L85)　5.5 Tuples
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-types/src/infer.rs:706`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L706)
- [`crates/emela-types/src/infer.rs:916`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L916)
- [`crates/emela-types/src/infer.rs:1084`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L1084)
- [`crates/emela-types/src/infer.rs:829`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L829)
- [`crates/emela-types/src/ty.rs:128`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/ty.rs#L128)
- [`crates/emela-types/src/body.rs:1461`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body.rs#L1461)
- [`crates/emela-types/src/body.rs:1857`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body.rs#L1857)

### 定理

- [`Emela.IntegerVars.leak_iff`](../Emela/IntegerVars.lean#L65)
- [`Emela.IntegerVars.restored_iff`](../Emela/IntegerVars.lean#L72)
- [`Emela.IntegerVars.order_sensitive`](../Emela/IntegerVars.lean#L98)

### 実装との照合

- 公開InferCtxで3変数、整数制約の8通り、1〜3回の結合の全6,552列。成功と失敗の両方で代表、整数制約、次のBool判定を現行版・候補版と照合。 [`tests/unions.rs`](../tests/unions.rs#L6) · [`tests/UnionOracle.lean`](../tests/UnionOracle.lean#L14) · [`tools/candidates.py`](../tools/candidates.py#L86)
- CLIで枝の入替えと対照例を含む4例のE3001の発生行を検査。現行版と候補版でemela-typesの公式テストも実行。 [`tests/rollback.emel`](../tests/rollback.emel#L6) · [`tools/candidates.py`](../tools/candidates.py#L52) · [`tools/candidates.py`](../tools/candidates.py#L44) · [`candidates/integer-rollback.diff`](../candidates/integer-rollback.diff#L14)

## integer-alternative

**型変数をまとめるたびに整数の印を追加しなくても、成功後の判定を保ち、取り消すと元に戻る**　修正候補

元の整数変数の印と同値類を参照する。予約された変数だけの結合が対象。試行中に新しい変数を割り当てる処理や他の補助表の整合性は別途確認する。

### 仕様

- [`[type.inference]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L59)　9.3 Annotations and inference in declarations
- [`[type.rules]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L89)　9.4 Typing rules
- [`[lex.literal]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L39)　2.4 Literals
- [`[data.basic]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L15)　5.2 Basic types

### 実装

- [`crates/emela-types/src/infer.rs:442`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L442)
- [`crates/emela-types/src/infer.rs:916`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L916)
- [`crates/emela-types/src/infer.rs:618`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L618)
- [`crates/emela-types/src/infer.rs:664`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L664)

### 定理

- [`Emela.IntegerVars.no_duplicates`](../Emela/IntegerVars.lean#L143)
- [`Emela.IntegerVars.candidate`](../Emela/IntegerVars.lean#L154)

### 実装との照合

- 公開InferCtxで3変数、整数制約の8通り、1〜3回の結合の全6,552列。成功と失敗の両方で代表、整数制約、次のBool判定を現行版・候補版と照合。 [`tests/unions.rs`](../tests/unions.rs#L6) · [`tests/UnionOracle.lean`](../tests/UnionOracle.lean#L14) · [`tools/candidates.py`](../tools/candidates.py#L86)
- CLIで枝の入替えと対照例を含む4例のE3001の発生行を検査。現行版と候補版でemela-typesの公式テストも実行。 [`tests/rollback.emel`](../tests/rollback.emel#L6) · [`tools/candidates.py`](../tools/candidates.py#L52) · [`tools/candidates.py`](../tools/candidates.py#L44) · [`candidates/integer-rollback.diff`](../candidates/integer-rollback.diff#L14)

## union-trace

**代表の優先順位と同値類の変化を追跡し、現行版と修正候補の判定を比較**　抽出＋モデル

任意の有限な結合列を、代表への写像と自然数の順位で表す。経路圧縮の内部、順位の上限や型変数の割当上限は扱わない。

### 仕様

- [`[type.inference]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L59)　9.3 Annotations and inference in declarations
- [`[type.rules]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L89)　9.4 Typing rules
- [`[lex.literal]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L39)　2.4 Literals
- [`[data.tuple]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L85)　5.5 Tuples

### 実装

- [`crates/emela-types/src/infer.rs:897`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L897)
- [`crates/emela-types/src/infer.rs:1084`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L1084)
- [`crates/emela-types/src/infer.rs:454`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/infer.rs#L454)
- [`crates/emela-types/src/ty.rs:128`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/ty.rs#L128)

### 定理

- [`Emela.Unions.chooses_root`](../Emela/Unions.lean#L32)
- [`Emela.Unions.merge_classes`](../Emela/Unions.lean#L37)
- [`Emela.Unions.preserves_classes`](../Emela/Unions.lean#L41)
- [`Emela.Unions.root_wins`](../Emela/Unions.lean#L45)
- [`Emela.Unions.canonical`](../Emela/Unions.lean#L55)
- [`Emela.Unions.trace`](../Emela/Unions.lean#L70)
- [`Emela.Unions.initial_trace`](../Emela/Unions.lean#L82)
- [`Emela.Unions.primitive_after_commit`](../Emela/Unions.lean#L86)
- [`Emela.Unions.lockstep`](../Emela/Unions.lean#L95)
- [`Emela.Unions.decision`](../Emela/Unions.lean#L103)

### 実装との照合

- 公開InferCtxで3変数、整数制約の8通り、1〜3回の結合の全6,552列。成功と失敗の両方で代表、整数制約、次のBool判定を現行版・候補版と照合。 [`tests/unions.rs`](../tests/unions.rs#L6) · [`tests/UnionOracle.lean`](../tests/UnionOracle.lean#L14) · [`tools/candidates.py`](../tools/candidates.py#L86)

## rows

**エラー集合と必要な効果の健全性、ガード付きescape**　モデル

Bool式、タグ単位のハンドラ、ガード、名前による供給を扱う。多相、能力の持ち出し、複数アームの被覆判定は含まない。

### 仕様

- [`[type.rules]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L89)　9.4 Typing rules
- [`[error.escape]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L43)　7.3 escape
- [`[error.fail]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L20)　7.2 fail
- [`[error.defect]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L148)　7.5 defect
- [`[effect.with]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L109)　8.3 with

### 実装

- [`crates/emela-types/src/body/errors.rs:278`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/errors.rs#L278)
- [`crates/emela-types/src/body/errors.rs:1833`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/errors.rs#L1833)
- [`crates/emela-types/src/body/effects.rs:319`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/effects.rs#L319)
- [`crates/emela-lir/src/from_core/pat.rs:106`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/from_core/pat.rs#L106)

### 定理

- [`Emela.Rows.missing_not_installed`](../Emela/Rows.lean#L89)
- [`Emela.Rows.sound`](../Emela/Rows.lean#L99)
- [`Emela.Rows.closed_no_signal`](../Emela/Rows.lean#L167)
- [`Emela.Rows.handled`](../Emela/Rows.lean#L171)
- [`Emela.Rows.guard_may_decline`](../Emela/Rows.lean#L177)
- [`Emela.Rows.wildcard_boundary`](../Emela/Rows.lean#L181)

### 実装との照合

- 2重のハンドラを開き内側で失敗。3ターゲットで逆順の解放とガードを通過した後の捕捉を確認。 [`tests/library.emel`](../tests/library.emel#L26) · [`tools/targets.py`](../tools/targets.py#L601)

## supply-form

**ハンドラを開くときに丸括弧が必要となる条件**　抽出＋モデル

名前解決後の条件式を抽出。空の丸括弧を補うモデルは、引数が不要な宣言だけを扱う。

### 仕様

- [`[effect.with]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L109)　8.3 with
- [`[effect.layer]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L277)　8.5 layer
- [`[effect.handler]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L189)　8.4 handler

### 実装

- [`crates/emela-types/src/decl/layer.rs:349`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/decl/layer.rs#L349)
- [`crates/emela-types/src/body/with.rs:527`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/with.rs#L527)

### 定理

- [`Emela.Supplies.handler_rule`](../Emela/Supplies.lean#L16)
- [`Emela.Supplies.no_parens_iff`](../Emela/Supplies.lean#L20)
- [`Emela.Supplies.insert_empty`](../Emela/Supplies.lean#L41)

### 実装との照合

- 2重のハンドラを開き内側で失敗。3ターゲットで逆順の解放とガードを通過した後の捕捉を確認。 [`tests/library.emel`](../tests/library.emel#L26) · [`tools/targets.py`](../tools/targets.py#L601)

## match-guards

**ガード付きの分岐を除いた網羅性、先に覆われた分岐の警告、例の上限**　抽出＋モデル

型に対して正しい被覆判定を使う場合。テスト結果が真なら、どんなガード結果でも選択可能な分岐がある。ガードの停止性、例の表示順、診断位置は扱わない。

### 仕様

- [`[fn.match]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L100)　6.5 match and patterns
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-types/src/exhaustiveness.rs:216`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L216)
- [`crates/emela-types/src/exhaustiveness.rs:226`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L226)
- [`crates/emela-types/src/exhaustiveness.rs:152`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L152)
- [`crates/emela-types/src/exhaustiveness.rs:338`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L338)

### 定理

- [`Emela.Matching.eligible`](../Emela/Matching.lean#L33)
- [`Emela.Matching.useful_iff`](../Emela/Matching.lean#L37)
- [`Emela.Matching.exhaustive_iff`](../Emela/Matching.lean#L59)
- [`Emela.Matching.first_exists`](../Emela/Matching.lean#L67)
- [`Emela.Matching.scan`](../Emela/Matching.lean#L86)
- [`Emela.Matching.redundant_iff`](../Emela/Matching.lean#L95)
- [`Emela.Matching.no_guard_shadow`](../Emela/Matching.lean#L103)
- [`Emela.Matching.witnesses`](../Emela/Matching.lean#L123)
- [`Emela.Matching.cap_ok`](../Emela/Matching.lean#L138)
- [`Emela.Matching.truncation`](../Emela/Matching.lean#L140)

### 実装との照合

- emela-typesの公開check_matchで9,717列の網羅性と重複警告を照合。例の上限と非公開の4候補が1つの _ になることも確認。 [`tests/matches.rs`](../tests/matches.rs#L63) · [`tests/MatchOracle.lean`](../tests/MatchOracle.lean#L36) · [`tools/targets.py`](../tools/targets.py#L89)

## hidden-examples

**外部の不透明型の欠けたコンストラクタを隠し、重複を除いても未網羅の判定を保つ**　抽出＋モデル

1列の引数なしのタグを表示する段階をモデル化。上限適用後の例を順に処理する。網羅性探索自体や入れ子の表示は対象外。

### 仕様

- [`[fn.match]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L100)　6.5 match and patterns
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-types/src/exhaustiveness.rs:457`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L457)
- [`crates/emela-types/src/exhaustiveness.rs:234`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L234)
- [`crates/emela-types/src/exhaustiveness/coverage.rs:117`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness/coverage.rs#L117)

### 定理

- [`Emela.HiddenExamples.membership`](../Emela/HiddenExamples.lean#L11)
- [`Emela.HiddenExamples.dedup`](../Emela/HiddenExamples.lean#L22)
- [`Emela.HiddenExamples.no_repeats`](../Emela/HiddenExamples.lean#L35)
- [`Emela.HiddenExamples.visible_iff`](../Emela/HiddenExamples.lean#L38)
- [`Emela.HiddenExamples.wildcard_iff`](../Emela/HiddenExamples.lean#L48)
- [`Emela.HiddenExamples.preserves_empty`](../Emela/HiddenExamples.lean#L59)
- [`Emela.HiddenExamples.bounded`](../Emela/HiddenExamples.lean#L68)

### 実装との照合

- emela-typesの公開check_matchで9,717列の網羅性と重複警告を照合。例の上限と非公開の4候補が1つの _ になることも確認。 [`tests/matches.rs`](../tests/matches.rs#L63) · [`tests/MatchOracle.lean`](../tests/MatchOracle.lean#L36) · [`tools/targets.py`](../tools/targets.py#L89)

## binding-const

**束縛の定数を出現ごとに E3108 で示し、失敗し得るパターンでは全体に一度だけ出す**　抽出＋モデル

型エラーの有無、網羅性の結果、名前解決済みの定数の出現位置列を入力とする。以前との違いは型と網羅性が通った定数を含む束縛に限る。位置列の収集や型判定自体は対象外。

### 仕様

- [`[data.const]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L91)　5.6 const
- [`[fn.block]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L51)　6.3 Blocks and bindings
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-types/src/body.rs:891`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body.rs#L891)
- [`crates/emela-types/src/body.rs:909`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body.rs#L909)
- [`crates/emela-types/src/check.rs:498`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/check.rs#L498)
- [`crates/emela-types/src/check.rs:505`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/check.rs#L505)
- [`crates/emela-types/src/diagnostic.rs:179`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/diagnostic.rs#L179)
- [`crates/emela-driver/src/diagnostic/types.rs:436`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/types.rs#L436)
- [`crates/emela-driver/src/diagnostic/code.rs:120`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/code.rs#L120)

### 定理

- [`Emela.BindingCheck.whole_iff`](../Emela/BindingCheck.lean#L10)
- [`Emela.BindingCheck.location_iff`](../Emela/BindingCheck.lean#L14)
- [`Emela.BindingCheck.no_secondary_errors`](../Emela/BindingCheck.lean#L19)
- [`Emela.BindingCheck.accepted_iff`](../Emela/BindingCheck.lean#L22)
- [`Emela.BindingCheck.all_occurrences`](../Emela/BindingCheck.lean#L26)
- [`Emela.BindingCheck.changed_iff`](../Emela/BindingCheck.lean#L38)
- [`Emela.BindingCheck.registered`](../Emela/BindingCheck.lean#L43)

### 実装との照合

- 同じ定数が2回現れる組を含む3つの束縛と有効なmatchで、E3108の4範囲と標準エラー・JSONの一致を確認。 [`tools/diagnostic_checks.py`](../tools/diagnostic_checks.py#L29) · [`tests/bindings.emel`](../tests/bindings.emel#L7)

## match-matrix

**任意個の列挙型の組に対するパターン行列の特殊化と網羅性**　モデル

各列は引数のない有限個のコンストラクタとワイルドカード。未使用コンストラクタの既定行の共有も扱う。再帰型や任意の内部フィールドと診断文は範囲外。

### 仕様

- [`[data.enum]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L63)　5.4 enum
- [`[data.tuple]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L85)　5.5 Tuples
- [`[fn.match]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L100)　6.5 match and patterns

### 実装

- [`crates/emela-types/src/exhaustiveness.rs:268`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L268)
- [`crates/emela-types/src/exhaustiveness.rs:427`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L427)
- [`crates/emela-types/src/exhaustiveness.rs:344`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L344)
- [`crates/emela-types/src/exhaustiveness.rs:385`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L385)

### 定理

- [`Emela.Matrix.all_wild`](../Emela/Matrix.lean#L28)
- [`Emela.Matrix.missing_default`](../Emela/Matrix.lean#L50)
- [`Emela.Matrix.miss_iff`](../Emela/Matrix.lean#L69)
- [`Emela.Matrix.choice`](../Emela/Matrix.lean#L98)
- [`Emela.Matrix.correct`](../Emela/Matrix.lean#L112)
- [`Emela.Matrix.total`](../Emela/Matrix.lean#L145)

### 実装との照合

- emela-typesの公開check_matchで9,717列の網羅性と重複警告を照合。例の上限と非公開の4候補が1つの _ になることも確認。 [`tests/matches.rs`](../tests/matches.rs#L63) · [`tests/MatchOracle.lean`](../tests/MatchOracle.lean#L36) · [`tools/targets.py`](../tools/targets.py#L89)

## match-lists

**リストの長さの全域を有限個の代表で判定できる条件**　抽出＋モデル

要素部分が変数かワイルドカードの場合の固定長と前方一致。任意の長さ、末尾クラスと切替点を検証。要素型には値が1つ以上あると仮定。

### 仕様

- [`[fn.match]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L100)　6.5 match and patterns
- [`[api.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L29)　List (`core/list.emel`)

### 実装

- [`crates/emela-types/src/exhaustiveness.rs:344`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L344)
- [`crates/emela-types/src/exhaustiveness.rs:385`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L385)
- [`crates/emela-types/src/exhaustiveness.rs:355`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L355)

### 定理

- [`Emela.ListPatterns.covered`](../Emela/ListPatterns.lean#L28)
- [`Emela.ListPatterns.collapse`](../Emela/ListPatterns.lean#L41)
- [`Emela.ListPatterns.boundary`](../Emela/ListPatterns.lean#L49)
- [`Emela.ListPatterns.exact`](../Emela/ListPatterns.lean#L57)
- [`Emela.ListPatterns.all_lists`](../Emela/ListPatterns.lean#L74)

### 実装との照合

- emela-typesの公開check_matchで9,717列の網羅性と重複警告を照合。例の上限と非公開の4候補が1つの _ になることも確認。 [`tests/matches.rs`](../tests/matches.rs#L63) · [`tests/MatchOracle.lean`](../tests/MatchOracle.lean#L36) · [`tools/targets.py`](../tools/targets.py#L89)

## match-literals

**リテラルとその他の値の分割は未記載の値があるときに完全**　抽出＋モデル

等値関係を持つ値の1列。受理した場合の網羅性、逆向きには未記載の値を仮定。NaNや実行時にしか値が分からない定数は含まない。

### 仕様

- [`[fn.match]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L100)　6.5 match and patterns
- [`[data.basic]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L15)　5.2 Basic types

### 実装

- [`crates/emela-types/src/exhaustiveness.rs:367`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L367)
- [`crates/emela-types/src/exhaustiveness.rs:385`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L385)
- [`crates/emela-types/src/exhaustiveness/coverage.rs:42`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness/coverage.rs#L42)

### 定理

- [`Emela.Scalars.literal_partition`](../Emela/Scalars.lean#L28)
- [`Emela.Scalars.opaque_iff`](../Emela/Scalars.lean#L49)
- [`Emela.Scalars.concrete_value`](../Emela/Scalars.lean#L60)
- [`Emela.Scalars.opaque_sound`](../Emela/Scalars.lean#L64)
- [`Emela.Scalars.concrete_complete`](../Emela/Scalars.lean#L71)

### 実装との照合

- emela-typesの公開check_matchで9,717列の網羅性と重複警告を照合。例の上限と非公開の4候補が1つの _ になることも確認。 [`tests/matches.rs`](../tests/matches.rs#L63) · [`tests/MatchOracle.lean`](../tests/MatchOracle.lean#L36) · [`tools/targets.py`](../tools/targets.py#L89)

## byte-match

**UInt8の全256値を書いても、その他の値があるとしてE3102になる**　反例

値による網羅性と保守的な実装判定を比較。256個の値を列挙し、末尾のワイルドカードの有無も扱う。有限型を列挙する判定は比較用の定義。

### 仕様

- [`[fn.match]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L100)　6.5 match and patterns
- [`[data.basic]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L15)　5.2 Basic types
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-types/src/exhaustiveness.rs:367`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L367)
- [`crates/emela-types/src/exhaustiveness.rs:378`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L378)
- [`crates/emela-types/src/exhaustiveness/coverage.rs:42`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness/coverage.rs#L42)

### 定理

- [`Emela.Scalars.enumerated`](../Emela/Scalars.lean#L92)
- [`Emela.Scalars.phantom`](../Emela/Scalars.lean#L98)
- [`Emela.Scalars.unreachable_wildcard`](../Emela/Scalars.lean#L104)
- [`Emela.Scalars.byte_gap`](../Emela/Scalars.lean#L115)

### 実装との照合

- emela-typesの公開check_matchで9,717列の網羅性と重複警告を照合。例の上限と非公開の4候補が1つの _ になることも確認。 [`tests/matches.rs`](../tests/matches.rs#L63) · [`tests/MatchOracle.lean`](../tests/MatchOracle.lean#L36) · [`tools/targets.py`](../tools/targets.py#L89)
- UInt8で255個・256個の分岐と末尾のワイルドカード有無を実際のCLIで比較。10種類の設定と安定化済み・未登録のフラグも検査。 [`tools/targets.py`](../tools/targets.py#L103) · [`tools/targets.py`](../tools/targets.py#L111)

## finite-match

**全値を作らずに有限型の1列の網羅性と重複を正しく判定**　修正候補

Fin nの等値パターンとワイルドカード。記載済みの相異なる値の個数のみで未記載の値の有無を判定し、全列挙と同値。現行の整数判定には未適用。

### 仕様

- [`[fn.match]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L100)　6.5 match and patterns
- [`[data.basic]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L15)　5.2 Basic types
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-types/src/exhaustiveness.rs:367`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L367)
- [`crates/emela-types/src/exhaustiveness.rs:378`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/exhaustiveness.rs#L378)

### 定理

- [`Emela.FinitePatterns.nodup`](../Emela/FinitePatterns.lean#L19)
- [`Emela.FinitePatterns.present`](../Emela/FinitePatterns.lean#L32)
- [`Emela.FinitePatterns.fresh_iff`](../Emela/FinitePatterns.lean#L46)
- [`Emela.FinitePatterns.remaining`](../Emela/FinitePatterns.lean#L72)
- [`Emela.FinitePatterns.correct`](../Emela/FinitePatterns.lean#L85)
- [`Emela.FinitePatterns.same_as_enumeration`](../Emela/FinitePatterns.lean#L94)
- [`Emela.FinitePatterns.exact`](../Emela/FinitePatterns.lean#L99)
- [`Emela.FinitePatterns.all_literals`](../Emela/FinitePatterns.lean#L104)

### 実装との照合

- 修正候補を256個のコンストラクタを持つ列挙型でのRustのcheck_matchと比較。最後の値、重複、ガードとワイルドカードを含む8例。現行のUInt8の分類とは別。 [`tests/MatchOracle.lean`](../tests/MatchOracle.lean#L53) · [`tests/matches.rs`](../tests/matches.rs#L53)

## feature-flags

**実験機能を有効にする設定とフラグ、W2304・W2305の条件**　抽出＋モデル

設定1項目とフラグ有無のモデル。機能の段階はRustから抽出。TOML構文解析、依存先への伝播、同じ警告の回数は含めない。

### 仕様

- [`[intro.experimental]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/01-principles.md#L35)　1.5 Experimental features
- [`[module.pome]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L155)　4.7 Pome
- [`[pome.manifest]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/pome.md#L5)　Pome.toml
- [`[cmd.build]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L5)　emela check, build, run
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-driver/src/project/experimental.rs:50`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/experimental.rs#L50)
- [`crates/emela-driver/src/project/experimental.rs:141`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/experimental.rs#L141)
- [`crates/emela-driver/src/project/experimental.rs:210`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/experimental.rs#L210)
- [`crates/emela-syntax/src/lib.rs:23`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lib.rs#L23)

### 定理

- [`Emela.Features.flags_only_add`](../Emela/Features.lean#L25)
- [`Emela.Features.invalid_key_and_value`](../Emela/Features.lean#L30)
- [`Emela.Features.switch_effect`](../Emela/Features.lean#L34)
- [`Emela.Features.removed`](../Emela/Features.lean#L40)
- [`Emela.Features.listed`](../Emela/Features.lean#L45)

### 実装との照合

- UInt8で255個・256個の分岐と末尾のワイルドカード有無を実際のCLIで比較。10種類の設定と安定化済み・未登録のフラグも検査。 [`tools/targets.py`](../tools/targets.py#L103) · [`tools/targets.py`](../tools/targets.py#L111)

## unsigned-stage

**仕様の実験機能表にあるunsigned-intが実装では既に常時有効**　版による差

固定時点の2つの表を比較。実装と採択済み提案では0.30で安定化する扱い。現行リリースと開発中の言語版の同一性は仮定しない。

### 仕様

- [`[intro.experimental]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/01-principles.md#L35)　1.5 Experimental features
- [`[data.basic]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L15)　5.2 Basic types
- [`[cmd.build]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L5)　emela check, build, run
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-driver/src/project/experimental.rs:65`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/experimental.rs#L65)
- [`crates/emela-resolve/src/lib.rs:56`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/lib.rs#L56)
- [`crates/emela-resolve/src/lib.rs:63`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/lib.rs#L63)

### 定理

- [`Emela.Features.unsigned_always_on`](../Emela/Features.lean#L64)

### 実装との照合

- UInt8で255個・256個の分岐と末尾のワイルドカード有無を実際のCLIで比較。10種類の設定と安定化済み・未登録のフラグも検査。 [`tools/targets.py`](../tools/targets.py#L103) · [`tools/targets.py`](../tools/targets.py#L111)

## markup-stage

**仕様の実験機能で実装のスイッチにないものは安定化済みの unsigned-int と未登録の markup**　版による差

仕様と機能表を比較し、設定値とフラグごとの有効化と W2304 を判定。E1501〜E1503 は診断表で別途照合。マークアップの構文や意味は未検証。

### 仕様

- [`[intro.experimental]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/01-principles.md#L35)　1.5 Experimental features
- [`[fn.markup]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L335)　6.11 Markup
- [`[cmd.build]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L5)　emela check, build, run
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-driver/src/project/experimental.rs:50`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/experimental.rs#L50)
- [`crates/emela-driver/src/project/experimental.rs:141`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/experimental.rs#L141)
- [`crates/emela-driver/src/project/experimental.rs:210`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/experimental.rs#L210)
- [`crates/emela-driver/src/project/experimental.rs:217`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/experimental.rs#L217)

### 定理

- [`Emela.Features.stable_or_missing`](../Emela/Features.lean#L49)
- [`Emela.Features.no_extra_switches`](../Emela/Features.lean#L54)
- [`Emela.Features.markup_unavailable`](../Emela/Features.lean#L58)

### 実装との照合

- UInt8で255個・256個の分岐と末尾のワイルドカード有無を実際のCLIで比較。10種類の設定と安定化済み・未登録のフラグも検査。 [`tools/targets.py`](../tools/targets.py#L103) · [`tools/targets.py`](../tools/targets.py#L111)

## named-supply

**組み込み効果と同名のハンドラを括弧と文脈で区別し、E4108 が出る場合を特定**　抽出＋モデル

効果の定義まで解決できたパスが前提。診断のモデルは同名で引数が不要な組み込みハンドラを対象とし、型引数、能力の探索、他の診断との優先順位は扱わない。

### 仕様

- [`[module.resolution]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L101)　4.6 Name resolution
- [`[effect.with]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L109)　8.3 with
- [`[effect.layer]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L277)　8.5 layer
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-resolve/src/resolve/lower/exprs.rs:1085`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/resolve/lower/exprs.rs#L1085)
- [`crates/emela-resolve/src/resolve/lower/exprs.rs:1170`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/resolve/lower/exprs.rs#L1170)
- [`crates/emela-resolve/src/resolve/lower/types.rs:287`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/resolve/lower/types.rs#L287)
- [`crates/emela-types/src/body/with.rs:654`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/with.rs#L654)

### 定理

- [`Emela.NamedSupply.switches_iff`](../Emela/NamedSupply.lean#L10)
- [`Emela.NamedSupply.binds_iff`](../Emela/NamedSupply.lean#L15)
- [`Emela.NamedSupply.missing_iff`](../Emela/NamedSupply.lean#L27)
- [`Emela.NamedSupply.empty_opens`](../Emela/NamedSupply.lean#L32)
- [`Emela.NamedSupply.named_is_not_an_implicit_open`](../Emela/NamedSupply.lean#L36)

### 実装との照合

- Tasks を同名の効果として束縛する場合と新たに開く場合を検査。括弧を取り除く位置で E4108 と E4301 が分かれることをコマンドと JSON の両方で確認。 [`tests/named.emel`](../tests/named.emel#L7) · [`tools/diagnostic_checks.py`](../tools/diagnostic_checks.py#L78)

## process-parens

**言語版をパッケージ版とそろえた場合の警告とエラーのずれ**　版による差

宣言に引数がない場合に限定。仕様の移行時期、Cargoの版、診断の強さと番号を抽出。0.29として読むとW4101に対してE4108。0.30として読むと一致。

### 仕様

- [`[effect.with]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L109)　8.3 with
- [`[effect.layer]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L277)　8.5 layer
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-core/lib/std/process.emel:290`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/process.emel#L290)
- [`crates/emela-types/src/body/with.rs:654`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body/with.rs#L654)
- [`crates/emela-driver/src/diagnostic/code.rs:208`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/code.rs#L208)
- [`crates/emela-driver/src/diagnostic/types.rs:1039`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/types.rs#L1039)

### 定理

- [`Emela.Supplies.disagreement_iff`](../Emela/Supplies.lean#L45)
- [`Emela.Supplies.process_at_package_version`](../Emela/Supplies.lean#L51)
- [`Emela.Supplies.process_at_next_version`](../Emela/Supplies.lean#L56)

### 実装との照合

- 依存重複、ifガード、括弧なしのProcessと各対照例。checkの標準エラーとcompiler checkのrenderedを比較し、JSONのコード、重大度、終了状態を確認。 [`tools/diagnostic_checks.py`](../tools/diagnostic_checks.py#L94) · [`tests/duplicate.toml`](../tests/duplicate.toml#L9) · [`tests/guard.emel`](../tests/guard.emel#L3)
- 診断番号とコマンドの成否を固定コンパイラで確認。E4108は現行の挙動を検出する例。 [`tools/targets.py`](../tools/targets.py#L402)
- 仕様索引の元の書き方を検査し、一時コピーの丸括弧を補って全節と照合。 [`tools/sources.py`](../tools/sources.py#L106)

## bool-lowering

**短絡式の分岐変換が結果・状態・呼出順を保存**　抽出＋モデル

LIRの分岐の向きと返す定数を抽出。任意の状態付き操作を含むBool式のモデルで、失敗・中断・欠陥を区別する。

### 仕様

- [`[fn.if]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L78)　6.4 if
- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators
- [`[dyn.order]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L5)　14.1 Evaluation order

### 実装

- [`crates/emela-lir/src/from_core/value.rs:392`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/from_core/value.rs#L392)

### 定理

- [`Emela.ShortCircuit.lowering_correct`](../Emela/ShortCircuit.lean#L82)
- [`Emela.ShortCircuit.stopped_guard`](../Emela/ShortCircuit.lean#L92)
- [`Emela.ShortCircuit.chosen_trace`](../Emela/ShortCircuit.lean#L96)
- [`Emela.ShortCircuit.false_and`](../Emela/ShortCircuit.lean#L102)
- [`Emela.ShortCircuit.true_or`](../Emela/ShortCircuit.lean#L107)
- [`Emela.ShortCircuit.right_once`](../Emela/ShortCircuit.lean#L112)

### 実装との照合

- 3ターゲットで短絡時の出力、配列の参照と更新・検索、List、Option、Queueの例を比較。 [`tests/main.emel`](../tests/main.emel#L22) · [`tests/rules.expected`](../tests/rules.expected#L1)

## escape-tail

**escape の各枝で末尾自己呼出しを検出し、分岐後の値・ジャンプ・状態・履歴を保存**　抽出＋モデル

パターンとガードの評価後に選ばれる枝、束縛済みの状態と履歴が同じことを仮定。ガード自体の型検査や実装全体は扱わない。

### 仕様

- [`[fn.loop]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L200)　6.8 Repetition
- [`[error.escape]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L43)　7.3 escape
- [`[dyn.order]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L5)　14.1 Evaluation order
- [`[target.tail-call]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L46)　16.3 Tail calls

### 実装

- [`crates/emela-core/src/tail.rs:63`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/tail.rs#L63)
- [`crates/emela-core/src/tail.rs:87`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/tail.rs#L87)
- [`crates/emela-core/src/tests.rs:170`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/tests.rs#L170)
- [`crates/emela-resolve/src/resolve/lower/loops.rs:264`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/resolve/lower/loops.rs#L264)

### 定理

- [`Emela.EscapeTail.detection`](../Emela/EscapeTail.lean#L20)
- [`Emela.EscapeTail.no_call_left`](../Emela/EscapeTail.lean#L24)
- [`Emela.EscapeTail.dispatch_correct`](../Emela/EscapeTail.lean#L28)
- [`Emela.EscapeTail.selected_jump`](../Emela/EscapeTail.lean#L36)
- [`Emela.EscapeTail.target_preserved`](../Emela/EscapeTail.lean#L42)

### 実装との照合

- emela-core と emela-resolve の公式テストに加え、ガード付きの再帰と入れ子の loop を入力12万まで3ターゲットで確認。 [`tests/escape_tail.emel`](../tests/escape_tail.emel#L9) · [`tests/escape_tail.emel`](../tests/escape_tail.emel#L16) · [`tools/targets.py`](../tools/targets.py#L561)

## tail

**末尾自己呼出しをループに変えた後の値、失敗、状態、呼出順**　抽出＋モデル

名前解決・束縛の置換後の同じ引数個数の直接呼出し。短絡分岐を抽出。任意の有限回で途中状態も一致し、モデル上の末尾自己呼出しは残らない。バックエンドの実スタックの上限は未証明。

### 仕様

- [`[fn.loop]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L200)　6.8 Repetition
- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators
- [`[target.tail-call]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L46)　16.3 Tail calls
- [`[dyn.order]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L5)　14.1 Evaluation order

### 実装

- [`crates/emela-core/src/tail.rs:27`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/tail.rs#L27)
- [`crates/emela-core/src/tail.rs:59`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/tail.rs#L59)
- [`crates/emela-core/src/tail.rs:63`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/tail.rs#L63)
- [`crates/emela-core/src/tail.rs:87`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/tail.rs#L87)

### 定理

- [`Emela.Tail.all_tail_calls_replaced`](../Emela/Tail.lean#L93)
- [`Emela.Tail.body_correct`](../Emela/Tail.lean#L102)
- [`Emela.Tail.accumulate`](../Emela/Tail.lean#L128)
- [`Emela.Tail.loop_correct`](../Emela/Tail.lean#L138)
- [`Emela.Tail.failure_before_jump`](../Emela/Tail.lean#L143)

### 実装との照合

- 3ターゲットで引数を交換する短絡式と、最後に失敗する関数を100万回以上繰り返す。 [`tests/main.emel`](../tests/main.emel#L14) · [`tests/main.emel`](../tests/main.emel#L18)

## signed

**Int・Int64の四則演算・剰余・大小比較**　抽出＋モデル

Rustの演算の選択とゼロ検査を抽出し、BitVecで符号付き演算を解釈。最小値÷−1と負の剰余を含む。

### 仕様

- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers
- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators
- [`[error.defect]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L148)　7.5 defect

### 実装

- [`crates/emela-core/src/opt/reduce/fold.rs:152`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/fold.rs#L152)
- [`crates/emela-core/src/opt/reduce/fold.rs:174`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/fold.rs#L174)
- [`crates/emela-core/src/opt/reduce/fold.rs:219`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/fold.rs#L219)

### 定理

- [`Emela.Arithmetic.word_zero`](../Emela/Arithmetic.lean#L31)
- [`Emela.Arithmetic.signed_correct`](../Emela/Arithmetic.lean#L34)
- [`Emela.Arithmetic.int_correct`](../Emela/Arithmetic.lean#L42)
- [`Emela.Arithmetic.int64_correct`](../Emela/Arithmetic.lean#L46)
- [`Emela.Arithmetic.int_deopt_iff`](../Emela/Arithmetic.lean#L52)
- [`Emela.Arithmetic.never_panics`](../Emela/Arithmetic.lean#L57)
- [`Emela.Arithmetic.quotient_remainder`](../Emela/Arithmetic.lean#L61)
- [`Emela.Arithmetic.min_overflow`](../Emela/Arithmetic.lean#L65)
- [`Emela.Arithmetic.comparison_correct`](../Emela/Arithmetic.lean#L82)

### 実装との照合

- Rustのfold_binaryと補助関数を原文のままコンパイル。型定義を縮小したテスト環境で境界値309組、UInt8全65,536組、Bool全4組を照合。 [`tools/targets.py`](../tools/targets.py#L213) · [`tests/fold.rs`](../tests/fold.rs#L54) · [`tests/Oracle.lean`](../tests/Oracle.lean#L26)
- 3ターゲットで整数5型の309組を計算。0で割る組は行内で印に置き換え、Intの除算と剰余の欠陥は別プロセスで実行。 [`tools/targets.py`](../tools/targets.py#L242) · [`tools/targets.py`](../tools/targets.py#L26) · [`tests/Oracle.lean`](../tests/Oracle.lean#L26) · [`tests/main.emel`](../tests/main.emel#L83)

## unsigned

**UInt8・UInt・UInt64の計算とマスク**　抽出＋モデル

型に合う幅の値をu64へ拡張し、演算後のマスク・切り詰めと剰余算の一致を証明。

### 仕様

- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers
- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators

### 実装

- [`crates/emela-core/src/opt/reduce/fold.rs:197`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/fold.rs#L197)

### 定理

- [`Emela.Unsigned.mask_exact`](../Emela/Unsigned.lean#L15)
- [`Emela.Unsigned.narrow_exact`](../Emela/Unsigned.lean#L18)
- [`Emela.Unsigned.wide_nat`](../Emela/Unsigned.lean#L24)
- [`Emela.Unsigned.wide_zero`](../Emela/Unsigned.lean#L27)
- [`Emela.Unsigned.roundtrip`](../Emela/Unsigned.lean#L32)
- [`Emela.Unsigned.add_narrow`](../Emela/Unsigned.lean#L56)
- [`Emela.Unsigned.sub_narrow`](../Emela/Unsigned.lean#L61)
- [`Emela.Unsigned.mul_narrow`](../Emela/Unsigned.lean#L67)
- [`Emela.Unsigned.unsigned_correct`](../Emela/Unsigned.lean#L72)
- [`Emela.Unsigned.unsigned_deopt`](../Emela/Unsigned.lean#L88)
- [`Emela.Unsigned.unsigned_never_panics`](../Emela/Unsigned.lean#L94)

### 実装との照合

- Rustのfold_binaryと補助関数を原文のままコンパイル。型定義を縮小したテスト環境で境界値309組、UInt8全65,536組、Bool全4組を照合。 [`tools/targets.py`](../tools/targets.py#L213) · [`tests/fold.rs`](../tests/fold.rs#L54) · [`tests/Oracle.lean`](../tests/Oracle.lean#L26)
- 3ターゲットで整数5型の309組を計算。0で割る組は行内で印に置き換え、Intの除算と剰余の欠陥は別プロセスで実行。 [`tools/targets.py`](../tools/targets.py#L242) · [`tools/targets.py`](../tools/targets.py#L26) · [`tests/Oracle.lean`](../tests/Oracle.lean#L26) · [`tests/main.emel`](../tests/main.emel#L83)

## backend-words

**符号付き算術の演算選択とゼロ検査、最小値の除算、ターゲット間の一致**　抽出＋モデル

出力命令とゼロ検査の対象を抽出し、−1の場合の分岐も実装から照合。定数の情報が正しく、Cのキャストが下位ビットを保ち、JSで整数の切り捨てが正確である場合。

### 仕様

- [`[target]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L1)　16. Targets
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers
- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators
- [`[error.defect]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L148)　7.5 defect

### 実装

- [`crates/emela-lir/src/heap/defects.rs:258`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/defects.rs#L258)
- [`crates/emela-lir/src/heap/defects.rs:805`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/defects.rs#L805)
- [`crates/emela-codegen-js/src/emit.rs:834`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit.rs#L834)
- [`crates/emela-codegen-js/src/runtime.mjs:451`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L451)
- [`crates/emela-codegen-js/src/runtime.mjs:456`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L456)
- [`crates/emela-codegen-js/src/runtime.mjs:462`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L462)
- [`crates/emela-codegen-js/src/runtime.mjs:467`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L467)
- [`crates/emela-codegen-c/src/emit/mod.rs:1747`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emit/mod.rs#L1747)
- [`crates/emela-codegen-c/src/emela_runtime.h:328`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h#L328)
- [`crates/emela-codegen-c/src/emela_runtime.h:333`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h#L333)
- [`crates/emela-codegen-c/src/emela_runtime.h:340`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h#L340)
- [`crates/emela-codegen-wasm/src/emit/lower.rs:624`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/lower.rs#L624)
- [`crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs:47`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs#L47)
- [`crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs:83`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs#L83)

### 定理

- [`Emela.Backend.zero_guard`](../Emela/Backend.lean#L22)
- [`Emela.Backend.word_minus_one`](../Emela/Backend.lean#L37)
- [`Emela.Backend.minus_div`](../Emela/Backend.lean#L40)
- [`Emela.Backend.minus_rem`](../Emela/Backend.lean#L44)
- [`Emela.Backend.opcode`](../Emela/Backend.lean#L64)
- [`Emela.Backend.identical`](../Emela/Backend.lean#L67)
- [`Emela.Backend.no_trap`](../Emela/Backend.lean#L78)
- [`Emela.Backend.machine_correct`](../Emela/Backend.lean#L84)
- [`Emela.Backend.all_targets`](../Emela/Backend.lean#L89)

### 実装との照合

- 3ターゲットで整数5型の309組を計算。0で割る組は行内で印に置き換え、Intの除算と剰余の欠陥は別プロセスで実行。 [`tools/targets.py`](../tools/targets.py#L242) · [`tools/targets.py`](../tools/targets.py#L26) · [`tests/Oracle.lean`](../tests/Oracle.lean#L26) · [`tests/main.emel`](../tests/main.emel#L83)
- IntとInt64で3演算子の組合せ250件。3ターゲットで値と2つの読出しの順番を比較。 [`tools/targets.py`](../tools/targets.py#L271) · [`tests/PipelineOracle.lean`](../tests/PipelineOracle.lean#L11)

## structural-self

**NaN を含み得る同一オブジェクトを比較するとき、内部の NaN を見落とさない**　抽出＋モデル

JS の同一参照の短絡条件を抽出。共有のない有限二分木の自己比較で、型情報が NaN の可能性を過小評価しないと仮定。再帰型の解析全体、異なる値同士の比較、循環参照は対象外。

### 仕様

- [`[trait.builtin]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/10-traits.md#L156)　10.6 Built-in traits
- [`[trait.derive]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/10-traits.md#L108)　10.5 derive

### 実装

- [`crates/emela-codegen-js/src/runtime.mjs:508`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L508)
- [`crates/emela-codegen-js/src/runtime.mjs:516`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L516)
- [`crates/emela-codegen-js/src/emit.rs:827`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit.rs#L827)
- [`crates/emela-codegen-js/src/emit/equality.rs:39`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit/equality.rs#L39)
- [`crates/emela-codegen-js/src/emit/equality.rs:23`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit/equality.rs#L23)

### 定理

- [`Emela.Structural.shortcut_object`](../Emela/Structural.lean#L33)
- [`Emela.Structural.shortcut_leaf`](../Emela/Structural.lean#L37)
- [`Emela.Structural.inspect_all`](../Emela/Structural.lean#L41)
- [`Emela.Structural.sound_flag`](../Emela/Structural.lean#L74)
- [`Emela.Structural.self_with_flag`](../Emela/Structural.lean#L84)
- [`Emela.Structural.typed_self`](../Emela/Structural.lean#L97)
- [`Emela.Structural.omitted_flag_iff`](../Emela/Structural.lean#L101)
- [`Emela.Structural.nested_witness`](../Emela/Structural.lean#L106)

### 実装との照合

- NaN、正負のゼロ、有限値、正負の無限大を含む 8 通りの自己比較。== と != の 48 組を各ターゲットで Lean と照合。 [`tests/structural.emel`](../tests/structural.emel#L14) · [`tests/StructuralOracle.lean`](../tests/StructuralOracle.lean#L15) · [`tools/targets.py`](../tools/targets.py#L527)

## shared-self

**共有がある自己比較でも NaN を検出し、展開回数はオブジェクト総数の8倍以下**　抽出＋モデル

有限に展開できる不変な二分構造の自己比較。アドレスの共有を許し、参照先の子と値が一致し、NaN を含むときフラグが立つことを仮定。展開回数は葉と再訪の短絡を除く。異なる参照同士や実行時間全体は扱わない。

### 仕様

- [`[trait.builtin]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/10-traits.md#L156)　10.6 Built-in traits
- [`[trait.derive]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/10-traits.md#L108)　10.5 derive

### 実装

- [`crates/emela-codegen-js/src/runtime.mjs:517`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L517)
- [`crates/emela-codegen-js/src/runtime.mjs:516`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L516)
- [`crates/emela-codegen-js/src/emit/equality.rs:42`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit/equality.rs#L42)

### 定理

- [`Emela.Shared.period`](../Emela/Shared.lean#L37)
- [`Emela.Shared.type_limit`](../Emela/Shared.lean#L39)
- [`Emela.Shared.hit`](../Emela/Shared.lean#L42)
- [`Emela.Shared.bounded`](../Emela/Shared.lean#L156)
- [`Emela.Shared.self_comparison`](../Emela/Shared.lean#L200)

### 実装との照合

- 共有のある二分構造を配列とオブジェクトで表し、JS ランタイムを直接実行。NaN の位置、フラグ、深さと共有の形を変えて結果と展開回数を840件照合。 [`tests/shared.mjs`](../tests/shared.mjs#L6) · [`tests/SharedOracle.lean`](../tests/SharedOracle.lean#L14) · [`tools/targets.py`](../tools/targets.py#L549)

## rounding

**JSで整数除算の丸めが商の整数部分を変えない条件**　モデル

被除数の絶対値が2の32乗未満、除数が非ゼロで、整数商は正確かつ相対誤差が2の−52乗以内。実際のJSエンジンの浮動小数点実装は未証明。

### 仕様

- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers
- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators
- [`[target.js.value]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L35)　16.6.3 Boundary values

### 実装

- [`crates/emela-codegen-js/src/runtime.mjs:451`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L451)
- [`crates/emela-codegen-js/src/runtime.mjs:474`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L474)

### 定理

- [`Emela.Rounding.error_below_gap`](../Emela/Rounding.lean#L16)
- [`Emela.Rounding.truncation`](../Emela/Rounding.lean#L24)
- [`Emela.Rounding.signed_truncation`](../Emela/Rounding.lean#L52)
- [`Emela.Rounding.exact_is_close`](../Emela/Rounding.lean#L58)

### 実装との照合

- 3ターゲットで整数5型の309組を計算。0で割る組は行内で印に置き換え、Intの除算と剰余の欠陥は別プロセスで実行。 [`tools/targets.py`](../tools/targets.py#L242) · [`tools/targets.py`](../tools/targets.py#L26) · [`tests/Oracle.lean`](../tests/Oracle.lean#L26) · [`tests/main.emel`](../tests/main.emel#L83)

## pipeline

**二項算術式の構文解析から定数畳み込みと各ターゲットの演算までの値・読出順・最初の失敗**　抽出＋モデル

全体がIntまたはInt64のいずれか一方で、項は定数か識別子で指定した読出し。抽出した演算を木の上で実行する。字句解析、型推論、メモリ配置、生成バイナリの意味論は含まない。

### 仕様

- [`[grammar.expr]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L150)　17.5 Expressions
- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators
- [`[dyn.order]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L5)　14.1 Evaluation order
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers
- [`[target]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L1)　16. Targets

### 実装

- [`crates/emela-syntax/src/parser/grammar/expressions.rs:525`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/expressions.rs#L525)
- [`crates/emela-core/src/opt/reduce/fold.rs:100`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/fold.rs#L100)
- [`crates/emela-lir/src/heap/defects.rs:258`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/defects.rs#L258)
- [`crates/emela-lir/src/heap/defects.rs:805`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/defects.rs#L805)
- [`crates/emela-codegen-js/src/emit.rs:834`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit.rs#L834)
- [`crates/emela-codegen-js/src/runtime.mjs:451`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L451)
- [`crates/emela-codegen-js/src/runtime.mjs:456`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L456)
- [`crates/emela-codegen-js/src/runtime.mjs:462`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L462)
- [`crates/emela-codegen-js/src/runtime.mjs:467`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L467)
- [`crates/emela-codegen-c/src/emit/mod.rs:1747`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emit/mod.rs#L1747)
- [`crates/emela-codegen-c/src/emela_runtime.h:328`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h#L328)
- [`crates/emela-codegen-c/src/emela_runtime.h:333`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h#L333)
- [`crates/emela-codegen-c/src/emela_runtime.h:340`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h#L340)
- [`crates/emela-codegen-wasm/src/emit/lower.rs:624`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/lower.rs#L624)
- [`crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs:47`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs#L47)
- [`crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs:83`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs#L83)

### 定理

- [`Emela.Pipeline.decode_value`](../Emela/Pipeline.lean#L19)
- [`Emela.Pipeline.spec_table`](../Emela/Pipeline.lean#L22)
- [`Emela.Pipeline.hint_valid`](../Emela/Pipeline.lean#L42)
- [`Emela.Pipeline.observed_op`](../Emela/Pipeline.lean#L52)
- [`Emela.Pipeline.observed_node`](../Emela/Pipeline.lean#L59)
- [`Emela.Pipeline.target_correct`](../Emela/Pipeline.lean#L72)
- [`Emela.Pipeline.optimized_target`](../Emela/Pipeline.lean#L81)
- [`Emela.Pipeline.from_syntax`](../Emela/Pipeline.lean#L111)
- [`Emela.Pipeline.to_syntax`](../Emela/Pipeline.lean#L119)

### 実装との照合

- 2進・10進・16進混在の添字に対する32例を3ターゲットで実行。2演算子の25通り、配列・添字・各分岐の失敗と零除算。評価順と終了値、両出力を照合。boundsの有効化はLean側だけ。 [`tools/targets.py`](../tools/targets.py#L491) · [`tests/index.emel`](../tests/index.emel#L5) · [`tests/IndexOracle.lean`](../tests/IndexOracle.lean#L13)
- IntとInt64で3演算子の組合せ250件。3ターゲットで値と2つの読出しの順番を比較。 [`tools/targets.py`](../tools/targets.py#L271) · [`tests/PipelineOracle.lean`](../tests/PipelineOracle.lean#L11)

## constant-folding

**定数畳み込みが観測を保ち、式を増やさず、2回目で変わらない**　モデル

上の抽出済み演算を組み込む。整数リテラル・読出し・二項演算からなる有限木を対象とし、型の異なる混在やRustの木走査は含まない。

### 仕様

- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers
- [`[dyn.order]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L5)　14.1 Evaluation order
- [`[error.defect]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L148)　7.5 defect

### 実装

- [`crates/emela-core/src/opt/reduce/fold.rs:63`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/fold.rs#L63)
- [`crates/emela-core/src/opt/reduce/fold.rs:100`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/fold.rs#L100)

### 定理

- [`Emela.Folding.step_preserves`](../Emela/Folding.lean#L62)
- [`Emela.Folding.preserves`](../Emela/Folding.lean#L77)
- [`Emela.Folding.step_size`](../Emela/Folding.lean#L87)
- [`Emela.Folding.nonexpansive`](../Emela/Folding.lean#L94)
- [`Emela.Folding.step_normal`](../Emela/Folding.lean#L102)
- [`Emela.Folding.idempotent`](../Emela/Folding.lean#L116)
- [`Emela.Folding.signed_pipeline`](../Emela/Folding.lean#L141)
- [`Emela.Folding.unsigned_pipeline`](../Emela/Folding.lean#L147)
- [`Emela.Folding.zero_preserved`](../Emela/Folding.lean#L152)

### 実装との照合

- Rustのfold_binaryと補助関数を原文のままコンパイル。型定義を縮小したテスト環境で境界値309組、UInt8全65,536組、Bool全4組を照合。 [`tools/targets.py`](../tools/targets.py#L213) · [`tests/fold.rs`](../tests/fold.rs#L54) · [`tests/Oracle.lean`](../tests/Oracle.lean#L26)
- IntとInt64で3演算子の組合せ250件。3ターゲットで値と2つの読出しの順番を比較。 [`tools/targets.py`](../tools/targets.py#L271) · [`tests/PipelineOracle.lean`](../tests/PipelineOracle.lean#L11)

## release-suspension

**解放処理の一時停止の印を拾う条件と、部分式を差し替えたときに判定が変わる条件**　抽出＋モデル

呼出しの印と Core が列挙した有限の子の列を前提とする。未実行の分岐にも印があり得る。型付け、全構文の子の列挙、スケジューラによる割り込みの抑制は扱わない。

### 仕様

- [`[task.interrupt]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L164)　11.5 Interruption
- [`[dyn.with]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L14)　14.2 Running a with
- [`[dyn.suspend]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L56)　14.5 Suspension and exhaustion

### 実装

- [`crates/emela-core/src/ir.rs:1567`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/ir.rs#L1567)
- [`crates/emela-core/src/ir.rs:1809`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/ir.rs#L1809)
- [`crates/emela-codegen-js/src/emit/effects.rs:253`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit/effects.rs#L253)
- [`crates/emela-lir/src/from_core/control.rs:35`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/from_core/control.rs#L35)

### 定理

- [`Emela.Suspension.step_iff`](../Emela/Suspension.lean#L28)
- [`Emela.Suspension.scan_iff`](../Emela/Suspension.lean#L34)
- [`Emela.Suspension.context_iff`](../Emela/Suspension.lean#L57)
- [`Emela.Suspension.changes_iff`](../Emela/Suspension.lean#L68)
- [`Emela.Suspension.lambda_opaque`](../Emela/Suspension.lean#L75)

### 実装との照合

- Core の Expr::may_suspend をラムダ、呼出し、Capture、Stop、通常の操作、タプルの組合せ 8,192 件で Lean と照合。型検査前提のない構造判定だけに使う。 [`tests/suspension.rs`](../tests/suspension.rs#L19) · [`tests/SuspensionOracle.lean`](../tests/SuspensionOracle.lean#L19) · [`tools/core_checks.py`](../tools/core_checks.py#L24)

## release-roots

**解放処理に由来するスケジューラ関数の選択と、初期化が止まる位置**　抽出＋モデル

単一の With で初期化の終了と値の有無を入力とし、解放位置での直接の要求を扱う。他の呼出しや再帰的な到達可能性、最適化全体の意味保存は含まない。

### 仕様

- [`[dyn.with]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L14)　14.2 Running a with
- [`[dyn.suspend]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L56)　14.5 Suspension and exhaustion
- [`[task.interrupt]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L164)　11.5 Interruption

### 実装

- [`crates/emela-core/src/opt/unmade.rs:416`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/unmade.rs#L416)
- [`crates/emela-core/src/opt/unmade.rs:576`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/unmade.rs#L576)
- [`crates/emela-core/src/ir.rs:1782`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/ir.rs#L1782)
- [`crates/emela-core/src/ir.rs:1787`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/ir.rs#L1787)

### 定理

- [`Emela.ReleaseRoots.stopped`](../Emela/ReleaseRoots.lean#L24)
- [`Emela.ReleaseRoots.prefix_only`](../Emela/ReleaseRoots.lean#L30)
- [`Emela.ReleaseRoots.failure_iff`](../Emela/ReleaseRoots.lean#L39)
- [`Emela.ReleaseRoots.hold_iff`](../Emela/ReleaseRoots.lean#L44)
- [`Emela.ReleaseRoots.paired`](../Emela/ReleaseRoots.lean#L51)
- [`Emela.ReleaseRoots.held_has_release`](../Emela/ReleaseRoots.lean#L58)

### 実装との照合

- 公式の reduce::unmade 12 テストを実行。解放なし、通常の解放、一時停止し得る解放で残るスケジューラ関数を検査。 [`tools/core_checks.py`](../tools/core_checks.py#L9)

## unwind

**初期化済みのハンドラだけを逆順に解放し、最初の欠陥を保つ**　モデル

依存順を決定した後の有限な初期化と解放。メモリ枯渇、待機の行き詰まり、プロセス強制終了は除く。

### 仕様

- [`[dyn.with]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L14)　14.2 Running a with
- [`[dyn.defect]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L41)　14.4 Defect propagation
- [`[effect.with]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L109)　8.3 with
- [`[effect.handler]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L189)　8.4 handler

### 実装

- [`crates/emela-core/src/lower/with.rs:37`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/with.rs#L37)
- [`crates/emela-lir/src/from_core/control.rs:17`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/from_core/control.rs#L17)
- [`crates/emela-core/lib/rootstock/scheduler.emel:1359`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/rootstock/scheduler.emel#L1359)

### 定理

- [`Emela.Unwind.first_defect`](../Emela/Unwind.lean#L47)
- [`Emela.Unwind.unwind_summary`](../Emela/Unwind.lean#L51)
- [`Emela.Unwind.body_defect_wins`](../Emela/Unwind.lean#L58)
- [`Emela.Unwind.release_overrides`](../Emela/Unwind.lean#L64)
- [`Emela.Unwind.arguments_failed`](../Emela/Unwind.lean#L84)
- [`Emela.Unwind.enter_prefix`](../Emela/Unwind.lean#L87)
- [`Emela.Unwind.init_failed`](../Emela/Unwind.lean#L97)
- [`Emela.Unwind.all_initialized`](../Emela/Unwind.lean#L105)

### 実装との照合

- 2重のハンドラを開き内側で失敗。3ターゲットで逆順の解放とガードを通過した後の捕捉を確認。 [`tests/library.emel`](../tests/library.emel#L26) · [`tools/targets.py`](../tools/targets.py#L601)

## exit

**ExitCodeの全入力の範囲判定とホストへの受け渡し**　抽出

ホスト既定値は0。0〜255の値をすべて扱い、範囲外の欠陥はnoneで表現する。

### 仕様

- [`[api.std.process]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L631)　Std.Process (`std/process.emel`, `std/process.mjs`, `std/process.c`)
- [`[dyn.error]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L32)　14.3 Error propagation

### 実装

- [`crates/emela-core/lib/std/process.emel:317`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/process.emel#L317)
- [`crates/emela-core/lib/std/process.emel:349`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/process.emel#L349)

### 定理

- [`Emela.Entry.exit_accepted`](../Emela/Entry.lean#L9)
- [`Emela.Entry.exit_rejected`](../Emela/Entry.lean#L14)
- [`Emela.Entry.host_roundtrip`](../Emela/Entry.lean#L19)

### 実装との照合

- 3ターゲットで選択した終了値、範囲外、未処理の失敗、欠陥の終了コードと両出力を比較。 [`tests/main.emel`](../tests/main.emel#L47) · [`tools/targets.py`](../tools/targets.py#L369)

## main

**mainの正常終了と未処理のエラー・欠陥を区別**　モデル

終了コードと診断の種別を観測する。診断メッセージの全文やOSの実装は含まない。

### 仕様

- [`[dyn.error]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L32)　14.3 Error propagation
- [`[error.defect]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L148)　7.5 defect
- [`[target.js.outcome]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L63)　16.6.4 How outcomes appear
- [`[target.native.run]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/native.md#L41)　16.7.3 Running
- [`[target.wasm.run]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/wasm.md#L16)　16.8.2 Running

### 実装

- [`crates/emela-core/src/lower/host.rs:176`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/lower/host.rs#L176)
- [`crates/emela-codegen-js/src/runtime.mjs:666`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L666)
- [`crates/emela-codegen-c/src/emela_runtime.c:3294`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.c#L3294)
- [`crates/emela-codegen-wasm/src/std_host.rs:117`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/std_host.rs#L117)

### 定理

- [`Emela.Entry.chosen_exact`](../Emela/Entry.lean#L47)
- [`Emela.Entry.chosen_outside`](../Emela/Entry.lean#L59)
- [`Emela.Entry.collision`](../Emela/Entry.lean#L63)

### 実装との照合

- 診断番号とコマンドの成否を固定コンパイラで確認。E4108は現行の挙動を検出する例。 [`tools/targets.py`](../tools/targets.py#L402)
- 3ターゲットで選択した終了値、範囲外、未処理の失敗、欠陥の終了コードと両出力を比較。 [`tests/main.emel`](../tests/main.emel#L47) · [`tools/targets.py`](../tools/targets.py#L369)

## interval-corners

**符号付き整数区間の積・商・剰余と中間計算の範囲**　モデル

積と商の上下限を4隅から得る。除数区間は0を含まない。剰余は符号と絶対値で抑える。符号付き64ビット端点の加減乗算がi128に収まることも示す。

### 仕様

- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers

### 実装

- [`crates/emela-core/src/opt/analysis/ranges.rs:1019`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L1019)
- [`crates/emela-core/src/opt/analysis/ranges.rs:1064`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L1064)

### 定理

- [`Emela.Corners.rectangle`](../Emela/Corners.lean#L17)
- [`Emela.Corners.mul_between`](../Emela/Corners.lean#L26)
- [`Emela.Corners.products`](../Emela/Corners.lean#L33)
- [`Emela.Corners.div_smaller`](../Emela/Corners.lean#L40)
- [`Emela.Corners.denom_pos`](../Emela/Corners.lean#L50)
- [`Emela.Corners.denom_between`](../Emela/Corners.lean#L59)
- [`Emela.Corners.quotients`](../Emela/Corners.lean#L68)
- [`Emela.Corners.remainders`](../Emela/Corners.lean#L85)
- [`Emela.Corners.extremes_fit_i128`](../Emela/Corners.lean#L101)

### 実装との照合

- IntとInt64で各36区間の全対。Rustの公開IR解析で5演算・結合・共通部分を照合し、in_boundsの原文で長さ3例を確認。既定フラグも検査。 [`tests/ranges.rs`](../tests/ranges.rs#L27) · [`tests/RangesOracle.lean`](../tests/RangesOracle.lean#L19) · [`tools/targets.py`](../tools/targets.py#L47)

## intervals

**区間の結合・共通部分と、最適化前後の整数式の値の範囲**　抽出＋モデル

Int・Int64の5演算と有限の式。各読出しが与えた区間内にあれば、成功値は元の解析範囲内。桁あふれなどで上限不明なら全域に戻す。ループの不動点計算と任意のIRの変換は対象外。

### 仕様

- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers
- [`[dyn.order]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L5)　14.1 Evaluation order

### 実装

- [`crates/emela-core/src/opt/analysis/ranges.rs:177`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L177)
- [`crates/emela-core/src/opt/analysis/ranges.rs:235`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L235)
- [`crates/emela-core/src/opt/analysis/ranges.rs:246`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L246)
- [`crates/emela-core/src/opt/analysis/ranges.rs:1019`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L1019)
- [`crates/emela-core/src/opt/analysis/ranges.rs:454`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L454)
- [`crates/emela-core/src/opt/analysis/ranges.rs:1131`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L1131)
- [`crates/emela-core/src/opt/analysis/ranges.rs:1146`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L1146)
- [`crates/emela-core/src/opt/reduce/bounds.rs:442`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/bounds.rs#L442)

### 定理

- [`Emela.Ranges.range_iff`](../Emela/Ranges.lean#L15)
- [`Emela.Ranges.meet_iff`](../Emela/Ranges.lean#L19)
- [`Emela.Ranges.join_sound`](../Emela/Ranges.lean#L23)
- [`Emela.Ranges.negate_spec`](../Emela/Ranges.lean#L27)
- [`Emela.Ranges.swap_spec`](../Emela/Ranges.lean#L32)
- [`Emela.Ranges.restricted`](../Emela/Ranges.lean#L38)
- [`Emela.Ranges.wrapped`](../Emela/Ranges.lean#L45)
- [`Emela.Ranges.bounded_sound`](../Emela/Ranges.lean#L58)
- [`Emela.Ranges.transfer_sound`](../Emela/Ranges.lean#L90)
- [`Emela.Ranges.operands`](../Emela/Ranges.lean#L107)
- [`Emela.Ranges.expression_sound`](../Emela/Ranges.lean#L120)
- [`Emela.Ranges.optimized_sound`](../Emela/Ranges.lean#L135)

### 実装との照合

- IntとInt64で各36区間の全対。Rustの公開IR解析で5演算・結合・共通部分を照合し、in_boundsの原文で長さ3例を確認。既定フラグも検査。 [`tests/ranges.rs`](../tests/ranges.rs#L27) · [`tests/RangesOracle.lean`](../tests/RangesOracle.lean#L19) · [`tools/targets.py`](../tools/targets.py#L47)
- 公式emela-coreのanalysis::ranges、fusion::array、reduce::boundsを実行。範囲検査省略の有効時・無効時も含む。 [`tools/targets.py`](../tools/targets.py#L78)

## iterations

**符号付きカウンタの正確な反復回数と、終了時の値を含む区間**　抽出＋モデル

初期値・独立した境界が定数で、真側か偽側の1箇所で必ず一定量だけ増減するInt・Int64。解析が回数を返せたときに限り、折返しを含む意味論と停止回数・最終値が一致。元のIRからの条件認識、途中の失敗・早期脱出、ループ全般は含まない。

### 仕様

- [`[fn.loop]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L200)　6.8 Repetition
- [`[fn.if]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L78)　6.4 if
- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers
- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)

### 実装

- [`crates/emela-core/src/opt/analysis/ranges.rs:864`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L864)
- [`crates/emela-core/src/opt/analysis/ranges.rs:1171`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L1171)
- [`crates/emela-core/src/opt/analysis/ranges.rs:1231`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L1231)
- [`crates/emela-core/src/opt/analysis/ranges.rs:1272`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L1272)
- [`crates/emela-core/src/opt/reduce/bounds.rs:460`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/bounds.rs#L460)
- [`crates/emela-core/src/opt/reduce/bounds.rs:350`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/bounds.rs#L350)
- [`crates/emela-core/src/opt/reduce/bounds.rs:469`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/bounds.rs#L469)

### 定理

- [`Emela.Counters.normalized`](../Emela/Counters.lean#L14)
- [`Emela.Counters.ceil_steps`](../Emela/Counters.lean#L18)
- [`Emela.Counters.inclusive_steps`](../Emela/Counters.lean#L25)
- [`Emela.Counters.increasing`](../Emela/Counters.lean#L34)
- [`Emela.Counters.reverse_cmp`](../Emela/Counters.lean#L70)
- [`Emela.Counters.decreasing`](../Emela/Counters.lean#L75)
- [`Emela.Counters.certificate`](../Emela/Counters.lean#L84)
- [`Emela.Counters.intermediate`](../Emela/Counters.lean#L102)
- [`Emela.Counters.fits_inside`](../Emela/Counters.lean#L109)
- [`Emela.Counters.arithmetic_fits`](../Emela/Counters.lean#L116)
- [`Emela.Counters.advances`](../Emela/Counters.lean#L130)
- [`Emela.Counters.deterministic`](../Emela/Counters.lean#L149)
- [`Emela.Counters.iterations`](../Emela/Counters.lean#L164)
- [`Emela.Counters.covers_body`](../Emela/Counters.lean#L186)
- [`Emela.Counters.narrow_sound`](../Emela/Counters.lean#L206)
- [`Emela.Counters.guarded_load`](../Emela/Counters.lean#L214)
- [`Emela.Counters.exit_is_retained`](../Emela/Counters.lean#L224)
- [`Emela.Counters.reject_wrap`](../Emela/Counters.lean#L230)

### 実装との照合

- 符号付き2型で比較6種、左右、繰返す分岐、ゼロや端点を含む6,384例。Rustの公開inductionsと回数・不明の区別を照合。 [`tests/counters.rs`](../tests/counters.rs#L6) · [`tests/CounterOracle.lean`](../tests/CounterOracle.lean#L23) · [`tools/targets.py`](../tools/targets.py#L66)
- 公式emela-coreのanalysis::ranges、fusion::array、reduce::boundsを実行。範囲検査省略の有効時・無効時も含む。 [`tools/targets.py`](../tools/targets.py#L78)

## array-fusion

**Array.getの2分岐を条件式と直接読出しに変換しても結果が一致**　抽出＋モデル

ガードなしのSomeとNone。配列と添字を一度評価し、抽出した条件で同じ要素と分岐を選ぶ。値表現とパターンの認識は前提。Bytesやガード付きは扱わない。

### 仕様

- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)
- [`[fn.match]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L100)　6.5 match and patterns
- [`[dyn.order]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L5)　14.1 Evaluation order

### 実装

- [`crates/emela-core/src/opt/fusion/option.rs:222`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/option.rs#L222)
- [`crates/emela-core/src/opt/fusion/option.rs:355`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/option.rs#L355)
- [`crates/emela-core/src/opt/fusion/option.rs:275`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/option.rs#L275)

### 定理

- [`Emela.Bounds.guard_iff`](../Emela/Bounds.lean#L11)
- [`Emela.Bounds.unchecked_defined`](../Emela/Bounds.lean#L62)
- [`Emela.Bounds.fusion`](../Emela/Bounds.lean#L70)

### 実装との照合

- 公式emela-coreのanalysis::ranges、fusion::array、reduce::boundsを実行。範囲検査省略の有効時・無効時も含む。 [`tools/targets.py`](../tools/targets.py#L78)
- 2進・10進・16進混在の添字に対する32例を3ターゲットで実行。2演算子の25通り、配列・添字・各分岐の失敗と零除算。評価順と終了値、両出力を照合。boundsの有効化はLean側だけ。 [`tools/targets.py`](../tools/targets.py#L491) · [`tests/index.emel`](../tests/index.emel#L5) · [`tests/IndexOracle.lean`](../tests/IndexOracle.lean#L13)

## pipeline-cache

**融合の各段階で効果解析を再利用しても、再計算した場合と同じ変換列と検査結果になる条件**　抽出＋モデル

評価順を守るために参照する効果解析の扱い。適用数がゼロならモジュールは不変と仮定。予算と有効な規則で絞った後を扱い、解析や個別の融合が正しいかは扱わない。

### 仕様

- [`[dyn.order]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L5)　14.1 Evaluation order

### 実装

- [`crates/emela-core/src/opt/fusion/mod.rs:290`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/mod.rs#L290)
- [`crates/emela-core/src/opt/fusion/list.rs:827`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/list.rs#L827)
- [`crates/emela-core/src/opt/fusion/law.rs:48`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/law.rs#L48)
- [`crates/emela-core/src/opt/mod.rs:886`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/mod.rs#L886)

### 定理

- [`Emela.PipelineCache.no_change`](../Emela/PipelineCache.lean#L23)
- [`Emela.PipelineCache.hit`](../Emela/PipelineCache.lean#L41)
- [`Emela.PipelineCache.read_agrees`](../Emela/PipelineCache.lean#L45)
- [`Emela.PipelineCache.preserves`](../Emela/PipelineCache.lean#L50)
- [`Emela.PipelineCache.same_trace`](../Emela/PipelineCache.lean#L74)
- [`Emela.PipelineCache.same_checks`](../Emela/PipelineCache.lean#L83)

### 実装との照合

- 公式の fusion 61 テスト。パスの順序、効果がある場合の抑制、予算到達後の件数などを確認。解析の呼出し回数は測らない。 [`tools/core_checks.py`](../tools/core_checks.py#L9)

## eliminate

**条件が成立するときだけ配列の範囲検査を省き、効果と失敗を保つ**　抽出＋モデル

boundsは既定で無効。融合済みの同じ配列・添字、正しい長さと各読出しの範囲を前提とする。添字の式の畳み込み、成功・失敗とイベント列、3出力先の条件を扱う。実メモリ、別名、IR走査は対象外。

### 仕様

- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)
- [`[fn.match]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L100)　6.5 match and patterns
- [`[dyn.order]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L5)　14.1 Evaluation order
- [`[dyn.defect]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L41)　14.4 Defect propagation

### 実装

- [`crates/emela-core/src/opt/reduce/bounds.rs:482`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/bounds.rs#L482)
- [`crates/emela-core/src/opt/reduce/bounds.rs:469`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/bounds.rs#L469)
- [`crates/emela-core/src/opt/reduce/bounds.rs:262`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/bounds.rs#L262)
- [`crates/emela-core/src/opt/analysis/ranges.rs:454`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L454)
- [`crates/emela-core/src/opt/fusion/option.rs:222`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/option.rs#L222)
- [`crates/emela-core/src/opt/mod.rs:379`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/mod.rs#L379)

### 定理

- [`Emela.Bounds.provable`](../Emela/Bounds.lean#L15)
- [`Emela.Bounds.exact_for_range`](../Emela/Bounds.lean#L19)
- [`Emela.Bounds.agree_with_hosts`](../Emela/Bounds.lean#L30)
- [`Emela.Bounds.removable`](../Emela/Bounds.lean#L79)
- [`Emela.Bounds.reduce_bounds`](../Emela/Bounds.lean#L89)
- [`Emela.Bounds.ordered`](../Emela/Bounds.lean#L107)
- [`Emela.Bounds.pipeline`](../Emela/Bounds.lean#L123)

### 実装との照合

- IntとInt64で各36区間の全対。Rustの公開IR解析で5演算・結合・共通部分を照合し、in_boundsの原文で長さ3例を確認。既定フラグも検査。 [`tests/ranges.rs`](../tests/ranges.rs#L27) · [`tests/RangesOracle.lean`](../tests/RangesOracle.lean#L19) · [`tools/targets.py`](../tools/targets.py#L47)
- 公式emela-coreのanalysis::ranges、fusion::array、reduce::boundsを実行。範囲検査省略の有効時・無効時も含む。 [`tools/targets.py`](../tools/targets.py#L78)

## index-expression

**整数トークン列から配列参照の分岐までの一意性・評価順・失敗の保存**　抽出＋モデル

リテラルは文字列、読出しは識別子、二項演算子は字句解析済み。Int・Int64の式への変換を両方向で示す。Int添字では畳み込み後の式を区間解析し、失敗を含む元の評価と比較。長さ・読出しの範囲の情報が正しいことを仮定する。実際の全最適化の順序やメモリは含めない。

### 仕様

- [`[grammar.lex]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L11)　17.2 Lexical grammar
- [`[lex.literal]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L39)　2.4 Literals
- [`[grammar.expr]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L150)　17.5 Expressions
- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators
- [`[fn.match]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L100)　6.5 match and patterns
- [`[dyn.order]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L5)　14.1 Evaluation order
- [`[dyn.defect]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L41)　14.4 Defect propagation
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers
- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)

### 実装

- [`crates/emela-syntax/src/lexer.rs:304`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer.rs#L304)
- [`crates/emela-resolve/src/hir.rs:310`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/hir.rs#L310)
- [`crates/emela-types/src/body.rs:2001`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body.rs#L2001)
- [`crates/emela-syntax/src/parser/grammar/expressions.rs:525`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/expressions.rs#L525)
- [`crates/emela-core/src/opt/reduce/fold.rs:100`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/fold.rs#L100)
- [`crates/emela-core/src/opt/fusion/option.rs:222`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/option.rs#L222)
- [`crates/emela-core/src/opt/reduce/bounds.rs:469`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/bounds.rs#L469)
- [`crates/emela-core/src/opt/analysis/ranges.rs:454`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L454)
- [`crates/emela-lir/src/heap/defects.rs:258`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/defects.rs#L258)
- [`crates/emela-lir/src/heap/defects.rs:805`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/defects.rs#L805)
- [`crates/emela-codegen-js/src/emit.rs:834`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit.rs#L834)
- [`crates/emela-codegen-js/src/runtime.mjs:451`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L451)
- [`crates/emela-codegen-js/src/runtime.mjs:456`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L456)
- [`crates/emela-codegen-js/src/runtime.mjs:462`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L462)
- [`crates/emela-codegen-js/src/runtime.mjs:467`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L467)
- [`crates/emela-codegen-c/src/emit/mod.rs:1747`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emit/mod.rs#L1747)
- [`crates/emela-codegen-c/src/emela_runtime.h:328`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h#L328)
- [`crates/emela-codegen-c/src/emela_runtime.h:333`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h#L333)
- [`crates/emela-codegen-c/src/emela_runtime.h:340`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h#L340)
- [`crates/emela-codegen-wasm/src/emit/lower.rs:624`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/lower.rs#L624)
- [`crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs:47`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs#L47)
- [`crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs:83`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs#L83)

### 定理

- [`Emela.IndexExpr.word_iff`](../Emela/IndexExpr.lean#L20)
- [`Emela.IndexExpr.dec_iff`](../Emela/IndexExpr.lean#L59)
- [`Emela.IndexExpr.aligned_iff`](../Emela/IndexExpr.lean#L75)
- [`Emela.IndexExpr.unique_tree`](../Emela/IndexExpr.lean#L90)
- [`Emela.IndexExpr.compile_tree`](../Emela/IndexExpr.lean#L101)
- [`Emela.IndexExpr.compile_iff`](../Emela/IndexExpr.lean#L108)
- [`Emela.IndexExpr.array_match`](../Emela/IndexExpr.lean#L135)
- [`Emela.IndexExpr.erased_access`](../Emela/IndexExpr.lean#L154)

### 実装との照合

- x・yに3通りの値を与え、3演算子の125通りにコメントなどを挟んだソースを文字列のまま渡す。3ターゲットで配列の読出しと不在の戻り値を比較。 [`tools/source_checks.py`](../tools/source_checks.py#L15) · [`tools/source_checks.py`](../tools/source_checks.py#L39) · [`tests/SourceOracle.lean`](../tests/SourceOracle.lean#L18) · [`tests/source.emel`](../tests/source.emel#L6)
- 2進・10進・16進混在の添字に対する32例を3ターゲットで実行。2演算子の25通り、配列・添字・各分岐の失敗と零除算。評価順と終了値、両出力を照合。boundsの有効化はLean側だけ。 [`tools/targets.py`](../tools/targets.py#L491) · [`tests/index.emel`](../tests/index.emel#L5) · [`tests/IndexOracle.lean`](../tests/IndexOracle.lean#L13)

## text-expression

**文字列から一意な構文木、最適化とArray.getの分岐結果まで**　抽出＋モデル

括弧内の引数1個の全文。整数3基数、変数xとy、算術5演算子、空白・コメント・改行。単項演算子と内部の括弧を除く。式はIntまたはInt64、添字はInt。ホストの読出し・長さと範囲の情報が正しいことを仮定。式の外の配列と分岐は意味を与え、式だけを解析する。

### 仕様

- [`[lex.source]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L5)　2.1 Source files
- [`[lex.comment]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L12)　2.2 Comments
- [`[lex.literal]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L39)　2.4 Literals
- [`[grammar.lex]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L11)　17.2 Lexical grammar
- [`[grammar.expr]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L150)　17.5 Expressions
- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators
- [`[fn.match]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L100)　6.5 match and patterns
- [`[dyn.order]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L5)　14.1 Evaluation order
- [`[dyn.defect]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L41)　14.4 Defect propagation
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers
- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)

### 実装

- [`crates/emela-syntax/src/lexer.rs:31`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer.rs#L31)
- [`crates/emela-resolve/src/hir.rs:310`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-resolve/src/hir.rs#L310)
- [`crates/emela-syntax/src/parser/grammar/expressions.rs:525`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/parser/grammar/expressions.rs#L525)
- [`crates/emela-types/src/body.rs:2001`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-types/src/body.rs#L2001)
- [`crates/emela-core/src/opt/reduce/fold.rs:100`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/fold.rs#L100)
- [`crates/emela-core/src/opt/fusion/option.rs:222`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/fusion/option.rs#L222)
- [`crates/emela-core/src/opt/reduce/bounds.rs:469`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/reduce/bounds.rs#L469)
- [`crates/emela-core/src/opt/analysis/ranges.rs:454`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/src/opt/analysis/ranges.rs#L454)
- [`crates/emela-lir/src/heap/defects.rs:258`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/defects.rs#L258)
- [`crates/emela-lir/src/heap/defects.rs:805`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/defects.rs#L805)
- [`crates/emela-codegen-js/src/emit.rs:834`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit.rs#L834)
- [`crates/emela-codegen-js/src/runtime.mjs:451`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L451)
- [`crates/emela-codegen-js/src/runtime.mjs:456`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L456)
- [`crates/emela-codegen-js/src/runtime.mjs:462`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L462)
- [`crates/emela-codegen-js/src/runtime.mjs:467`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L467)
- [`crates/emela-codegen-c/src/emit/mod.rs:1747`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emit/mod.rs#L1747)
- [`crates/emela-codegen-c/src/emela_runtime.h:328`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h#L328)
- [`crates/emela-codegen-c/src/emela_runtime.h:333`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h#L333)
- [`crates/emela-codegen-c/src/emela_runtime.h:340`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h#L340)
- [`crates/emela-codegen-wasm/src/emit/lower.rs:624`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/lower.rs#L624)
- [`crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs:47`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs#L47)
- [`crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs:83`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs#L83)

### 定理

- [`Emela.TextExpr.relevant`](../Emela/TextExpr.lean#L28)
- [`Emela.TextExpr.unpack_iff`](../Emela/TextExpr.lean#L36)
- [`Emela.TextExpr.chain_iff`](../Emela/TextExpr.lean#L61)
- [`Emela.TextExpr.read_iff`](../Emela/TextExpr.lean#L75)
- [`Emela.TextExpr.unique`](../Emela/TextExpr.lean#L84)
- [`Emela.TextExpr.compile_iff`](../Emela/TextExpr.lean#L95)
- [`Emela.TextExpr.evaluation`](../Emela/TextExpr.lean#L106)
- [`Emela.TextExpr.array_match`](../Emela/TextExpr.lean#L118)
- [`Emela.TextExpr.trivia_congr`](../Emela/TextExpr.lean#L137)
- [`Emela.TextExpr.literal_or_read`](../Emela/TextExpr.lean#L144)
- [`Emela.TextExpr.tail_valid`](../Emela/TextExpr.lean#L161)
- [`Emela.TextExpr.accepted_words`](../Emela/TextExpr.lean#L179)

### 実装との照合

- 空白、改行、コメント、名前、演算子、Unicode文字の11文字から長さ0〜4の全列と添字式125件。emela_syntax::lexの拒否、トークン種類とバイト長を照合。 [`tools/source_checks.py`](../tools/source_checks.py#L22) · [`tests/SourceOracle.lean`](../tests/SourceOracle.lean#L4) · [`tests/source.rs`](../tests/source.rs#L7)
- x・yに3通りの値を与え、3演算子の125通りにコメントなどを挟んだソースを文字列のまま渡す。3ターゲットで配列の読出しと不在の戻り値を比較。 [`tools/source_checks.py`](../tools/source_checks.py#L15) · [`tools/source_checks.py`](../tools/source_checks.py#L39) · [`tests/SourceOracle.lean`](../tests/SourceOracle.lean#L18) · [`tests/source.emel`](../tests/source.emel#L6)

## checked-arithmetic

**検査付き加減算は範囲外のときだけNoneを返し、成功時は元の値を復元できる**　抽出＋モデル

整数5型・3ターゲットのchecked_addとchecked_sub。型の範囲にある全入力。符号・桁上がり・丸め・閾値による判定と値をモデル化。JSの演算精度、Cの符号変換、Wasm命令の実行とOptionの表現を仮定。

### 仕様

- [`[api.int]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L138)　Int (`core/int.emel`)
- [`[api.int64]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L160)　Int64 (`core/int64.emel`)
- [`[api.uint8]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L178)　UInt8 (`core/uint8.emel`)
- [`[api.uint]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L196)　UInt (`core/uint.emel`)
- [`[api.uint64]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L215)　UInt64 (`core/uint64.emel`)
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers

### 実装

- [`crates/emela-core/lib/core/int.emel:25`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/int.emel#L25)
- [`crates/emela-core/lib/core/int.emel:29`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/int.emel#L29)
- [`crates/emela-core/lib/core/int64.emel:17`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/int64.emel#L17)
- [`crates/emela-core/lib/core/int64.emel:21`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/int64.emel#L21)
- [`crates/emela-core/lib/core/uint8.emel:38`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/uint8.emel#L38)
- [`crates/emela-core/lib/core/uint8.emel:42`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/uint8.emel#L42)
- [`crates/emela-core/lib/core/uint.emel:42`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/uint.emel#L42)
- [`crates/emela-core/lib/core/uint.emel:46`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/uint.emel#L46)
- [`crates/emela-core/lib/core/uint64.emel:50`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/uint64.emel#L50)
- [`crates/emela-core/lib/core/uint64.emel:54`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/uint64.emel#L54)
- [`crates/emela-codegen-js/src/emit/builtins.rs:31`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit/builtins.rs#L31)
- [`crates/emela-codegen-js/src/runtime.mjs:1080`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L1080)
- [`crates/emela-codegen-js/src/runtime.mjs:1195`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L1195)
- [`crates/emela-codegen-c/src/emit/builtin.rs:327`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emit/builtin.rs#L327)
- [`crates/emela-codegen-c/src/emela_runtime.c:1065`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.c#L1065)
- [`crates/emela-codegen-c/src/emela_runtime.c:1135`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.c#L1135)
- [`crates/emela-codegen-wasm/src/emit/builtins.rs:732`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/builtins.rs#L732)
- [`crates/emela-codegen-wasm/src/emit/builtins.rs:819`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/builtins.rs#L819)
- [`crates/emela-codegen-wasm/src/emit/runtime/number/option.rs:180`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/option.rs#L180)

### 定理

- [`Emela.Checked.sign_bit`](../Emela/Checked.lean#L43)
- [`Emela.Checked.sign_guard`](../Emela/Checked.lean#L56)
- [`Emela.Checked.precheck_exact`](../Emela/Checked.lean#L63)
- [`Emela.Checked.safe_thresholds`](../Emela/Checked.lean#L69)
- [`Emela.Checked.check_exact`](../Emela/Checked.lean#L76)
- [`Emela.Checked.widened`](../Emela/Checked.lean#L89)
- [`Emela.Checked.payload`](../Emela/Checked.lean#L101)
- [`Emela.Checked.agrees`](../Emela/Checked.lean#L114)
- [`Emela.Checked.some_iff`](../Emela/Checked.lean#L121)
- [`Emela.Checked.none_iff`](../Emela/Checked.lean#L128)
- [`Emela.Checked.recover`](../Emela/Checked.lean#L136)

### 実装との照合

- 整数5型の検査付き加算・減算。UInt8の全65,536組と4型の境界340組を各ターゲットで実行し、Someの中身とNoneをLeanと照合。 [`tools/targets.py`](../tools/targets.py#L448) · [`tests/checked.emel`](../tests/checked.emel#L3) · [`tests/CheckedOracle.lean`](../tests/CheckedOracle.lean#L9)

## checked-index

**検査付き演算で二分探索の加算限界と安全な中央値の式を照合**　抽出＋モデル

0 ≤ low < high ≤ n の全区間で和が表現可能な条件は n ≤ 2の30乗。差を先に取る式ならすべて成功する。現行ライブラリが使う通常の加減算を検査付きに置き換えた場合の性質。

### 仕様

- [`[api.int]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L138)　Int (`core/int.emel`)
- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers

### 実装

- [`crates/emela-core/lib/std/array.emel:228`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L228)
- [`crates/emela-core/lib/core/int.emel:25`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/int.emel#L25)
- [`crates/emela-core/lib/core/int.emel:29`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/int.emel#L29)

### 定理

- [`Emela.CheckedIndex.in_range`](../Emela/CheckedIndex.lean#L8)
- [`Emela.CheckedIndex.sum_limit`](../Emela/CheckedIndex.lean#L11)
- [`Emela.CheckedIndex.safe_value`](../Emela/CheckedIndex.lean#L30)

### 実装との照合

- 7種類の上端に対し、下端を0・上端の半分・最後の位置から選んだ18区間。和と、差を先に取って求めた中央位置のOptionを各ターゲットで照合。 [`tests/checked.emel`](../tests/checked.emel#L13) · [`tests/CheckedOracle.lean`](../tests/CheckedOracle.lean#L17) · [`tools/targets.py`](../tools/targets.py#L467)

## array-bounds

**3ターゲットの配列アクセスの成否が一致**　抽出

スカラー版get/setの添字判定。長さは0〜2147483647、添字は任意の32ビット。アドレス計算やメモリ安全性は範囲外。

### 仕様

- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)
- [`[target]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L1)　16. Targets

### 実装

- [`crates/emela-codegen-js/src/runtime.mjs:1001`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L1001)
- [`crates/emela-codegen-js/src/runtime.mjs:1025`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L1025)
- [`crates/emela-codegen-c/src/emela_runtime.c:862`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.c#L862)
- [`crates/emela-codegen-c/src/emela_runtime.c:869`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.c#L869)
- [`crates/emela-codegen-wasm/src/emit/runtime/array.rs:480`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/array.rs#L480)
- [`crates/emela-codegen-wasm/src/emit/runtime/array.rs:511`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/array.rs#L511)

### 定理

- [`Emela.Arrays.unsigned_bound`](../Emela/Arrays.lean#L13)
- [`Emela.Arrays.get_agreement`](../Emela/Arrays.lean#L19)
- [`Emela.Arrays.set_agreement`](../Emela/Arrays.lean#L29)

### 実装との照合

- 3ターゲットで短絡時の出力、配列の参照と更新・検索、List、Option、Queueの例を比較。 [`tests/main.emel`](../tests/main.emel#L22) · [`tests/rules.expected`](../tests/rules.expected#L1)

## array-update

**配列更新後の長さと全添字の読出し**　モデル

値の列として解釈。共有の有無、コピーのコスト、参照カウントは未証明。

### 仕様

- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)
- [`[dyn.memory]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L66)　14.6 Values and memory

### 実装

- [`crates/emela-codegen-js/src/runtime.mjs:1025`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L1025)
- [`crates/emela-codegen-c/src/emela_runtime.c:869`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.c#L869)

### 定理

- [`Emela.Arrays.get_none_iff`](../Emela/Arrays.lean#L42)
- [`Emela.Arrays.set_defect`](../Emela/Arrays.lean#L47)
- [`Emela.Arrays.read_after_write`](../Emela/Arrays.lean#L52)

### 実装との照合

- 3ターゲットで短絡時の出力、配列の参照と更新・検索、List、Option、Queueの例を比較。 [`tests/main.emel`](../tests/main.emel#L22) · [`tests/rules.expected`](../tests/rules.expected#L1)

## bisect

**二分探索の比較回数と正しい挿入位置**　抽出＋モデル

比較が単一の境界で切り替わり、長さが2の30乗以下なら31回以内に正しい位置を返す。

### 仕様

- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers

### 実装

- [`crates/emela-core/lib/std/array.emel:222`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L222)
- [`crates/emela-core/lib/std/array.emel:226`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L226)

### 定理

- [`Emela.Search.bisection`](../Emela/Search.lean#L24)
- [`Emela.Search.midpoint_small`](../Emela/Search.lean#L53)
- [`Emela.Search.lower_bound`](../Emela/Search.lean#L58)

### 実装との照合

- 候補の差分が中央位置の式だけを変えることを検査。実配列の空・重複・不在・両端を含む7例で両コンパイラを3ターゲットで比較。 [`tests/array-candidate.emel`](../tests/array-candidate.emel#L4) · [`tools/candidates.py`](../tools/candidates.py#L98) · [`candidates/array-midpoint.diff`](../candidates/array-midpoint.diff#L8)
- 3ターゲットで短絡時の出力、配列の参照と更新・検索、List、Option、Queueの例を比較。 [`tests/main.emel`](../tests/main.emel#L22) · [`tests/rules.expected`](../tests/rules.expected#L1)
- lower_bound、bisect、binary_searchの本体を仮想配列で実行。14種類の長さで整列済み160例と未整列23例。現行式と修正候補の両方で挿入位置と一致判定を3ターゲットで比較。 [`tools/targets.py`](../tools/targets.py#L300) · [`tools/targets.py`](../tools/targets.py#L341) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L17) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L34)

## midpoint

**大きい配列で中央の添字が負になる**　反例

長さが2の30乗を超えるすべての非負Intに対し、全要素0で1を探す反例を証明。巨大な配列を確保できるかは範囲外。3ターゲットでは仮想配列の境界例を実行。

### 仕様

- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers

### 実装

- [`crates/emela-core/lib/std/array.emel:228`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L228)

### 定理

- [`Emela.Search.zeros_cut`](../Emela/Search.lean#L69)
- [`Emela.Search.negative_second_midpoint`](../Emela/Search.lean#L73)
- [`Emela.Search.overflow_counterexample`](../Emela/Search.lean#L77)
- [`Emela.Search.negative_midpoint`](../Emela/Search.lean#L84)
- [`Emela.Search.overflow_from`](../Emela/Search.lean#L95)
- [`Emela.Search.overflow_family`](../Emela/Search.lean#L123)
- [`Emela.Search.safe_iff`](../Emela/Search.lean#L128)

### 実装との照合

- lower_bound、bisect、binary_searchの本体を仮想配列で実行。14種類の長さで整列済み160例と未整列23例。現行式と修正候補の両方で挿入位置と一致判定を3ターゲットで比較。 [`tools/targets.py`](../tools/targets.py#L300) · [`tools/targets.py`](../tools/targets.py#L341) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L17) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L34)

## alternative

**桁あふれを避ける中央位置の計算法**　修正候補

代案 low + (high - low) / 2 は非負のInt長の全域で有効。公式mainには未適用。

### 仕様

- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers

### 実装

- [`crates/emela-core/lib/std/array.emel:228`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L228)

### 定理

- [`Emela.Search.candidate_splits`](../Emela/Search.lean#L148)
- [`Emela.Search.candidate_correct`](../Emela/Search.lean#L156)

### 実装との照合

- 候補の差分が中央位置の式だけを変えることを検査。実配列の空・重複・不在・両端を含む7例で両コンパイラを3ターゲットで比較。 [`tests/array-candidate.emel`](../tests/array-candidate.emel#L4) · [`tools/candidates.py`](../tools/candidates.py#L98) · [`candidates/array-midpoint.diff`](../candidates/array-midpoint.diff#L8)
- lower_bound、bisect、binary_searchの本体を仮想配列で実行。14種類の長さで整列済み160例と未整列23例。現行式と修正候補の両方で挿入位置と一致判定を3ターゲットで比較。 [`tools/targets.py`](../tools/targets.py#L300) · [`tools/targets.py`](../tools/targets.py#L341) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L17) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L34)

## binary-search

**整列した配列から最初の一致位置または不在を求める**　抽出＋モデル

比較が小・等・大の順で等値判定と整合する配列。挿入境界の存在から証明。長さが2の30乗以下の現行式が対象。

### 仕様

- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers

### 実装

- [`crates/emela-core/lib/std/array.emel:222`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L222)
- [`crates/emela-core/lib/std/array.emel:226`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L226)
- [`crates/emela-core/lib/std/array.emel:240`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L240)

### 定理

- [`Emela.BinarySearch.formula_agrees`](../Emela/BinarySearch.lean#L35)
- [`Emela.BinarySearch.partition_exists`](../Emela/BinarySearch.lean#L37)
- [`Emela.BinarySearch.correct_at_cut`](../Emela/BinarySearch.lean#L55)
- [`Emela.BinarySearch.lookup_correct`](../Emela/BinarySearch.lean#L75)
- [`Emela.BinarySearch.current_correct`](../Emela/BinarySearch.lean#L88)

### 実装との照合

- 候補の差分が中央位置の式だけを変えることを検査。実配列の空・重複・不在・両端を含む7例で両コンパイラを3ターゲットで比較。 [`tests/array-candidate.emel`](../tests/array-candidate.emel#L4) · [`tools/candidates.py`](../tools/candidates.py#L98) · [`candidates/array-midpoint.diff`](../candidates/array-midpoint.diff#L8)
- 3ターゲットで短絡時の出力、配列の参照と更新・検索、List、Option、Queueの例を比較。 [`tests/main.emel`](../tests/main.emel#L22) · [`tests/rules.expected`](../tests/rules.expected#L1)
- lower_bound、bisect、binary_searchの本体を仮想配列で実行。14種類の長さで整列済み160例と未整列23例。現行式と修正候補の両方で挿入位置と一致判定を3ターゲットで比較。 [`tools/targets.py`](../tools/targets.py#L300) · [`tools/targets.py`](../tools/targets.py#L341) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L17) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L34)

## search-limit

**挿入位置がずれる条件と、binary_searchが値を見落とす境界**　抽出＋モデル

全要素が小さい場合の戻り値をb、正しい挿入位置をcとすると現行の結果はmin(c,b)。値が存在し最初の一致位置がbを超えるときだけ見落とす。単調な比較で全入力の検索が正しい長さの上限は1,073,741,825。

### 仕様

- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers

### 実装

- [`crates/emela-core/lib/std/array.emel:222`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L222)
- [`crates/emela-core/lib/std/array.emel:226`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L226)
- [`crates/emela-core/lib/std/array.emel:228`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L228)
- [`crates/emela-core/lib/std/array.emel:240`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L240)
- [`crates/emela-core/lib/std/array.emel:243`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L243)

### 定理

- [`Emela.SearchLimit.done`](../Emela/SearchLimit.lean#L16)
- [`Emela.SearchLimit.clamp_from`](../Emela/SearchLimit.lean#L22)
- [`Emela.SearchLimit.limit_exists`](../Emela/SearchLimit.lean#L83)
- [`Emela.SearchLimit.clamp`](../Emela/SearchLimit.lean#L91)
- [`Emela.SearchLimit.insertion_iff`](../Emela/SearchLimit.lean#L104)
- [`Emela.SearchLimit.answer`](../Emela/SearchLimit.lean#L109)
- [`Emela.SearchLimit.correct_iff`](../Emela/SearchLimit.lean#L123)
- [`Emela.SearchLimit.last_view`](../Emela/SearchLimit.lean#L135)
- [`Emela.SearchLimit.limit_edges`](../Emela/SearchLimit.lean#L147)
- [`Emela.SearchLimit.missed_family`](../Emela/SearchLimit.lean#L154)
- [`Emela.SearchLimit.safe_iff`](../Emela/SearchLimit.lean#L173)

### 実装との照合

- lower_bound、bisect、binary_searchの本体を仮想配列で実行。14種類の長さで整列済み160例と未整列23例。現行式と修正候補の両方で挿入位置と一致判定を3ターゲットで比較。 [`tools/targets.py`](../tools/targets.py#L300) · [`tools/targets.py`](../tools/targets.py#L341) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L17) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L34)

## search-targets

**未整列でも全ターゲットで同じ探索結果になり、比較回数は対数で抑えられる**　抽出＋モデル

各反復の加算、2での除算、添字の増分を3ターゲットの32ビット演算で評価。配列参照の境界判定も対象。比較は全域で添字ごとに同じ値を返すと仮定。二分探索部分は長さ0なら0回、正なら最大⌊log₂ n⌋+1回。要素の比較コストや実メモリは含めない。

### 仕様

- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers
- [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161)　6.6 Operators

### 実装

- [`crates/emela-core/lib/std/array.emel:226`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L226)
- [`crates/emela-core/lib/std/array.emel:240`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L240)
- [`crates/emela-codegen-js/src/runtime.mjs:1001`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L1001)
- [`crates/emela-codegen-c/src/emela_runtime.c:862`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.c#L862)
- [`crates/emela-codegen-wasm/src/emit/runtime/array.rs:480`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/array.rs#L480)
- [`crates/emela-codegen-js/src/runtime.mjs:451`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/runtime.mjs#L451)
- [`crates/emela-codegen-js/src/emit.rs:834`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-js/src/emit.rs#L834)
- [`crates/emela-codegen-c/src/emit/mod.rs:1747`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emit/mod.rs#L1747)
- [`crates/emela-codegen-c/src/emela_runtime.h:328`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h#L328)
- [`crates/emela-codegen-c/src/emela_runtime.h:333`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-c/src/emela_runtime.h#L333)
- [`crates/emela-codegen-wasm/src/emit/lower.rs:624`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/lower.rs#L624)
- [`crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs:47`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-codegen-wasm/src/emit/runtime/number/numeric.rs#L47)
- [`crates/emela-lir/src/heap/defects.rs:258`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/defects.rs#L258)
- [`crates/emela-lir/src/heap/defects.rs:805`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lir/src/heap/defects.rs#L805)

### 定理

- [`Emela.SearchRun.decode`](../Emela/SearchRun.lean#L15)
- [`Emela.SearchRun.plus`](../Emela/SearchRun.lean#L25)
- [`Emela.SearchRun.half_range`](../Emela/SearchRun.lean#L31)
- [`Emela.SearchRun.divide`](../Emela/SearchRun.lean#L35)
- [`Emela.SearchRun.wrap`](../Emela/SearchRun.lean#L54)
- [`Emela.SearchRun.probe_eq`](../Emela/SearchRun.lean#L57)
- [`Emela.SearchRun.increment`](../Emela/SearchRun.lean#L62)
- [`Emela.SearchRun.simulation`](../Emela/SearchRun.lean#L85)
- [`Emela.SearchRun.settles`](../Emela/SearchRun.lean#L110)
- [`Emela.SearchRun.permits_iff`](../Emela/SearchRun.lean#L159)
- [`Emela.SearchRun.access_eq`](../Emela/SearchRun.lean#L171)
- [`Emela.SearchRun.less_eq`](../Emela/SearchRun.lean#L183)
- [`Emela.SearchRun.read_eq`](../Emela/SearchRun.lean#L196)
- [`Emela.SearchRun.arbitrary`](../Emela/SearchRun.lean#L206)
- [`Emela.SearchRun.logarithmic`](../Emela/SearchRun.lean#L224)
- [`Emela.SearchRun.find_eq`](../Emela/SearchRun.lean#L239)
- [`Emela.SearchRun.all_targets`](../Emela/SearchRun.lean#L246)

### 実装との照合

- lower_bound、bisect、binary_searchの本体を仮想配列で実行。14種類の長さで整列済み160例と未整列23例。現行式と修正候補の両方で挿入位置と一致判定を3ターゲットで比較。 [`tools/targets.py`](../tools/targets.py#L300) · [`tools/targets.py`](../tools/targets.py#L341) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L17) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L34)

## missed-match

**末尾だけにある検索値を見落とす場合**　反例

15億要素の最後だけが1、残りは0。仮想配列上で現行式はNone、修正候補はSome(1499999999)。

### 仕様

- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers

### 実装

- [`crates/emela-core/lib/std/array.emel:228`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L228)
- [`crates/emela-core/lib/std/array.emel:240`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L240)

### 定理

- [`Emela.BinarySearch.missed_last`](../Emela/BinarySearch.lean#L100)

### 実装との照合

- lower_bound、bisect、binary_searchの本体を仮想配列で実行。14種類の長さで整列済み160例と未整列23例。現行式と修正候補の両方で挿入位置と一致判定を3ターゲットで比較。 [`tools/targets.py`](../tools/targets.py#L300) · [`tools/targets.py`](../tools/targets.py#L341) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L17) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L34)

## binary-alternative

**桁あふれを避けた二分探索で最初の一致を返す**　修正候補

非負のInt長の全域。比較が等値判定と整合し、検索値に対して単調であると仮定する。

### 仕様

- [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403)　Std.Array (`std/array.emel`)
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers

### 実装

- [`crates/emela-core/lib/std/array.emel:240`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/array.emel#L240)

### 定理

- [`Emela.BinarySearch.candidate_correct`](../Emela/BinarySearch.lean#L93)

### 実装との照合

- 候補の差分が中央位置の式だけを変えることを検査。実配列の空・重複・不在・両端を含む7例で両コンパイラを3ターゲットで比較。 [`tests/array-candidate.emel`](../tests/array-candidate.emel#L4) · [`tools/candidates.py`](../tools/candidates.py#L98) · [`candidates/array-midpoint.diff`](../candidates/array-midpoint.diff#L8)
- lower_bound、bisect、binary_searchの本体を仮想配列で実行。14種類の長さで整列済み160例と未整列23例。現行式と修正候補の両方で挿入位置と一致判定を3ターゲットで比較。 [`tools/targets.py`](../tools/targets.py#L300) · [`tools/targets.py`](../tools/targets.py#L341) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L17) · [`tests/SearchOracle.lean`](../tests/SearchOracle.lean#L34)

## ordered-predicates

**Map と Set の any・all は中順の最初の決定または失敗で止まる**　抽出＋モデル

有限二分木の中順がキー順で、各要素に対する述語の結果が固定という前提。呼出し列と値・失敗を比較。平衡化、比較関数、効果による述語の変化は範囲外。

### 仕様

- [`[api.std.map]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L439)　Std.Map (`std/map.emel`)
- [`[api.std.set]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L466)　Std.Set (`std/set.emel`)
- [`[lib.api-rules]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/15-stdlib.md#L244)　15.4 API conventions
- [`[dyn.order]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L5)　14.1 Evaluation order

### 実装

- [`crates/emela-core/lib/std/map.emel:142`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/map.emel#L142)
- [`crates/emela-core/lib/std/map.emel:150`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/map.emel#L150)
- [`crates/emela-core/lib/std/set.emel:54`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/set.emel#L54)
- [`crates/emela-core/lib/std/set.emel:59`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/std/set.emel#L59)

### 定理

- [`Emela.OrderedPredicates.scan_append`](../Emela/OrderedPredicates.lean#L31)
- [`Emela.OrderedPredicates.tree_order`](../Emela/OrderedPredicates.lean#L41)
- [`Emela.OrderedPredicates.all_visited`](../Emela/OrderedPredicates.lean#L47)
- [`Emela.OrderedPredicates.first_stop`](../Emela/OrderedPredicates.lean#L55)
- [`Emela.OrderedPredicates.any_result`](../Emela/OrderedPredicates.lean#L62)
- [`Emela.OrderedPredicates.all_result`](../Emela/OrderedPredicates.lean#L71)
- [`Emela.OrderedPredicates.set_projection`](../Emela/OrderedPredicates.lean#L80)

### 実装との照合

- Map・Set の any・all で、空入力、決定、失敗、最後まで続く場合の呼出し列と結果を3ターゲットでLeanと照合。 [`tests/ordered.emel`](../tests/ordered.emel#L7) · [`tests/OrderedOracle.lean`](../tests/OrderedOracle.lean#L6) · [`tools/targets.py`](../tools/targets.py#L585)

## lists

**Listの畳み込み、順序、分割、添字、長さ**　モデル

有限リストと純粋な全域関数。長さの計算は32ビットで表現できる場合。参照共有や実メモリの使用量は含まない。

### 仕様

- [`[api.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L29)　List (`core/list.emel`)
- [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11)　16.1 Numbers

### 実装

- [`crates/emela-core/lib/core/list.emel:32`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L32)
- [`crates/emela-core/lib/core/list.emel:90`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L90)
- [`crates/emela-core/lib/core/list.emel:85`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L85)
- [`crates/emela-core/lib/core/list.emel:98`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L98)
- [`crates/emela-core/lib/core/list.emel:11`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L11)
- [`crates/emela-core/lib/core/list.emel:27`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L27)
- [`crates/emela-core/lib/core/list.emel:108`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L108)
- [`crates/emela-core/lib/core/list.emel:206`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L206)
- [`crates/emela-core/lib/core/list.emel:215`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L215)
- [`crates/emela-core/lib/core/list.emel:114`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L114)
- [`crates/emela-core/lib/core/list.emel:161`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L161)
- [`crates/emela-core/lib/core/list.emel:243`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L243)
- [`crates/emela-core/lib/core/list.emel:44`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L44)
- [`crates/emela-core/lib/core/list.emel:60`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L60)
- [`crates/emela-core/lib/core/list.emel:173`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L173)
- [`crates/emela-core/lib/core/list.emel:185`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L185)

### 定理

- [`Emela.Lists.fold_left`](../Emela/Lists.lean#L12)
- [`Emela.Lists.reverse_onto`](../Emela/Lists.lean#L20)
- [`Emela.Lists.reverse_order`](../Emela/Lists.lean#L27)
- [`Emela.Lists.append_order`](../Emela/Lists.lean#L30)
- [`Emela.Lists.map_order`](../Emela/Lists.lean#L36)
- [`Emela.Lists.filter_order`](../Emela/Lists.lean#L47)
- [`Emela.Lists.flatten_order`](../Emela/Lists.lean#L58)
- [`Emela.Lists.flat_map_order`](../Emela/Lists.lean#L62)
- [`Emela.Lists.filter_map_order`](../Emela/Lists.lean#L74)
- [`Emela.Lists.partition_order`](../Emela/Lists.lean#L85)
- [`Emela.Lists.zip_order`](../Emela/Lists.lean#L99)
- [`Emela.Lists.zip_shorter`](../Emela/Lists.lean#L105)
- [`Emela.Lists.unzip_order`](../Emela/Lists.lean#L112)
- [`Emela.Lists.count_exact`](../Emela/Lists.lean#L120)
- [`Emela.Lists.get_index`](../Emela/Lists.lean#L133)
- [`Emela.Lists.take_order`](../Emela/Lists.lean#L154)
- [`Emela.Lists.drop_order`](../Emela/Lists.lean#L164)
- [`Emela.Lists.split_reconstruct`](../Emela/Lists.lean#L173)

### 実装との照合

- 3ターゲットで短絡時の出力、配列の参照と更新・検索、List、Option、Queueの例を比較。 [`tests/main.emel`](../tests/main.emel#L22) · [`tests/rules.expected`](../tests/rules.expected#L1)

## stable-sort

**Listの安定ソートの停止、整列、要素と同順位の順序の保存**　抽出＋モデル

左右の選択を抽出。純粋で全域な比較が全前順序を定めると仮定する。2のk乗個以下ならk回以内のマージ段階で終わる。スタックと各段階の実時間は範囲外。

### 仕様

- [`[api.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L29)　List (`core/list.emel`)
- [`[trait.builtin]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/10-traits.md#L156)　10.6 Built-in traits

### 実装

- [`crates/emela-core/lib/core/list.emel:287`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L287)
- [`crates/emela-core/lib/core/list.emel:250`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L250)
- [`crates/emela-core/lib/core/list.emel:254`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L254)
- [`crates/emela-core/lib/core/list.emel:262`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L262)
- [`crates/emela-core/lib/core/list.emel:275`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/list.emel#L275)

### 定理

- [`Emela.StableSort.ties_go_left`](../Emela/StableSort.lean#L19)
- [`Emela.StableSort.merge_order`](../Emela/StableSort.lean#L30)
- [`Emela.StableSort.skip_left`](../Emela/StableSort.lean#L46)
- [`Emela.StableSort.merge_stable`](../Emela/StableSort.lean#L58)
- [`Emela.StableSort.pairs_order`](../Emela/StableSort.lean#L86)
- [`Emela.StableSort.halves`](../Emela/StableSort.lean#L91)
- [`Emela.StableSort.one_pass`](../Emela/StableSort.lean#L101)
- [`Emela.StableSort.merging`](../Emela/StableSort.lean#L136)
- [`Emela.StableSort.stable_sort`](../Emela/StableSort.lean#L166)

### 実装との照合

- 3ターゲットで短絡時の出力、配列の参照と更新・検索、List、Option、Queueの例を比較。 [`tests/main.emel`](../tests/main.emel#L22) · [`tests/rules.expected`](../tests/rules.expected#L1)

## option

**Optionの6関数と合成則、失敗時の値**　抽出

任意の要素型と純粋な全域関数。コンストラクタとパターンの対応は抽出器を信頼する。

### 仕様

- [`[api.option]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L77)　Option (`core/option.emel`)
- [`[error.fail]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L20)　7.2 fail

### 実装

- [`crates/emela-core/lib/core/option.emel:7`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/option.emel#L7)
- [`crates/emela-core/lib/core/option.emel:49`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/option.emel#L49)

### 定理

- [`Emela.Library.option_observations`](../Emela/Library.lean#L10)
- [`Emela.Library.option_map`](../Emela/Library.lean#L14)
- [`Emela.Library.option_and_then`](../Emela/Library.lean#L17)
- [`Emela.Library.option_fusion`](../Emela/Library.lean#L20)
- [`Emela.Library.option_associative`](../Emela/Library.lean#L23)
- [`Emela.Library.exact_failure`](../Emela/Library.lean#L26)
- [`Emela.Library.or_fail_preserves`](../Emela/Library.lean#L29)

### 実装との照合

- 3ターゲットで短絡時の出力、配列の参照と更新・検索、List、Option、Queueの例を比較。 [`tests/main.emel`](../tests/main.emel#L22) · [`tests/rules.expected`](../tests/rules.expected#L1)

## result

**実験機能Resultの5関数とペイロード保存**　抽出

OkとErrをLeanのExceptで表す。機能フラグによる可視性は未証明。

### 仕様

- [`[api.result]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L92)　Result (`core/result.emel`)

### 実装

- [`crates/emela-core/lib/core/result.emel:9`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/result.emel#L9)

### 定理

- [`Emela.Library.result_observations`](../Emela/Library.lean#L32)
- [`Emela.Library.result_preserves_payload`](../Emela/Library.lean#L38)

### 実装との照合

- 実験機能option-error-operatorsを有効にし、3ターゲットでBoolの不正入力保存とResultの5関数を確認。 [`tests/library.emel`](../tests/library.emel#L37) · [`tests/library.emel`](../tests/library.emel#L52) · [`tools/targets.py`](../tools/targets.py#L601)

## bool-text

**Boolの表示と解析、失敗時の入力保存**　抽出

文字列はLeanのString。ParseErrorの入力フィールドを扱う。

### 仕様

- [`[api.bool]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L131)　Bool (`core/bool.emel`)

### 実装

- [`crates/emela-core/lib/core/bool.emel:4`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/bool.emel#L4)
- [`crates/emela-core/lib/core/bool.emel:13`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/core/bool.emel#L13)

### 定理

- [`Emela.Library.bool_roundtrip`](../Emela/Library.lean#L42)
- [`Emela.Library.bool_parse_exact`](../Emela/Library.lean#L45)

### 実装との照合

- 実験機能option-error-operatorsを有効にし、3ターゲットでBoolの不正入力保存とResultの5関数を確認。 [`tests/library.emel`](../tests/library.emel#L37) · [`tests/library.emel`](../tests/library.emel#L52) · [`tools/targets.py`](../tools/targets.py#L601)

## line

**2本のリストで表す待ち列とFIFOの一致**　モデル

セルの変更は原子的と仮定。カウンタは自然数。前面リストの不変条件を外した場合の反例を含む。

### 仕様

- [`[task.queue]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L282)　11.9 Queue

### 実装

- [`crates/emela-core/lib/rootstock/line.emel:15`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/rootstock/line.emel#L15)
- [`crates/emela-core/lib/rootstock/line.emel:22`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/rootstock/line.emel#L22)

### 定理

- [`Emela.Line.valid_empty`](../Emela/Line.lean#L39)
- [`Emela.Line.zero_iff_empty`](../Emela/Line.lean#L41)
- [`Emela.Line.push_spec`](../Emela/Line.lean#L46)
- [`Emela.Line.shift_spec`](../Emela/Line.lean#L63)
- [`Emela.Line.shift_some`](../Emela/Line.lean#L86)
- [`Emela.Line.shift_none`](../Emela/Line.lean#L93)
- [`Emela.Line.size_equation_is_insufficient`](../Emela/Line.lean#L100)

### 実装との照合

- 3ターゲットで短絡時の出力、配列の参照と更新・検索、List、Option、Queueの例を比較。 [`tests/main.emel`](../tests/main.emel#L22) · [`tests/rules.expected`](../tests/rules.expected#L1)

## queue

**受理、取り出し、閉鎖の任意の操作列で順序と容量を保存**　モデル

待機者のいないtry_offer・try_take・closeの逐次化。実行可能性や公平性、割り込みは含まない。

### 仕様

- [`[task.queue]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L282)　11.9 Queue
- [`[api.std.queue]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L820)　Std.Queue (`std/queue.emel`)

### 実装

- [`crates/emela-core/lib/rootstock/runtime.emel:129`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/rootstock/runtime.emel#L129)
- [`crates/emela-core/lib/rootstock/runtime.emel:143`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/rootstock/runtime.emel#L143)
- [`crates/emela-core/lib/rootstock/runtime.emel:167`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/rootstock/runtime.emel#L167)

### 定理

- [`Emela.Queue.offer_iff`](../Emela/Queue.lean#L49)
- [`Emela.Queue.step_conserves`](../Emela/Queue.lean#L54)
- [`Emela.Queue.trace_conserves`](../Emela/Queue.lean#L79)
- [`Emela.Queue.fifo`](../Emela/Queue.lean#L90)
- [`Emela.Queue.closed_step`](../Emela/Queue.lean#L97)
- [`Emela.Queue.close_idempotent`](../Emela/Queue.lean#L105)
- [`Emela.Queue.after_close`](../Emela/Queue.lean#L108)
- [`Emela.Queue.close_preserves_order`](../Emela/Queue.lean#L117)
- [`Emela.Queue.bounded_counter`](../Emela/Queue.lean#L127)

### 実装との照合

- 3ターゲットで短絡時の出力、配列の参照と更新・検索、List、Option、Queueの例を比較。 [`tests/main.emel`](../tests/main.emel#L22) · [`tests/rules.expected`](../tests/rules.expected#L1)

## semaphore

**許可数の保存、先着順、追い越し禁止**　モデル

有効な待機要求と保有数以内の解放を仮定。グラント1回の計算を扱う。

### 仕様

- [`[task.semaphore]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L222)　11.8 Semaphore
- [`[api.std.semaphore]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L805)　Std.Semaphore (`std/semaphore.emel`)

### 実装

- [`crates/emela-core/lib/rootstock/runtime.emel:219`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/rootstock/runtime.emel#L219)
- [`crates/emela-core/lib/rootstock/runtime.emel:246`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-core/lib/rootstock/runtime.emel#L246)

### 定理

- [`Emela.Semaphore.grant_spec`](../Emela/Semaphore.lean#L35)
- [`Emela.Semaphore.cannot_skip`](../Emela/Semaphore.lean#L52)
- [`Emela.Semaphore.release_conserves`](../Emela/Semaphore.lean#L56)
- [`Emela.Semaphore.try_exact`](../Emela/Semaphore.lean#L75)
- [`Emela.Semaphore.no_barging`](../Emela/Semaphore.lean#L81)

### 実装との照合

- 3ターゲットで全許可の取得、残数ゼロ時の再取得失敗、解放後の残数を照合。待機者なし。 [`tests/library.emel`](../tests/library.emel#L56) · [`tools/targets.py`](../tools/targets.py#L601)

## targets

**ターゲット名と外部言語名の対応、CLIフラグの優先順位**　抽出＋モデル

3ターゲットの名前・外部言語・引数変換は抽出。選択順は手書き。依存関係との互換性判定は含まない。

### 仕様

- [`[cmd.build]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L5)　emela check, build, run
- [`[ext.decl]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/12-external.md#L7)　12.1 Declaration
- [`[target.native]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/native.md#L1)　16.7 The native target

### 実装

- [`crates/emela-driver/src/target.rs:23`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/target.rs#L23)
- [`crates/emela-driver/src/target.rs:43`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/target.rs#L43)
- [`crates/emela-cli/src/main.rs:214`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-cli/src/main.rs#L214)
- [`crates/emela-cli/src/main.rs:528`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-cli/src/main.rs#L528)

### 定理

- [`Emela.Targets.vocabulary`](../Emela/Targets.lean#L19)
- [`Emela.Targets.roundtrip`](../Emela/Targets.lean#L23)
- [`Emela.Targets.accepted_names`](../Emela/Targets.lean#L26)
- [`Emela.Targets.native_spelling`](../Emela/Targets.lean#L31)
- [`Emela.Targets.flag_priority`](../Emela/Targets.lean#L42)
- [`Emela.Targets.project_selection`](../Emela/Targets.lean#L45)

### 実装との照合

- ドライバの3ターゲットの名称・言語・既定値と無効名をRustの公開関数で照合。 [`tests/tools.rs`](../tests/tools.rs#L25)

## format

**整形後の検査と、CLI・エディタ・プレイグラウンドの結果**　モデル

読める単一ファイルと正規化後のトークン列を仮定。失敗時の原文保持、変更の通知、check時の無書込を扱う。プリンタ自体は含まない。

### 仕様

- [`[fmt]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L1)　formatter
- [`[fmt.io]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L5)　Input and output
- [`[cmd.fmt]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L241)　emela fmt
- [`[lsp.formatting]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L56)　Formatting

### 実装

- [`crates/emela-fmt/src/lib.rs:164`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-fmt/src/lib.rs#L164)
- [`crates/emela-driver/src/command/fmt.rs:186`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/fmt.rs#L186)
- [`crates/emela-cli/src/main.rs:869`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-cli/src/main.rs#L869)
- [`crates/emela-lsp/src/server.rs:472`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/server.rs#L472)
- [`crates/emela-playground/src/lib.rs:74`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-playground/src/lib.rs#L74)

### 定理

- [`Emela.Formatting.accepted_exactly`](../Emela/Formatting.lean#L29)
- [`Emela.Formatting.rejected_untouched`](../Emela/Formatting.lean#L71)
- [`Emela.Formatting.clients_agree`](../Emela/Formatting.lean#L77)
- [`Emela.Formatting.read_only`](../Emela/Formatting.lean#L84)

### 実装との照合

- CLIで変更検出時の無書込、コメント保持、2回目の不変性、不正な構文を含む原文の保持を確認。 [`tools/targets.py`](../tools/targets.py#L420)

## public-signature

**公開関数で W3003 が生じる条件と補う注釈、補完後に再適用しても変わらないこと**　抽出＋モデル

解決済みの型と位置があり、可視なエラー・効果の有無を入力とする。テキスト編集は実例で検査し、型推論の保存は扱わない。

### 仕様

- [`[module.pub-signature]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L90)　4.5 Type annotations on public functions
- [`[cmd.lint]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L259)　emela lint
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-driver/src/check/lints.rs:32`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/check/lints.rs#L32)
- [`crates/emela-driver/src/diagnostic/code.rs:108`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/code.rs#L108)
- [`crates/emela-driver/src/ide/actions.rs:175`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/ide/actions.rs#L175)

### 定理

- [`Emela.PublicSignature.registered`](../Emela/PublicSignature.lean#L23)
- [`Emela.PublicSignature.trigger`](../Emela/PublicSignature.lean#L25)
- [`Emela.PublicSignature.fails_iff`](../Emela/PublicSignature.lean#L31)
- [`Emela.PublicSignature.uses_iff`](../Emela/PublicSignature.lean#L36)
- [`Emela.PublicSignature.fixed`](../Emela/PublicSignature.lean#L45)
- [`Emela.PublicSignature.idempotent`](../Emela/PublicSignature.lean#L49)

### 実装との照合

- 公開関数4件の警告位置と補う注釈、非公開・記入済みの対照例、lint --fix を2回適用した結果を実機で照合。 [`tests/annotations.emel`](../tests/annotations.emel#L7) · [`tools/diagnostic_checks.py`](../tools/diagnostic_checks.py#L43)

## diagnostic-codes

**診断番号の範囲と重複、廃止番号、公式一覧と2つの公開コード表の差分**　抽出＋モデル

仕様のCode欄214件と構文解析器50種類・ドライバ158定数が参照する204番号。廃止後も定数が残る番号はE4202に限る。各診断の発生条件や過去版を通じた一意性は対象外。

### 仕様

- [`[diag]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L1)　Appendix A. Diagnostic codes
- [`[diag.bands]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L37)　Bands
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-syntax/src/diagnostic.rs:23`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/diagnostic.rs#L23)
- [`crates/emela-syntax/src/diagnostic.rs:137`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/diagnostic.rs#L137)
- [`crates/emela-syntax/src/diagnostic.rs:195`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/diagnostic.rs#L195)
- [`crates/emela-driver/src/diagnostic/code.rs:17`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/code.rs#L17)
- [`crates/emela-driver/src/diagnostic/code.rs:66`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/code.rs#L66)
- [`crates/emela-driver/src/diagnostic/code.rs:278`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/code.rs#L278)

### 定理

- [`Emela.DiagnosticCodes.rising_iff`](../Emela/DiagnosticCodes.lean#L20)
- [`Emela.DiagnosticCodes.no_repeats`](../Emela/DiagnosticCodes.lean#L29)
- [`Emela.DiagnosticCodes.number_ranges`](../Emela/DiagnosticCodes.lean#L33)
- [`Emela.DiagnosticCodes.stage`](../Emela/DiagnosticCodes.lean#L39)
- [`Emela.DiagnosticCodes.cardinalities`](../Emela/DiagnosticCodes.lean#L51)
- [`Emela.DiagnosticCodes.put_perm`](../Emela/DiagnosticCodes.lean#L59)
- [`Emela.DiagnosticCodes.combined`](../Emela/DiagnosticCodes.lean#L68)
- [`Emela.DiagnosticCodes.mem_combined`](../Emela/DiagnosticCodes.lean#L75)
- [`Emela.DiagnosticCodes.union_table`](../Emela/DiagnosticCodes.lean#L79)
- [`Emela.DiagnosticCodes.alias_table`](../Emela/DiagnosticCodes.lean#L81)
- [`Emela.DiagnosticCodes.syntax_warning`](../Emela/DiagnosticCodes.lean#L84)
- [`Emela.DiagnosticCodes.separated`](../Emela/DiagnosticCodes.lean#L90)
- [`Emela.DiagnosticCodes.entry_iff`](../Emela/DiagnosticCodes.lean#L95)
- [`Emela.DiagnosticCodes.registered`](../Emela/DiagnosticCodes.lean#L106)
- [`Emela.DiagnosticCodes.difference`](../Emela/DiagnosticCodes.lean#L110)
- [`Emela.DiagnosticCodes.retired_codes`](../Emela/DiagnosticCodes.lean#L117)
- [`Emela.DiagnosticCodes.retired_still_bound`](../Emela/DiagnosticCodes.lean#L123)
- [`Emela.DiagnosticCodes.lint_registered`](../Emela/DiagnosticCodes.lean#L125)
- [`Emela.DiagnosticCodes.markup_codes`](../Emela/DiagnosticCodes.lean#L128)

### 実装との照合

- コンパイルした50種類のDiagnosticCodeの表示と警告判定、ドライバの158定数を読出す。依存先4つの部分集合の全256対で最初の重複キーと診断番号をLeanと比較。 [`tools/diagnostic_checks.py`](../tools/diagnostic_checks.py#L13) · [`tests/diagnostics.rs`](../tests/diagnostics.rs#L14) · [`tests/DiagnosticOracle.lean`](../tests/DiagnosticOracle.lean#L8)

## manifest-overlap

**通常依存とテスト依存に共通のPomeがあるときだけ重複として拒否する**　抽出＋モデル

要件の読取り、版と名前の検査に成功した後の正規化済みキー列。dev側の反復順で最初の共通キーを返す。TOML構文や依存の取得は対象外。

### 仕様

- [`[module.pome]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L155)　4.7 Pome
- [`[pome.manifest]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/pome.md#L5)　Pome.toml
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-pome/src/manifest.rs:160`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/manifest.rs#L160)
- [`crates/emela-pome/src/manifest.rs:183`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/manifest.rs#L183)
- [`crates/emela-driver/src/project/pome.rs:23`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/pome.rs#L23)
- [`crates/emela-cli/src/pome.rs:138`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-cli/src/pome.rs#L138)

### 定理

- [`Emela.ManifestCheck.overlap_iff`](../Emela/ManifestCheck.lean#L11)
- [`Emela.ManifestCheck.no_conflict`](../Emela/ManifestCheck.lean#L15)
- [`Emela.ManifestCheck.least_in_order`](../Emela/ManifestCheck.lean#L19)

### 実装との照合

- コンパイルした50種類のDiagnosticCodeの表示と警告判定、ドライバの158定数を読出す。依存先4つの部分集合の全256対で最初の重複キーと診断番号をLeanと比較。 [`tools/diagnostic_checks.py`](../tools/diagnostic_checks.py#L13) · [`tests/diagnostics.rs`](../tests/diagnostics.rs#L14) · [`tests/DiagnosticOracle.lean`](../tests/DiagnosticOracle.lean#L8)
- 依存重複、ifガード、括弧なしのProcessと各対照例。checkの標準エラーとcompiler checkのrenderedを比較し、JSONのコード、重大度、終了状態を確認。 [`tools/diagnostic_checks.py`](../tools/diagnostic_checks.py#L94) · [`tests/duplicate.toml`](../tests/duplicate.toml#L9) · [`tests/guard.emel`](../tests/guard.emel#L3)

## manifest-code

**通常依存とテスト依存の重複をE2308で拒否し、共通のキーがある場合に限って旧版と結果が変わる**　抽出＋モデル

重複検査に到達した正規化済みキー列について継続の可否と番号を扱う。旧版は番号なしで拒否するモデル。両コマンドの表示とPome.tomlの位置は具体例で確認。

### 仕様

- [`[module.pome]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L155)　4.7 Pome
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List
- [`[cmd.compiler]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L167)　emela compiler
- [`[cmd.build]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L5)　emela check, build, run

### 実装

- [`crates/emela-pome/src/manifest.rs:183`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/manifest.rs#L183)
- [`crates/emela-driver/src/project/pome.rs:23`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/pome.rs#L23)
- [`crates/emela-cli/src/pome.rs:138`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-cli/src/pome.rs#L138)
- [`crates/emela-cli/src/main.rs:1120`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-cli/src/main.rs#L1120)
- [`crates/emela-cli/src/main.rs:1105`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-cli/src/main.rs#L1105)
- [`crates/emela-pome/src/project.rs:47`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/project.rs#L47)
- [`crates/emela-driver/src/project/pome.rs:124`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/project/pome.rs#L124)
- [`crates/emela-driver/src/diagnostic/code.rs:80`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/code.rs#L80)
- [`crates/emela-cli/src/main.rs:1009`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-cli/src/main.rs#L1009)
- [`crates/emela-driver/src/command/compiler.rs:94`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/compiler.rs#L94)
- [`crates/emela-driver/src/command/compiler.rs:321`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/compiler.rs#L321)

### 定理

- [`Emela.ManifestCheck.spec_iff`](../Emela/ManifestCheck.lean#L37)
- [`Emela.ManifestCheck.detects`](../Emela/ManifestCheck.lean#L41)
- [`Emela.ManifestCheck.code_matches`](../Emela/ManifestCheck.lean#L46)
- [`Emela.ManifestCheck.changed_exactly_on_duplicates`](../Emela/ManifestCheck.lean#L59)
- [`Emela.ManifestCheck.any_duplicate`](../Emela/ManifestCheck.lean#L64)
- [`Emela.ManifestCheck.collision_registered`](../Emela/ManifestCheck.lean#L68)

### 実装との照合

- 依存重複、ifガード、括弧なしのProcessと各対照例。checkの標準エラーとcompiler checkのrenderedを比較し、JSONのコード、重大度、終了状態を確認。 [`tools/diagnostic_checks.py`](../tools/diagnostic_checks.py#L94) · [`tests/duplicate.toml`](../tests/duplicate.toml#L9) · [`tests/guard.emel`](../tests/guard.emel#L3)

## diagnostic-transition

**ガードのifと引数のないProcessの診断は異なる改訂段階に対応する**　版による差

ifガードのW1401は0.30より前、丸括弧なしのE4108は0.30以降に対応する。同一の0.xの版番号では両方を説明できない。開発中の個別移行が対象。

### 仕様

- [`[fn.match]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L100)　6.5 match and patterns
- [`[grammar.expr]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L150)　17.5 Expressions
- [`[effect.with]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L109)　8.3 with
- [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54)　List

### 実装

- [`crates/emela-syntax/src/validation.rs:150`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/validation.rs#L150)
- [`crates/emela-syntax/src/diagnostic.rs:188`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/diagnostic.rs#L188)
- [`crates/emela-driver/src/diagnostic/code.rs:208`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/code.rs#L208)
- [`crates/emela-driver/src/diagnostic/types.rs:1039`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/diagnostic/types.rs#L1039)

### 定理

- [`Emela.Transitions.guard_iff`](../Emela/Transitions.lean#L8)
- [`Emela.Transitions.no_single_minor`](../Emela/Transitions.lean#L11)
- [`Emela.Transitions.pair_at_main`](../Emela/Transitions.lean#L19)

### 実装との照合

- 依存重複、ifガード、括弧なしのProcessと各対照例。checkの標準エラーとcompiler checkのrenderedを比較し、JSONのコード、重大度、終了状態を確認。 [`tools/diagnostic_checks.py`](../tools/diagnostic_checks.py#L94) · [`tests/duplicate.toml`](../tests/duplicate.toml#L9) · [`tests/guard.emel`](../tests/guard.emel#L3)

## diagnostic-location

**UTF-8の同じ位置をコマンドの診断とエディタの範囲に変換**　抽出＋モデル

JSONは行とコードポイントを1から数え、LSPは行とUTF-16単位を0から数える。行索引がLFの数と行頭を正しく返すと仮定。式のトークン境界ではファイル長に1を加えても32ビットに収まるとき。文字列の切出しと単位変換を扱い、診断する箇所の選択や端末での表示幅は除く。

### 仕様

- [`[lex.source]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L5)　2.1 Source files
- [`[diag]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L1)　Appendix A. Diagnostic codes
- [`[cmd.compiler]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L167)　emela compiler
- [`[lsp]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L1)　Language server
- [`[lsp.diagnostics]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L38)　Diagnostics

### 実装

- [`crates/emela-driver/src/command/compiler.rs:360`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/compiler.rs#L360)
- [`crates/emela-driver/src/command/compiler.rs:321`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/command/compiler.rs#L321)
- [`crates/emela-driver/src/source.rs:46`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/source.rs#L46)
- [`crates/emela-syntax/src/lexer.rs:259`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-syntax/src/lexer.rs#L259)
- [`crates/emela-lsp/src/convert.rs:80`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/convert.rs#L80)
- [`crates/emela-lsp/src/convert.rs:266`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/convert.rs#L266)

### 定理

- [`Emela.Positions.split_line`](../Emela/Positions.lean#L99)
- [`Emela.Positions.line_without_lf`](../Emela/Positions.lean#L103)
- [`Emela.Positions.sum_octets`](../Emela/Positions.lean#L111)
- [`Emela.Positions.column_exact`](../Emela/Positions.lean#L116)
- [`Emela.Positions.decode_string`](../Emela/Positions.lean#L125)
- [`Emela.Positions.slice`](../Emela/Positions.lean#L128)
- [`Emela.Positions.command_position`](../Emela/Positions.lean#L140)
- [`Emela.Positions.as_offset`](../Emela/Positions.lean#L153)
- [`Emela.Positions.cap`](../Emela/Positions.lean#L155)
- [`Emela.Positions.json_numbers`](../Emela/Positions.lean#L160)
- [`Emela.Positions.token_location`](../Emela/Positions.lean#L171)
- [`Emela.Positions.example_columns`](../Emela/Positions.lean#L199)

### 実装との照合

- 4,689文字列の23,153境界でSourceDbの行とバイト列番号、LSPのUTF-16列、JSON用のコードポイント数を照合。行索引への更新と末尾を超える位置の丸めも確認。 [`tests/positions.rs`](../tests/positions.rs#L5) · [`tests/PositionOracle.lean`](../tests/PositionOracle.lean#L4) · [`tools/position_checks.py`](../tools/position_checks.py#L21)
- 6種類の原文に対し、compiler checkのJSONと別プロセスのemela lspの診断E2101の両端を照合。未保存の文書を更新し、参照から定義への移動先も検査。 [`tools/position_checks.py`](../tools/position_checks.py#L45) · [`tools/position_checks.py`](../tools/position_checks.py#L58) · [`tools/position_checks.py`](../tools/position_checks.py#L14)

## editor-position

**UTF-16列から元のバイト位置への往復と桁あふれの条件**　抽出＋モデル

有効なUnicodeスカラー値の境界と32ビットに収まるバイト数。line-index 0.1.2で列から差し引く量と逆方向の加算をモデル化。文字の途中や行外を指す要求、定義の名前解決は含めない。

### 仕様

- [`[lsp]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L1)　Language server
- [`[lsp.navigation]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L93)　Navigation and references
- [`[lex.source]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L5)　2.1 Source files

### 実装

- [`crates/emela-lsp/src/convert.rs:266`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/convert.rs#L266)
- [`crates/emela-lsp/src/convert.rs:279`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/convert.rs#L279)
- [`crates/emela-lsp/src/convert.rs:250`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/convert.rs#L250)
- [`crates/emela-driver/src/source.rs:40`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-driver/src/source.rs#L40)
- [`crates/emela-lsp/src/server.rs:713`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/server.rs#L713)

### 定理

- [`Emela.Positions.measure`](../Emela/Positions.lean#L17)
- [`Emela.Positions.bytes_cons`](../Emela/Positions.lean#L22)
- [`Emela.Positions.units_cons`](../Emela/Positions.lean#L29)
- [`Emela.Positions.bounds`](../Emela/Positions.lean#L32)
- [`Emela.Positions.widen_exact`](../Emela/Positions.lean#L47)
- [`Emela.Positions.no_fallback`](../Emela/Positions.lean#L59)
- [`Emela.Positions.stop`](../Emela/Positions.lean#L73)
- [`Emela.Positions.restore`](../Emela/Positions.lean#L77)
- [`Emela.Positions.scalar_roundtrip`](../Emela/Positions.lean#L91)
- [`Emela.Positions.editor_position`](../Emela/Positions.lean#L149)
- [`Emela.Positions.offset_roundtrip`](../Emela/Positions.lean#L191)

### 実装との照合

- 4,689文字列の23,153境界でSourceDbの行とバイト列番号、LSPのUTF-16列、JSON用のコードポイント数を照合。行索引への更新と末尾を超える位置の丸めも確認。 [`tests/positions.rs`](../tests/positions.rs#L5) · [`tests/PositionOracle.lean`](../tests/PositionOracle.lean#L4) · [`tools/position_checks.py`](../tools/position_checks.py#L21)
- 6種類の原文に対し、compiler checkのJSONと別プロセスのemela lspの診断E2101の両端を照合。未保存の文書を更新し、参照から定義への移動先も検査。 [`tools/position_checks.py`](../tools/position_checks.py#L45) · [`tools/position_checks.py`](../tools/position_checks.py#L58) · [`tools/position_checks.py`](../tools/position_checks.py#L14)

## buffers

**未保存の編集、最新の更新、閉じた後の読出し**　モデル

正規化済みパスの完全同期。パス変換やファイルシステムのエラーは扱わない。

### 仕様

- [`[lsp.project]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L28)　What is checked
- [`[lsp.capabilities]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L5)　Supported requests and synchronization

### 実装

- [`crates/emela-lsp/src/overlay.rs:101`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/overlay.rs#L101)
- [`crates/emela-lsp/src/overlay.rs:29`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/overlay.rs#L29)
- [`crates/emela-lsp/src/overlay.rs:34`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-lsp/src/overlay.rs#L34)

### 定理

- [`Emela.Overlay.update_wins`](../Emela/Overlay.lean#L26)
- [`Emela.Overlay.close_falls_back`](../Emela/Overlay.lean#L30)
- [`Emela.Overlay.independent`](../Emela/Overlay.lean#L34)
- [`Emela.Overlay.latest`](../Emela/Overlay.lean#L42)

### 実装との照合

- 6種類の原文に対し、compiler checkのJSONと別プロセスのemela lspの診断E2101の両端を照合。未保存の文書を更新し、参照から定義への移動先も検査。 [`tools/position_checks.py`](../tools/position_checks.py#L45) · [`tools/position_checks.py`](../tools/position_checks.py#L58) · [`tools/position_checks.py`](../tools/position_checks.py#L14)
- 実ファイル2個に対する設定・上書き・削除の4操作の列1,296通り。各時点で両方の内容を照合。 [`tests/tools.rs`](../tests/tools.rs#L38)

## versions

**依存グラフの到達範囲と最小バージョン選択**　モデル

順序を保つ版番号と読み取りに成功した依存情報が前提。到達可能な要求の集合が有限であることと探索の停止が同値で、このとき全要求を満たす最小の版が一意に決まる。版文字列の比較は未証明。

### 仕様

- [`[module.pome]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L155)　4.7 Pome
- [`[pome.version]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/pome.md#L25)　Versions and contents

### 実装

- [`crates/emela-pome/src/mvs.rs:25`](https://github.com/emela-lang/emela/blob/85a1898f2164b74ef728de9f913a87dc31f4afbf/crates/emela-pome/src/mvs.rs#L25)

### 定理

- [`Emela.Versions.keeps`](../Emela/Versions.lean#L30)
- [`Emela.Versions.closed`](../Emela/Versions.lean#L48)
- [`Emela.Versions.reached_only`](../Emela/Versions.lean#L60)
- [`Emela.Versions.reach_iff`](../Emela/Versions.lean#L78)
- [`Emela.Versions.bound`](../Emela/Versions.lean#L93)
- [`Emela.Versions.least`](../Emela/Versions.lean#L104)
- [`Emela.Versions.order_independent`](../Emela/Versions.lean#L108)
- [`Emela.Versions.selected_witness`](../Emela/Versions.lean#L115)
- [`Emela.Versions.completes`](../Emela/Versions.lean#L132)
- [`Emela.Versions.finite_iff`](../Emela/Versions.lean#L167)
- [`Emela.Versions.unique_selection`](../Emela/Versions.lean#L176)
- [`Emela.Versions.finite_least`](../Emela/Versions.lean#L181)

### 実装との照合

- 3つの要求を頂点とする512グラフと8種類の開始集合。到達範囲、訪問回数、選択版をRustの公開関数で照合。 [`tests/tools.rs`](../tests/tools.rs#L91)
