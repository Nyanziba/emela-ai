# 証明の依存関係

[検索画面](index.html) · [対応表](PAIRS.md) · [定理ごとの記録](dependencies.json)

Lean の環境で宣言の型と本体の参照をたどった。次の登録定理に届くまでの補助宣言はまとめ、その定理の所属する組を表示する。抽出した定義は他の定理も経由して数えている。名前の参照は使用箇所を示し、仮定が十分かどうかは別途確認が必要になる。
同じ組の中の参照は表から省いた。定義の共有だけの関係や Rust 側の呼出しは組間の矢印に含まない。

`dependencies.json` の `uses` は最初に出会う登録定理、`reaches` はさらに先も含む参照先を表す。`--preview-main` では定理ごとの参照先をたどってから組にまとめる。

| 対応 | 使っている組 | この組を使う組 | 参照する抽出定義の数 |
|---|---|---|---:|
| [names](PAIRS.md#names) | — | — | 0 |
| [source](PAIRS.md#source) | [continuation](PAIRS.md#continuation) | [diagnostic-location](PAIRS.md#diagnostic-location) · [text-expression](PAIRS.md#text-expression) | 8 |
| [continuation](PAIRS.md#continuation) | — | [continuation-cache](PAIRS.md#continuation-cache) · [source](PAIRS.md#source) | 5 |
| [continuation-cache](PAIRS.md#continuation-cache) | [continuation](PAIRS.md#continuation) | — | 6 |
| [keywords](PAIRS.md#keywords) | — | — | 9 |
| [precedence](PAIRS.md#precedence) | — | [pratt](PAIRS.md#pratt) | 5 |
| [pratt](PAIRS.md#pratt) | [precedence](PAIRS.md#precedence) | [index-expression](PAIRS.md#index-expression) · [pipeline](PAIRS.md#pipeline) | 5 |
| [numerals](PAIRS.md#numerals) | [literals](PAIRS.md#literals) | [index-expression](PAIRS.md#index-expression) | 8 |
| [int-spelling](PAIRS.md#int-spelling) | [signed](PAIRS.md#signed) | — | 2 |
| [literals](PAIRS.md#literals) | — | [checked-arithmetic](PAIRS.md#checked-arithmetic) · [checked-index](PAIRS.md#checked-index) · [index-expression](PAIRS.md#index-expression) · [numerals](PAIRS.md#numerals) | 1 |
| [integer-constraints](PAIRS.md#integer-constraints) | — | [integer-alternative](PAIRS.md#integer-alternative) · [integer-rollback](PAIRS.md#integer-rollback) | 2 |
| [integer-rollback](PAIRS.md#integer-rollback) | [integer-constraints](PAIRS.md#integer-constraints) | — | 5 |
| [integer-alternative](PAIRS.md#integer-alternative) | [integer-constraints](PAIRS.md#integer-constraints) | [union-trace](PAIRS.md#union-trace) | 5 |
| [union-trace](PAIRS.md#union-trace) | [integer-alternative](PAIRS.md#integer-alternative) | — | 5 |
| [rows](PAIRS.md#rows) | — | — | 0 |
| [supply-form](PAIRS.md#supply-form) | — | — | 1 |
| [match-guards](PAIRS.md#match-guards) | — | [byte-match](PAIRS.md#byte-match) · [finite-match](PAIRS.md#finite-match) · [match-lists](PAIRS.md#match-lists) · [match-literals](PAIRS.md#match-literals) · [match-matrix](PAIRS.md#match-matrix) | 3 |
| [hidden-examples](PAIRS.md#hidden-examples) | — | — | 4 |
| [binding-const](PAIRS.md#binding-const) | — | — | 3 |
| [match-matrix](PAIRS.md#match-matrix) | [match-guards](PAIRS.md#match-guards) | — | 1 |
| [match-lists](PAIRS.md#match-lists) | [match-guards](PAIRS.md#match-guards) | — | 3 |
| [match-literals](PAIRS.md#match-literals) | [match-guards](PAIRS.md#match-guards) | [byte-match](PAIRS.md#byte-match) · [finite-match](PAIRS.md#finite-match) | 2 |
| [byte-match](PAIRS.md#byte-match) | [match-guards](PAIRS.md#match-guards) · [match-literals](PAIRS.md#match-literals) | [finite-match](PAIRS.md#finite-match) | 2 |
| [finite-match](PAIRS.md#finite-match) | [byte-match](PAIRS.md#byte-match) · [match-guards](PAIRS.md#match-guards) · [match-literals](PAIRS.md#match-literals) | — | 2 |
| [feature-flags](PAIRS.md#feature-flags) | — | — | 2 |
| [unsigned-stage](PAIRS.md#unsigned-stage) | — | — | 2 |
| [markup-stage](PAIRS.md#markup-stage) | — | — | 3 |
| [named-supply](PAIRS.md#named-supply) | — | — | 2 |
| [process-parens](PAIRS.md#process-parens) | — | [diagnostic-transition](PAIRS.md#diagnostic-transition) | 3 |
| [bool-lowering](PAIRS.md#bool-lowering) | — | — | 2 |
| [escape-tail](PAIRS.md#escape-tail) | [tail](PAIRS.md#tail) | — | 3 |
| [tail](PAIRS.md#tail) | — | [escape-tail](PAIRS.md#escape-tail) | 1 |
| [signed](PAIRS.md#signed) | — | [backend-words](PAIRS.md#backend-words) · [constant-folding](PAIRS.md#constant-folding) · [eliminate](PAIRS.md#eliminate) · [index-expression](PAIRS.md#index-expression) · [int-spelling](PAIRS.md#int-spelling) · [intervals](PAIRS.md#intervals) · [pipeline](PAIRS.md#pipeline) · [text-expression](PAIRS.md#text-expression) | 3 |
| [unsigned](PAIRS.md#unsigned) | — | [constant-folding](PAIRS.md#constant-folding) | 1 |
| [backend-words](PAIRS.md#backend-words) | [signed](PAIRS.md#signed) | [pipeline](PAIRS.md#pipeline) · [search-targets](PAIRS.md#search-targets) | 3 |
| [structural-self](PAIRS.md#structural-self) | — | — | 2 |
| [shared-self](PAIRS.md#shared-self) | — | — | 3 |
| [rounding](PAIRS.md#rounding) | — | — | 0 |
| [pipeline](PAIRS.md#pipeline) | [backend-words](PAIRS.md#backend-words) · [constant-folding](PAIRS.md#constant-folding) · [pratt](PAIRS.md#pratt) · [signed](PAIRS.md#signed) | [eliminate](PAIRS.md#eliminate) · [index-expression](PAIRS.md#index-expression) · [intervals](PAIRS.md#intervals) · [text-expression](PAIRS.md#text-expression) | 9 |
| [constant-folding](PAIRS.md#constant-folding) | [signed](PAIRS.md#signed) · [unsigned](PAIRS.md#unsigned) | [index-expression](PAIRS.md#index-expression) · [pipeline](PAIRS.md#pipeline) | 3 |
| [release-suspension](PAIRS.md#release-suspension) | — | [release-roots](PAIRS.md#release-roots) | 1 |
| [release-roots](PAIRS.md#release-roots) | [release-suspension](PAIRS.md#release-suspension) | — | 3 |
| [unwind](PAIRS.md#unwind) | — | — | 0 |
| [exit](PAIRS.md#exit) | — | [main](PAIRS.md#main) | 2 |
| [main](PAIRS.md#main) | [exit](PAIRS.md#exit) | — | 2 |
| [interval-corners](PAIRS.md#interval-corners) | — | [intervals](PAIRS.md#intervals) · [iterations](PAIRS.md#iterations) | 0 |
| [intervals](PAIRS.md#intervals) | [interval-corners](PAIRS.md#interval-corners) · [pipeline](PAIRS.md#pipeline) · [signed](PAIRS.md#signed) | [eliminate](PAIRS.md#eliminate) · [index-expression](PAIRS.md#index-expression) · [iterations](PAIRS.md#iterations) | 14 |
| [iterations](PAIRS.md#iterations) | [eliminate](PAIRS.md#eliminate) · [interval-corners](PAIRS.md#interval-corners) · [intervals](PAIRS.md#intervals) | — | 11 |
| [array-fusion](PAIRS.md#array-fusion) | [array-update](PAIRS.md#array-update) | [eliminate](PAIRS.md#eliminate) | 1 |
| [pipeline-cache](PAIRS.md#pipeline-cache) | — | — | 3 |
| [eliminate](PAIRS.md#eliminate) | [array-bounds](PAIRS.md#array-bounds) · [array-fusion](PAIRS.md#array-fusion) · [intervals](PAIRS.md#intervals) · [pipeline](PAIRS.md#pipeline) · [signed](PAIRS.md#signed) | [index-expression](PAIRS.md#index-expression) · [iterations](PAIRS.md#iterations) | 14 |
| [index-expression](PAIRS.md#index-expression) | [constant-folding](PAIRS.md#constant-folding) · [eliminate](PAIRS.md#eliminate) · [intervals](PAIRS.md#intervals) · [literals](PAIRS.md#literals) · [numerals](PAIRS.md#numerals) · [pipeline](PAIRS.md#pipeline) · [pratt](PAIRS.md#pratt) · [signed](PAIRS.md#signed) | [text-expression](PAIRS.md#text-expression) | 23 |
| [text-expression](PAIRS.md#text-expression) | [index-expression](PAIRS.md#index-expression) · [pipeline](PAIRS.md#pipeline) · [signed](PAIRS.md#signed) · [source](PAIRS.md#source) | — | 26 |
| [checked-arithmetic](PAIRS.md#checked-arithmetic) | [literals](PAIRS.md#literals) | [checked-index](PAIRS.md#checked-index) | 2 |
| [checked-index](PAIRS.md#checked-index) | [alternative](PAIRS.md#alternative) · [checked-arithmetic](PAIRS.md#checked-arithmetic) · [literals](PAIRS.md#literals) | — | 2 |
| [array-bounds](PAIRS.md#array-bounds) | — | [eliminate](PAIRS.md#eliminate) · [search-targets](PAIRS.md#search-targets) | 6 |
| [array-update](PAIRS.md#array-update) | — | [array-fusion](PAIRS.md#array-fusion) | 0 |
| [bisect](PAIRS.md#bisect) | — | [alternative](PAIRS.md#alternative) · [binary-search](PAIRS.md#binary-search) · [midpoint](PAIRS.md#midpoint) · [search-limit](PAIRS.md#search-limit) | 1 |
| [midpoint](PAIRS.md#midpoint) | [bisect](PAIRS.md#bisect) | [search-limit](PAIRS.md#search-limit) · [search-targets](PAIRS.md#search-targets) | 1 |
| [alternative](PAIRS.md#alternative) | [bisect](PAIRS.md#bisect) | [binary-alternative](PAIRS.md#binary-alternative) · [checked-index](PAIRS.md#checked-index) · [search-limit](PAIRS.md#search-limit) | 0 |
| [binary-search](PAIRS.md#binary-search) | [bisect](PAIRS.md#bisect) | [binary-alternative](PAIRS.md#binary-alternative) · [search-limit](PAIRS.md#search-limit) | 2 |
| [search-limit](PAIRS.md#search-limit) | [alternative](PAIRS.md#alternative) · [binary-search](PAIRS.md#binary-search) · [bisect](PAIRS.md#bisect) · [midpoint](PAIRS.md#midpoint) | [search-targets](PAIRS.md#search-targets) | 1 |
| [search-targets](PAIRS.md#search-targets) | [array-bounds](PAIRS.md#array-bounds) · [backend-words](PAIRS.md#backend-words) · [midpoint](PAIRS.md#midpoint) · [search-limit](PAIRS.md#search-limit) | — | 7 |
| [missed-match](PAIRS.md#missed-match) | — | — | 1 |
| [binary-alternative](PAIRS.md#binary-alternative) | [alternative](PAIRS.md#alternative) · [binary-search](PAIRS.md#binary-search) | — | 0 |
| [ordered-predicates](PAIRS.md#ordered-predicates) | — | — | 2 |
| [lists](PAIRS.md#lists) | — | [stable-sort](PAIRS.md#stable-sort) | 0 |
| [stable-sort](PAIRS.md#stable-sort) | [lists](PAIRS.md#lists) | — | 1 |
| [option](PAIRS.md#option) | — | — | 7 |
| [result](PAIRS.md#result) | — | — | 7 |
| [bool-text](PAIRS.md#bool-text) | — | — | 2 |
| [line](PAIRS.md#line) | — | [queue](PAIRS.md#queue) | 0 |
| [queue](PAIRS.md#queue) | [line](PAIRS.md#line) | — | 0 |
| [semaphore](PAIRS.md#semaphore) | — | — | 0 |
| [targets](PAIRS.md#targets) | — | — | 5 |
| [format](PAIRS.md#format) | — | — | 0 |
| [public-signature](PAIRS.md#public-signature) | — | — | 3 |
| [diagnostic-codes](PAIRS.md#diagnostic-codes) | — | — | 5 |
| [manifest-overlap](PAIRS.md#manifest-overlap) | — | [manifest-code](PAIRS.md#manifest-code) | 1 |
| [manifest-code](PAIRS.md#manifest-code) | [manifest-overlap](PAIRS.md#manifest-overlap) | — | 4 |
| [diagnostic-transition](PAIRS.md#diagnostic-transition) | [process-parens](PAIRS.md#process-parens) | — | 4 |
| [diagnostic-location](PAIRS.md#diagnostic-location) | [editor-position](PAIRS.md#editor-position) · [source](PAIRS.md#source) | [editor-position](PAIRS.md#editor-position) | 7 |
| [editor-position](PAIRS.md#editor-position) | [diagnostic-location](PAIRS.md#diagnostic-location) | [diagnostic-location](PAIRS.md#diagnostic-location) | 1 |
| [buffers](PAIRS.md#buffers) | — | — | 0 |
| [versions](PAIRS.md#versions) | — | — | 0 |
