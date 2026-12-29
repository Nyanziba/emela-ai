# 仕様の全節

[証明一覧](PAIRS.md) · [コンパイラ](COMPILER.md)

公式索引 297 件。履歴・廃止 30 件、未決事項 3 件、参考見出し 1 件を分けた。残る 263 件のうち 89 件に部分的な対応があり、174 件にはまだ対応がない。節内に混在する参考段落や実装依存の選択は個別に読む必要がある。

親節への自動的な繰り上げはしない。本文中の要件のうち、証明した部分はリンク先の主張と前提に限る。

## spec/diagnostics.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[diag]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L1) | Appendix A. Diagnostic codes | [diagnostic-codes](PAIRS.md#diagnostic-codes) · [diagnostic-location](PAIRS.md#diagnostic-location) |
| [`[diag.bands]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L37) | Bands | [diagnostic-codes](PAIRS.md#diagnostic-codes) |
| [`[diag.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/diagnostics.md#L54) | List | [binding-const](PAIRS.md#binding-const) · [byte-match](PAIRS.md#byte-match) · [diagnostic-codes](PAIRS.md#diagnostic-codes) · [diagnostic-transition](PAIRS.md#diagnostic-transition) · [feature-flags](PAIRS.md#feature-flags) · [finite-match](PAIRS.md#finite-match) · [hidden-examples](PAIRS.md#hidden-examples) · [int-spelling](PAIRS.md#int-spelling) · [integer-rollback](PAIRS.md#integer-rollback) · [manifest-code](PAIRS.md#manifest-code) · [manifest-overlap](PAIRS.md#manifest-overlap) · [markup-stage](PAIRS.md#markup-stage) · [match-guards](PAIRS.md#match-guards) · [named-supply](PAIRS.md#named-supply) · [process-parens](PAIRS.md#process-parens) · [public-signature](PAIRS.md#public-signature) · [unsigned-stage](PAIRS.md#unsigned-stage) |

## spec/glossary.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[glossary]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/glossary.md#L1) | Glossary | 未着手 |
| [`[glossary.keywords]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/glossary.md#L5) | Requirement keywords | 未着手 |
| [`[glossary.context]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/glossary.md#L21) | Terms that depend on context | 未着手 |
| [`[glossary.terms]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/glossary.md#L51) | Terms | 未着手 |

## spec/grammar.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[grammar]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L1) | 17. Grammar | 未着手 |
| [`[grammar.notation]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L5) | 17.1 Notation | [continuation](PAIRS.md#continuation) |
| [`[grammar.lex]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L11) | 17.2 Lexical grammar | [index-expression](PAIRS.md#index-expression) · [numerals](PAIRS.md#numerals) · [source](PAIRS.md#source) · [text-expression](PAIRS.md#text-expression) |
| [`[grammar.decl]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L38) | 17.3 Modules and declarations | 未着手 |
| [`[grammar.type]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L125) | 17.4 Types | [continuation](PAIRS.md#continuation) |
| [`[grammar.expr]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L150) | 17.5 Expressions | [diagnostic-transition](PAIRS.md#diagnostic-transition) · [index-expression](PAIRS.md#index-expression) · [pipeline](PAIRS.md#pipeline) · [pratt](PAIRS.md#pratt) · [text-expression](PAIRS.md#text-expression) |
| [`[grammar.pattern]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L224) | 17.6 Patterns | [numerals](PAIRS.md#numerals) |
| [`[grammar.markup]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/grammar.md#L243) | 17.7 Markup | 未着手 |

## spec/history.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[history]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L1) | Revision history | 履歴・廃止 |
| [`[fiber]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L188) | Concurrency (renamed) | 履歴・廃止 |
| [`[fiber.basic]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L192) | fiber (renamed) | 履歴・廃止 |
| [`[fiber.scope]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L196) | Fiber.scope (renamed) | 履歴・廃止 |
| [`[fiber.combinators]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L200) | Combinators (renamed) | 履歴・廃止 |
| [`[fiber.interrupt]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L204) | Interruption (renamed) | 履歴・廃止 |
| [`[fiber.cause]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L208) | Causes of failure (renamed) | 履歴・廃止 |
| [`[fiber.parallel]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L212) | Parallelism (renamed) | 履歴・廃止 |
| [`[fiber.deferred]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L216) | Deferred (renamed) | 履歴・廃止 |
| [`[fiber.semaphore]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L220) | Semaphore (renamed) | 履歴・廃止 |
| [`[fiber.queue]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L224) | Queue (renamed) | 履歴・廃止 |
| [`[api.std.fiber]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L228) | Std.Fiber (renamed) | 履歴・廃止 |
| [`[fiber.escape]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L232) | No leaking (retired) | 履歴・廃止 |
| [`[target.c]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L357) | The C target (renamed) | 履歴・廃止 |
| [`[target.c.output]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L361) | C output (renamed) | 履歴・廃止 |
| [`[target.c.cc]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L365) | Invoking the C compiler (renamed) | 履歴・廃止 |
| [`[target.c.run]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L369) | Running on C (renamed) | 履歴・廃止 |
| [`[target.c.unsupported]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L373) | Constructs not supported yet on C (renamed) | 履歴・廃止 |
| [`[target.c.event-loop]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L377) | C event loop (renamed) | 履歴・廃止 |
| [`[target.c.export]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L381) | C exported functions (renamed) | 履歴・廃止 |
| [`[target.c-embedded]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L398) | Embedded C target (retired) | 履歴・廃止 |
| [`[target.c-embedded.output]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L402) | Embedded C output (retired) | 履歴・廃止 |
| [`[target.c-embedded.board]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L406) | Embedded boards (retired) | 履歴・廃止 |
| [`[target.c-embedded.entry]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L410) | Embedded entry (retired) | 履歴・廃止 |
| [`[target.c-embedded.project]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L414) | Embedded project configuration (retired) | 履歴・廃止 |
| [`[target.c-embedded.config]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L418) | Embedded runtime configuration (retired) | 履歴・廃止 |
| [`[cmd.flash]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L422) | Firmware flashing (retired) | 履歴・廃止 |
| [`[history.filled]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/history.md#L864) | Points filled in during drafting (formerly 18.2) | 履歴・廃止 |

## spec/language/01-principles.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[intro]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/01-principles.md#L1) | 1. Scope and design principles | 未着手 |
| [`[intro.pillars]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/01-principles.md#L5) | 1.1 Three pillars | 未着手 |
| [`[intro.layers]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/01-principles.md#L13) | 1.2 Two levels | 未着手 |
| [`[intro.premises]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/01-principles.md#L22) | 1.3 Fixed premises | 未着手 |
| [`[intro.reading]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/01-principles.md#L29) | 1.4 How to read this document | 未着手 |
| [`[intro.experimental]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/01-principles.md#L35) | 1.5 Experimental features | [feature-flags](PAIRS.md#feature-flags) · [markup-stage](PAIRS.md#markup-stage) · [unsigned-stage](PAIRS.md#unsigned-stage) |

## spec/language/02-lexical.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[lex]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L1) | 2. Lexical structure | 未着手 |
| [`[lex.source]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L5) | 2.1 Source files | [continuation-cache](PAIRS.md#continuation-cache) · [diagnostic-location](PAIRS.md#diagnostic-location) · [editor-position](PAIRS.md#editor-position) · [source](PAIRS.md#source) · [text-expression](PAIRS.md#text-expression) |
| [`[lex.comment]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L12) | 2.2 Comments | [continuation](PAIRS.md#continuation) · [continuation-cache](PAIRS.md#continuation-cache) · [source](PAIRS.md#source) · [text-expression](PAIRS.md#text-expression) |
| [`[lex.name]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L18) | 2.3 Lexical classes of names | [names](PAIRS.md#names) |
| [`[lex.literal]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L39) | 2.4 Literals | [index-expression](PAIRS.md#index-expression) · [int-spelling](PAIRS.md#int-spelling) · [integer-alternative](PAIRS.md#integer-alternative) · [integer-constraints](PAIRS.md#integer-constraints) · [integer-rollback](PAIRS.md#integer-rollback) · [literals](PAIRS.md#literals) · [numerals](PAIRS.md#numerals) · [text-expression](PAIRS.md#text-expression) · [union-trace](PAIRS.md#union-trace) |
| [`[lex.continuation]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/02-lexical.md#L84) | 2.5 Line continuation rules | [continuation](PAIRS.md#continuation) · [continuation-cache](PAIRS.md#continuation-cache) · [source](PAIRS.md#source) |

## spec/language/03-keywords.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[kw]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/03-keywords.md#L1) | 3. Reserved words and attributes | 未着手 |
| [`[kw.reserved]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/03-keywords.md#L5) | 3.1 Reserved words | [keywords](PAIRS.md#keywords) |
| [`[kw.contextual]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/03-keywords.md#L19) | 3.2 Contextual keywords | [keywords](PAIRS.md#keywords) |
| [`[kw.future]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/03-keywords.md#L33) | 3.3 Reserved for the future | [keywords](PAIRS.md#keywords) |
| [`[kw.non-keyword]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/03-keywords.md#L41) | 3.4 Not keywords | 未着手 |
| [`[kw.annotation]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/03-keywords.md#L48) | 3.5 Attributes | 未着手 |

## spec/language/04-modules.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[module]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L1) | 4. Modules and visibility | 未着手 |
| [`[module.name]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L5) | 4.1 Module names | [names](PAIRS.md#names) |
| [`[module.import]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L40) | 4.2 import | 未着手 |
| [`[module.pub]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L54) | 4.3 pub | 未着手 |
| [`[module.opaque]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L60) | 4.4 opaque | 未着手 |
| [`[module.pub-signature]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L90) | 4.5 Type annotations on public functions | [public-signature](PAIRS.md#public-signature) |
| [`[module.resolution]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L101) | 4.6 Name resolution | [named-supply](PAIRS.md#named-supply) |
| [`[module.pome]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/04-modules.md#L155) | 4.7 Pome | [feature-flags](PAIRS.md#feature-flags) · [manifest-code](PAIRS.md#manifest-code) · [manifest-overlap](PAIRS.md#manifest-overlap) · [versions](PAIRS.md#versions) |

## spec/language/05-data.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[data]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L1) | 5. Data | 未着手 |
| [`[data.parens]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L5) | 5.1 The role of brackets | 未着手 |
| [`[data.basic]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L15) | 5.2 Basic types | [byte-match](PAIRS.md#byte-match) · [finite-match](PAIRS.md#finite-match) · [integer-alternative](PAIRS.md#integer-alternative) · [integer-constraints](PAIRS.md#integer-constraints) · [match-literals](PAIRS.md#match-literals) · [unsigned-stage](PAIRS.md#unsigned-stage) |
| [`[data.type]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L33) | 5.3 type | 未着手 |
| [`[data.enum]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L63) | 5.4 enum | [match-matrix](PAIRS.md#match-matrix) |
| [`[data.tuple]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L85) | 5.5 Tuples | [integer-rollback](PAIRS.md#integer-rollback) · [match-matrix](PAIRS.md#match-matrix) · [union-trace](PAIRS.md#union-trace) |
| [`[data.const]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L91) | 5.6 const | [binding-const](PAIRS.md#binding-const) |
| [`[data.type-param]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/05-data.md#L108) | 5.7 Type parameters | 未着手 |

## spec/language/06-functions.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[fn]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L1) | 6. Functions and expressions | 未着手 |
| [`[fn.decl]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L5) | 6.1 Function declarations | 未着手 |
| [`[fn.args]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L32) | 6.2 Arguments and argument names | 未着手 |
| [`[fn.block]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L51) | 6.3 Blocks and bindings | [binding-const](PAIRS.md#binding-const) |
| [`[fn.if]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L78) | 6.4 if | [bool-lowering](PAIRS.md#bool-lowering) · [integer-rollback](PAIRS.md#integer-rollback) · [iterations](PAIRS.md#iterations) |
| [`[fn.match]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L100) | 6.5 match and patterns | [array-fusion](PAIRS.md#array-fusion) · [byte-match](PAIRS.md#byte-match) · [diagnostic-transition](PAIRS.md#diagnostic-transition) · [eliminate](PAIRS.md#eliminate) · [finite-match](PAIRS.md#finite-match) · [hidden-examples](PAIRS.md#hidden-examples) · [index-expression](PAIRS.md#index-expression) · [match-guards](PAIRS.md#match-guards) · [match-lists](PAIRS.md#match-lists) · [match-literals](PAIRS.md#match-literals) · [match-matrix](PAIRS.md#match-matrix) · [text-expression](PAIRS.md#text-expression) |
| [`[fn.operator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L161) | 6.6 Operators | [backend-words](PAIRS.md#backend-words) · [bool-lowering](PAIRS.md#bool-lowering) · [index-expression](PAIRS.md#index-expression) · [int-spelling](PAIRS.md#int-spelling) · [interval-corners](PAIRS.md#interval-corners) · [intervals](PAIRS.md#intervals) · [iterations](PAIRS.md#iterations) · [pipeline](PAIRS.md#pipeline) · [pratt](PAIRS.md#pratt) · [precedence](PAIRS.md#precedence) · [rounding](PAIRS.md#rounding) · [search-targets](PAIRS.md#search-targets) · [signed](PAIRS.md#signed) · [source](PAIRS.md#source) · [tail](PAIRS.md#tail) · [text-expression](PAIRS.md#text-expression) · [unsigned](PAIRS.md#unsigned) |
| [`[fn.pipe]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L190) | 6.7 Pipe | 未着手 |
| [`[fn.loop]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L200) | 6.8 Repetition | [escape-tail](PAIRS.md#escape-tail) · [iterations](PAIRS.md#iterations) · [tail](PAIRS.md#tail) |
| [`[fn.local]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L278) | 6.9 Local functions | 未着手 |
| [`[fn.ensure]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L300) | 6.10 ensure | 未着手 |
| [`[fn.markup]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/06-functions.md#L335) | 6.11 Markup | [markup-stage](PAIRS.md#markup-stage) |

## spec/language/07-errors.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[error]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L1) | 7. Errors | 未着手 |
| [`[error.decl]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L5) | 7.1 error declarations | 未着手 |
| [`[error.fail]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L20) | 7.2 fail | [option](PAIRS.md#option) · [rows](PAIRS.md#rows) |
| [`[error.escape]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L43) | 7.3 escape | [escape-tail](PAIRS.md#escape-tail) · [rows](PAIRS.md#rows) |
| [`[error.fails]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L114) | 7.4 Rules for the fails annotation | 未着手 |
| [`[error.defect]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L148) | 7.5 defect | [backend-words](PAIRS.md#backend-words) · [constant-folding](PAIRS.md#constant-folding) · [main](PAIRS.md#main) · [rows](PAIRS.md#rows) · [signed](PAIRS.md#signed) |
| [`[error.not]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/07-errors.md#L173) | 7.6 What Emela does not have | 未着手 |

## spec/language/08-effects.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[effect]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L1) | 8. Effects | 未着手 |
| [`[effect.decl]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L5) | 8.1 effect | 未着手 |
| [`[effect.use]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L46) | 8.2 use | 未着手 |
| [`[effect.with]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L109) | 8.3 with | [diagnostic-transition](PAIRS.md#diagnostic-transition) · [named-supply](PAIRS.md#named-supply) · [process-parens](PAIRS.md#process-parens) · [rows](PAIRS.md#rows) · [supply-form](PAIRS.md#supply-form) · [unwind](PAIRS.md#unwind) |
| [`[effect.handler]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L189) | 8.4 handler | [supply-form](PAIRS.md#supply-form) · [unwind](PAIRS.md#unwind) |
| [`[effect.layer]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L277) | 8.5 layer | [named-supply](PAIRS.md#named-supply) · [process-parens](PAIRS.md#process-parens) · [supply-form](PAIRS.md#supply-form) |
| [`[effect.escape]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L313) | 8.6 Capabilities must not leak | 未着手 |
| [`[effect.async]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L332) | 8.7 Async | 未着手 |
| [`[effect.state]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L340) | 8.8 State | 未着手 |
| [`[effect.label]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L408) | 8.9 Labels | 未着手 |
| [`[effect.host]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L454) | 8.10 Host effects | 未着手 |
| [`[effect.host-kind]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L469) | 8.10.1 Host kinds | 未着手 |
| [`[effect.host-access]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L478) | 8.10.2 Access to the host | 未着手 |
| [`[effect.external]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/08-effects.md#L502) | 8.11 External | 未着手 |

## spec/language/09-types.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[type]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L1) | 9. The type and effect system | 未着手 |
| [`[type.judgment]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L5) | 9.1 Form of judgments | 未着手 |
| [`[type.fn]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L16) | 9.2 Function types | 未着手 |
| [`[type.inference]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L59) | 9.3 Annotations and inference in declarations | [integer-alternative](PAIRS.md#integer-alternative) · [integer-constraints](PAIRS.md#integer-constraints) · [integer-rollback](PAIRS.md#integer-rollback) · [union-trace](PAIRS.md#union-trace) |
| [`[type.rules]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L89) | 9.4 Typing rules | [integer-alternative](PAIRS.md#integer-alternative) · [integer-constraints](PAIRS.md#integer-constraints) · [integer-rollback](PAIRS.md#integer-rollback) · [rows](PAIRS.md#rows) · [union-trace](PAIRS.md#union-trace) |
| [`[type.effect-bound]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L153) | 9.5 Constraints on effects | 未着手 |
| [`[type.not]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/09-types.md#L182) | 9.6 What the type system does not have | 未着手 |

## spec/language/10-traits.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[trait]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/10-traits.md#L1) | 10. Traits and deriving | 未着手 |
| [`[trait.decl]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/10-traits.md#L5) | 10.1 trait | 未着手 |
| [`[trait.impl]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/10-traits.md#L37) | 10.2 impl | 未着手 |
| [`[trait.call]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/10-traits.md#L86) | 10.3 Calls and bounds | 未着手 |
| [`[trait.effects]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/10-traits.md#L102) | 10.4 Errors and effects of trait functions | 未着手 |
| [`[trait.derive]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/10-traits.md#L108) | 10.5 derive | [shared-self](PAIRS.md#shared-self) · [structural-self](PAIRS.md#structural-self) |
| [`[trait.builtin]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/10-traits.md#L156) | 10.6 Built-in traits | [shared-self](PAIRS.md#shared-self) · [stable-sort](PAIRS.md#stable-sort) · [structural-self](PAIRS.md#structural-self) |
| [`[trait.not]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/10-traits.md#L225) | 10.7 What traits do not have | 未着手 |

## spec/language/11-concurrency.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[task]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L1) | 11. Concurrency | 未着手 |
| [`[task.basic]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L7) | 11.1 Tasks and fibers | 未着手 |
| [`[task.group]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L20) | 11.2 Tasks | 未着手 |
| [`[task.background]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L91) | 11.3 Task.Background | 未着手 |
| [`[task.combinators]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L124) | 11.4 Combinators | 未着手 |
| [`[task.interrupt]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L164) | 11.5 Interruption | [release-roots](PAIRS.md#release-roots) · [release-suspension](PAIRS.md#release-suspension) |
| [`[task.cause]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L172) | 11.6 Causes of failure | 未着手 |
| [`[task.parallel]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L218) | 11.7 Parallelism | 未着手 |
| [`[task.semaphore]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L222) | 11.8 Semaphore | [semaphore](PAIRS.md#semaphore) |
| [`[task.queue]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L282) | 11.9 Queue | [line](PAIRS.md#line) · [queue](PAIRS.md#queue) |
| [`[task.deferred]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/11-concurrency.md#L325) | Deferred (removed) | 履歴・廃止 |

## spec/language/12-external.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[ext]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/12-external.md#L1) | 12. External functions | 未着手 |
| [`[ext.decl]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/12-external.md#L7) | 12.1 Declaration | [targets](PAIRS.md#targets) |
| [`[ext.call]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/12-external.md#L50) | 12.2 What a call adds to R | 未着手 |
| [`[ext.host-type]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/12-external.md#L68) | 12.3 Host types | 未着手 |
| [`[ext.boundary]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/12-external.md#L80) | 12.4 Boundary types | 未着手 |
| [`[ext.exception]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/12-external.md#L135) | 12.5 Exceptions and failures | 未着手 |
| [`[ext.c-host]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/12-external.md#L145) | 12.6 Asynchronous host functions in C | 未着手 |
| [`[ext.export]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/12-external.md#L192) | 12.7 Exported functions | 未着手 |
| [`[ext.entry]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/12-external.md#L210) | 12.8 Entry adapters | 未着手 |

## spec/language/13-testing.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[test]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/13-testing.md#L1) | 13. Testing | 未着手 |
| [`[test.attr]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/13-testing.md#L23) | 13.1 @test | 未着手 |
| [`[test.assert]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/13-testing.md#L60) | 13.2 assert | 未着手 |
| [`[test.constraints]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/13-testing.md#L71) | 13.3 Constraints on test functions | 未着手 |
| [`[test.command]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/13-testing.md#L77) | 13.4 emela test | 未着手 |

## spec/language/14-dynamics.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[dyn]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L1) | 14. Dynamic semantics | 未着手 |
| [`[dyn.order]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L5) | 14.1 Evaluation order | [array-fusion](PAIRS.md#array-fusion) · [bool-lowering](PAIRS.md#bool-lowering) · [constant-folding](PAIRS.md#constant-folding) · [eliminate](PAIRS.md#eliminate) · [escape-tail](PAIRS.md#escape-tail) · [index-expression](PAIRS.md#index-expression) · [intervals](PAIRS.md#intervals) · [ordered-predicates](PAIRS.md#ordered-predicates) · [pipeline](PAIRS.md#pipeline) · [pipeline-cache](PAIRS.md#pipeline-cache) · [tail](PAIRS.md#tail) · [text-expression](PAIRS.md#text-expression) |
| [`[dyn.with]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L14) | 14.2 Running a with | [release-roots](PAIRS.md#release-roots) · [release-suspension](PAIRS.md#release-suspension) · [unwind](PAIRS.md#unwind) |
| [`[dyn.error]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L32) | 14.3 Error propagation | [exit](PAIRS.md#exit) · [main](PAIRS.md#main) |
| [`[dyn.defect]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L41) | 14.4 Defect propagation | [eliminate](PAIRS.md#eliminate) · [index-expression](PAIRS.md#index-expression) · [text-expression](PAIRS.md#text-expression) · [unwind](PAIRS.md#unwind) |
| [`[dyn.suspend]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L56) | 14.5 Suspension and exhaustion | [release-roots](PAIRS.md#release-roots) · [release-suspension](PAIRS.md#release-suspension) |
| [`[dyn.memory]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/language/14-dynamics.md#L66) | 14.6 Values and memory | [array-update](PAIRS.md#array-update) |

## spec/library/15-stdlib.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[lib]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/15-stdlib.md#L1) | 15. Scope of the standard library | 未着手 |
| [`[lib.prelude]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/15-stdlib.md#L5) | 15.1 Prelude | 未着手 |
| [`[lib.layers]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/15-stdlib.md#L24) | 15.2 Four layers | 未着手 |
| [`[lib.http-service]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/15-stdlib.md#L205) | 15.3 HTTP services | 未着手 |
| [`[lib.api-rules]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/15-stdlib.md#L244) | 15.4 API conventions | [ordered-predicates](PAIRS.md#ordered-predicates) |

## spec/library/api.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[api]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L1) | API of the bundled core and std | 未着手 |
| [`[api.core]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L11) | core | 未着手 |
| [`[api.prelude]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L13) | Prelude (`core/prelude.emel`) | 未着手 |
| [`[api.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L29) | List (`core/list.emel`) | [lists](PAIRS.md#lists) · [match-lists](PAIRS.md#match-lists) · [stable-sort](PAIRS.md#stable-sort) |
| [`[api.option]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L77) | Option (`core/option.emel`) | [option](PAIRS.md#option) |
| [`[api.result]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L92) | Result (`core/result.emel`) | [result](PAIRS.md#result) |
| [`[api.string]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L106) | String (`core/string.emel`) | 未着手 |
| [`[api.bool]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L131) | Bool (`core/bool.emel`) | [bool-text](PAIRS.md#bool-text) |
| [`[api.int]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L138) | Int (`core/int.emel`) | [checked-arithmetic](PAIRS.md#checked-arithmetic) · [checked-index](PAIRS.md#checked-index) |
| [`[api.int64]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L160) | Int64 (`core/int64.emel`) | [checked-arithmetic](PAIRS.md#checked-arithmetic) |
| [`[api.uint8]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L178) | UInt8 (`core/uint8.emel`) | [checked-arithmetic](PAIRS.md#checked-arithmetic) |
| [`[api.uint]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L196) | UInt (`core/uint.emel`) | [checked-arithmetic](PAIRS.md#checked-arithmetic) |
| [`[api.uint64]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L215) | UInt64 (`core/uint64.emel`) | [checked-arithmetic](PAIRS.md#checked-arithmetic) |
| [`[api.float]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L240) | Float (`core/float.emel`) | 未着手 |
| [`[api.std]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L262) | std | 未着手 |
| [`[api.std.duration]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L264) | Std.Duration (`std/duration.emel`) | 未着手 |
| [`[api.std.instant]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L328) | Std.Instant (`std/instant.emel`) | 未着手 |
| [`[api.std.bytes]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L372) | Std.Bytes (`std/bytes.emel`) | 未着手 |
| [`[api.std.array]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L403) | Std.Array (`std/array.emel`) | [alternative](PAIRS.md#alternative) · [array-bounds](PAIRS.md#array-bounds) · [array-fusion](PAIRS.md#array-fusion) · [array-update](PAIRS.md#array-update) · [binary-alternative](PAIRS.md#binary-alternative) · [binary-search](PAIRS.md#binary-search) · [bisect](PAIRS.md#bisect) · [checked-index](PAIRS.md#checked-index) · [eliminate](PAIRS.md#eliminate) · [index-expression](PAIRS.md#index-expression) · [iterations](PAIRS.md#iterations) · [midpoint](PAIRS.md#midpoint) · [missed-match](PAIRS.md#missed-match) · [search-limit](PAIRS.md#search-limit) · [search-targets](PAIRS.md#search-targets) · [text-expression](PAIRS.md#text-expression) |
| [`[api.std.map]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L439) | Std.Map (`std/map.emel`) | [ordered-predicates](PAIRS.md#ordered-predicates) |
| [`[api.std.set]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L466) | Std.Set (`std/set.emel`) | [ordered-predicates](PAIRS.md#ordered-predicates) |
| [`[api.std.dynamic]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L487) | Std.Dynamic (`std/dynamic.emel`) | 未着手 |
| [`[api.std.dynamic.presence]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L513) | Std.Dynamic.Presence (`std/dynamic/presence.emel`) | 未着手 |
| [`[api.std.dynamic.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L521) | Std.Dynamic.Number (`std/dynamic/number.emel`) | 未着手 |
| [`[api.std.shape]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L534) | Std.Shape (`std/shape.emel`) | 未着手 |
| [`[api.std.json]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L562) | Std.Json (`std/json.emel`) | 未着手 |
| [`[api.std.state]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L573) | Std.State (`std/state.emel`) | 未着手 |
| [`[api.std.console]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L607) | Std.Console (`std/console.emel`, `std/console.c`) | 未着手 |
| [`[api.std.process]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L631) | Std.Process (`std/process.emel`, `std/process.mjs`, `std/process.c`) | [exit](PAIRS.md#exit) |
| [`[api.std.clock]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L733) | Std.Clock (`std/clock.emel`, `std/clock.mjs`, `std/clock.c`) | 未着手 |
| [`[api.std.random]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L744) | Std.Random (`std/random.emel`, `std/random.mjs`, `std/random.c`) | 未着手 |
| [`[api.std.env]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L753) | Std.Env (`std/env.emel`, `std/env.mjs`, `std/env.c`) | 未着手 |
| [`[api.std.task]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L763) | Std.Task (`std/task.emel`) | 未着手 |
| [`[api.std.exit]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L784) | Std.Exit (`std/exit.emel`) | 未着手 |
| [`[api.std.cause]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L793) | Std.Cause (`std/cause.emel`) | 未着手 |
| [`[api.std.semaphore]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L805) | Std.Semaphore (`std/semaphore.emel`) | [semaphore](PAIRS.md#semaphore) |
| [`[api.std.queue]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L820) | Std.Queue (`std/queue.emel`) | [queue](PAIRS.md#queue) |
| [`[api.std.deferred]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L830) | Std.Deferred (removed) | 履歴・廃止 |
| [`[api.std.generator]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L834) | Std.Generator (`std/generator.emel`) | 未着手 |
| [`[api.std.seq]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L871) | Std.Seq (`std/seq.emel`) | 未着手 |
| [`[api.std.http]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L888) | Std.Http (`std/http.emel`, `std/http.mjs`) | 未着手 |
| [`[api.std.http.request]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L934) | Std.Http.Request (`std/http/request.emel`) | 未着手 |
| [`[api.std.http.response]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L952) | Std.Http.Response (`std/http/response.emel`) | 未着手 |
| [`[api.std.tcp]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L966) | Std.Tcp (`std/tcp.emel`, `std/tcp.mjs`, `std/tcp.c`) | 未着手 |
| [`[api.std.command]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L1016) | Std.Command (`std/command.emel`, `std/command.mjs`, `std/command.c`) | 未着手 |
| [`[api.std.file-system]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L1095) | Std.FileSystem (`std/file_system.emel`, `std/file_system.mjs`, `std/file_system.c`) | 未着手 |
| [`[api.std.path]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L1136) | Std.Path (`std/path.emel`) | 未着手 |
| [`[api.std.platform]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L1150) | Std.Platform (`std/platform.emel`) | 未着手 |
| [`[api.test-handlers]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/library/api.md#L1170) | Examples of test handlers | 未着手 |

## spec/open-questions.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[open]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/open-questions.md#L1) | 18. Open questions | 未決事項 |
| [`[open.list]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/open-questions.md#L5) | 18.1 Open questions | 未決事項 |
| [`[open.next]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/open-questions.md#L67) | 18.3 Next steps | 未決事項 |

## spec/targets/16-targets.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[target]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L1) | 16. Targets | [array-bounds](PAIRS.md#array-bounds) · [backend-words](PAIRS.md#backend-words) · [pipeline](PAIRS.md#pipeline) |
| [`[target.number]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L11) | 16.1 Numbers | [alternative](PAIRS.md#alternative) · [backend-words](PAIRS.md#backend-words) · [binary-alternative](PAIRS.md#binary-alternative) · [binary-search](PAIRS.md#binary-search) · [bisect](PAIRS.md#bisect) · [checked-arithmetic](PAIRS.md#checked-arithmetic) · [checked-index](PAIRS.md#checked-index) · [constant-folding](PAIRS.md#constant-folding) · [index-expression](PAIRS.md#index-expression) · [int-spelling](PAIRS.md#int-spelling) · [interval-corners](PAIRS.md#interval-corners) · [intervals](PAIRS.md#intervals) · [iterations](PAIRS.md#iterations) · [lists](PAIRS.md#lists) · [literals](PAIRS.md#literals) · [midpoint](PAIRS.md#midpoint) · [missed-match](PAIRS.md#missed-match) · [numerals](PAIRS.md#numerals) · [pipeline](PAIRS.md#pipeline) · [rounding](PAIRS.md#rounding) · [search-limit](PAIRS.md#search-limit) · [search-targets](PAIRS.md#search-targets) · [signed](PAIRS.md#signed) · [text-expression](PAIRS.md#text-expression) · [unsigned](PAIRS.md#unsigned) |
| [`[target.string]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L32) | 16.2 Strings | 未着手 |
| [`[target.tail-call]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L46) | 16.3 Tail calls | [escape-tail](PAIRS.md#escape-tail) · [tail](PAIRS.md#tail) |
| [`[target.unspecified]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L50) | 16.4 Unspecified points | 未着手 |
| [`[target.impl-hint]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/16-targets.md#L58) | 16.5 Informative: intended implementation | 参考 |

## spec/targets/js.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[target.js]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L1) | 16.6 The JS target | 未着手 |
| [`[target.js.host]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L5) | 16.6.1 Hosts | 未着手 |
| [`[target.js.module]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L11) | 16.6.2 Emitted modules | 未着手 |
| [`[target.js.value]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L35) | 16.6.3 Boundary values | [rounding](PAIRS.md#rounding) |
| [`[target.js.outcome]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L63) | 16.6.4 How outcomes appear | [main](PAIRS.md#main) |
| [`[target.js.start]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L71) | 16.6.5 Launching a suspending fn | 未着手 |
| [`[target.js.external]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L78) | 16.6.6 Calling external functions | 未着手 |
| [`[target.js.abort]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L86) | 16.6.7 External suspend fns and AbortSignal | 未着手 |
| [`[target.js.event-loop]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L93) | 16.6.8 Event loop | 未着手 |
| [`[target.js.dbg]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L98) | 16.6.9 Output of dbg | 未着手 |
| [`[target.js.string]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/js.md#L102) | 16.6.10 Graphemes in strings | 未着手 |

## spec/targets/native.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[target.native]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/native.md#L1) | 16.7 The native target | [targets](PAIRS.md#targets) |
| [`[target.native.output]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/native.md#L12) | 16.7.1 Output | 未着手 |
| [`[target.native.cc]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/native.md#L27) | 16.7.2 Invoking the C compiler | 未着手 |
| [`[target.native.run]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/native.md#L41) | 16.7.3 Running | [main](PAIRS.md#main) |
| [`[target.native.unsupported]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/native.md#L51) | 16.7.4 Constructs not supported yet | 未着手 |
| [`[target.native.event-loop]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/native.md#L59) | 16.7.5 Event loop | 未着手 |
| [`[target.native.export]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/native.md#L71) | 16.7.6 Exported functions | 未着手 |

## spec/targets/wasm.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[target.wasm]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/wasm.md#L1) | 16.8 The WASM target | 未着手 |
| [`[target.wasm.output]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/wasm.md#L5) | 16.8.1 Form of the output | 未着手 |
| [`[target.wasm.run]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/wasm.md#L16) | 16.8.2 Running | [main](PAIRS.md#main) |
| [`[target.wasm.external]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/wasm.md#L28) | 16.8.3 External functions | 未着手 |
| [`[target.wasm.unsupported]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/targets/wasm.md#L51) | 16.8.4 Constructs not supported yet | 未着手 |

## spec/tooling/commands.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[cmd]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L1) | Appendix B. Commands | 未着手 |
| [`[cmd.build]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L5) | emela check, build, run | [feature-flags](PAIRS.md#feature-flags) · [manifest-code](PAIRS.md#manifest-code) · [markup-stage](PAIRS.md#markup-stage) · [targets](PAIRS.md#targets) · [unsigned-stage](PAIRS.md#unsigned-stage) |
| [`[cmd.profile]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L75) | Profiling | 未着手 |
| [`[cmd.doctor]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L112) | emela doctor | 未着手 |
| [`[cmd.compiler]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L167) | emela compiler | [diagnostic-location](PAIRS.md#diagnostic-location) · [manifest-code](PAIRS.md#manifest-code) |
| [`[cmd.lib-dir]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L231) | Core and std from a directory | 未着手 |
| [`[cmd.fmt]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L241) | emela fmt | [format](PAIRS.md#format) |
| [`[cmd.lint]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L259) | emela lint | [public-signature](PAIRS.md#public-signature) |
| [`[cmd.pome]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L278) | emela pome | 未着手 |
| [`[cmd.lsp]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/commands.md#L348) | emela lsp | 未着手 |

## spec/tooling/fmt.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[fmt]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L1) | formatter | [format](PAIRS.md#format) |
| [`[fmt.io]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L5) | Input and output | [format](PAIRS.md#format) |
| [`[fmt.space]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L13) | Whitespace and line breaks | 未着手 |
| [`[fmt.block]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L25) | Blocks and control constructs | 未着手 |
| [`[fmt.wrap]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L35) | Wrapping | 未着手 |
| [`[fmt.closure]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L49) | Anonymous functions | 未着手 |
| [`[fmt.signature]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L57) | Signatures | 未着手 |
| [`[fmt.decl]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L78) | Declarations | 未着手 |
| [`[fmt.literal]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L88) | Strings and literals | 未着手 |
| [`[fmt.comment]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L93) | Comments | 未着手 |
| [`[fmt.markup]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/fmt.md#L100) | Markup | 未着手 |

## spec/tooling/lsp.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[lsp]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L1) | Language server | [diagnostic-location](PAIRS.md#diagnostic-location) · [editor-position](PAIRS.md#editor-position) |
| [`[lsp.capabilities]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L5) | Supported requests and synchronization | [buffers](PAIRS.md#buffers) |
| [`[lsp.project]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L28) | What is checked | [buffers](PAIRS.md#buffers) |
| [`[lsp.diagnostics]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L38) | Diagnostics | [diagnostic-location](PAIRS.md#diagnostic-location) |
| [`[lsp.formatting]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L56) | Formatting | [format](PAIRS.md#format) |
| [`[lsp.hover]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L63) | Hover | 未着手 |
| [`[lsp.navigation]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L93) | Navigation and references | [editor-position](PAIRS.md#editor-position) |
| [`[lsp.bundled-source]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L110) | Sources of the bundled core and std | 未着手 |
| [`[lsp.symbol]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L121) | Symbols | 未着手 |
| [`[lsp.structure]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L145) | Folding and selection ranges | 未着手 |
| [`[lsp.document-link]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L155) | Document links | 未着手 |
| [`[lsp.completion]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L163) | Completion and signature help | 未着手 |
| [`[lsp.rename]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L208) | Rename | 未着手 |
| [`[lsp.code-action]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L217) | Code actions | 未着手 |
| [`[lsp.inlay-hint]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L259) | Inlay hints | 未着手 |
| [`[lsp.semantic-tokens]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L271) | semantic tokens | 未着手 |
| [`[lsp.doc]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/lsp.md#L279) | Showing documentation comments | 未着手 |

## spec/tooling/pome.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[pome.overview]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/pome.md#L1) | Pome | 未着手 |
| [`[pome.manifest]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/pome.md#L5) | Pome.toml | [feature-flags](PAIRS.md#feature-flags) · [manifest-overlap](PAIRS.md#manifest-overlap) |
| [`[pome.source-path]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/pome.md#L18) | Identification | 未着手 |
| [`[pome.version]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/pome.md#L25) | Versions and contents | [versions](PAIRS.md#versions) |
| [`[pome.fetch]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/pome.md#L32) | Fetching | 未着手 |
| [`[pome.sumdb]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/pome.md#L56) | sumdb | 未着手 |
| [`[pome.lock]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/pome.md#L65) | Pome.lock | 未着手 |
| [`[pome.command]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/pome.md#L98) | emela pome | 未着手 |

## spec/tooling/test-runner.md

| 節 | 見出し | 対応 |
|---|---|---|
| [`[cmd.test]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/test-runner.md#L1) | Test runner | 未着手 |
| [`[cmd.test.target]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/test-runner.md#L5) | Targets | 未着手 |
| [`[cmd.test.reporter]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/test-runner.md#L18) | Reporters | 未着手 |
| [`[cmd.test.output]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/test-runner.md#L37) | Output format | 未着手 |
| [`[cmd.test.outcome]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/test-runner.md#L105) | Kinds of results | 未着手 |
| [`[cmd.test.events]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/test-runner.md#L123) | Result lines | 未着手 |
| [`[cmd.test.exit]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/test-runner.md#L135) | Exit code | 未着手 |
| [`[cmd.test.out-dir]`](https://github.com/emela-lang/spec/blob/6242b6cafc397cc1192b4ceb1358adcc04acf474/spec/tooling/test-runner.md#L140) | Output directory | 未着手 |
