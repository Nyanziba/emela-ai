# 検証対象の版

[固定したコミット](upstream.json) は 2026 年 12 月 29 日 22 時 05 分（日本時間）に確認した公式 `main` です。Emela のバージョン番号が同じでも、コミットによって標準関数、診断、生成するコードが変わります。[更新手順](UPDATES.md) と [前回との差分](PROGRESS.md) も参照してください。

| 対象 | 仕様 | コンパイラ | 確認範囲 |
|---|---|---|---|
| 公式 main | [6242b6c](https://github.com/emela-lang/spec/tree/6242b6cafc397cc1192b4ceb1358adcc04acf474) | [85a1898](https://github.com/emela-lang/emela/tree/85a1898f2164b74ef728de9f913a87dc31f4afbf) | 同梱仕様 31 ファイルと公式の索引、コンパイラの対応表・証明・実行、ライブラリと利用例、AI 回答の再採点 |
| [正式版 v0.29.3](https://github.com/emela-lang/emela/releases/tag/v0.29.3) | [9411eb3](https://github.com/emela-lang/spec/tree/9411eb3d968012375812430106fe83279205a3a9) | [6368ef0](https://github.com/emela-lang/emela/tree/6368ef09328cc3ebc7cb4a86939706775e00f9fc) | 同梱仕様 31 ファイル、ライブラリと利用例、標準関数の有無、依存の重複、NaN の比較、AI 評価 |
| 手元の配布版 | ライブラリの基準と同じ | `0.29.2+aa404b0` | ライブラリと利用例の回帰検査 |

正式版の仕様はタグの [spec/.source](https://github.com/emela-lang/emela/blob/6368ef09328cc3ebc7cb4a86939706775e00f9fc/spec/.source) をたどり、追跡対象の本文をバイト単位で比較します。ライブラリの Lean モデルが参照する仕様の節は、どのコンパイラを使うときも同じ [main 側の 8 節](PROOFS.md) です。正式版に同梱された仕様との変更箇所は各 [検証記録](../history/) の `changed_library_sections` に残ります。

## 実際に異なる結果

| 検査 | v0.29.3 | main の 85a1898 |
|---|---|---|
| `Map` と `Set` の `any`・`all` | 4 関数とも公開されていない | 4 関数とも公開。空、成功、短絡、途中の失敗を 3 環境で各 200 通り照合 |
| 同じキーを通常依存とテスト依存に宣言 | 拒否、診断番号なし | 拒否、`E2308` |
| [定数を含む束縛](../emela-lean/tests/bindings.emel) の `E3108` | 8 行目のパターン全体に 1 件 | 6 行目の定数に 1 件、7 行目の定数に 2 件、8 行目のパターン全体に 1 件 |
| NaN を含む値の自己比較で Lean モデルと異なる結果 | JS で 48 組中 6 組。Wasm とネイティブは 0 組 | 3 環境とも 48 組中 0 組 |

たとえば `Float.parse` で得た NaN を `x` として `xs = [1.0, x]` を作ると、正式版の JS では `xs == xs` が `True` になり、固定した main では `False` になります。[比較用プログラム](../emela-lean/tests/structural.emel) と [Lean の判定](../emela-lean/docs/FINDINGS.md) で再現できます。これらの差があるため、正式版の記録で main のコンパイラ全体の検査を代用することはできません。

束縛では値を定数と比較しません。定数と比較したい場合は `match` を使います。[位置ごとの検証](../emela-lean/docs/PAIRS.md#binding-const) では、型と網羅性の判定結果、定数の位置列を入力に、どの場合に診断が増えるかを示しました。パターン自体が失敗し得る場合は、定数の個数にかかわらずパターン全体に出ます。

## コンパイラ側の検査

[別冊](../emela-lean/README.md) で仕様 297 節中 89 節と実装 94 ファイルを 85 組に対応づけました。登録定理は 600 件です。このうち 403 件が抽出した定義を直接または間接に参照します。[検証記録](../emela-lean/dist/VERIFICATION.json) には 4 組の反例と 4 組の版による差が含まれます。各節の一部の規則を扱っており、全節の証明、抽出器の正しさ、全ての変換での意味保存は引き続き課題です。

[前回の 548 定理](https://github.com/Nyanziba/emela-ai/blob/c8ca1959e1b7d5f0a92d26ffd847f58c3196bbaf/docs/PROGRESS.md) から、次の順で確認しました。AI の回答は `8021dc2` で生成し、後の 2 版では同じ回答を再採点しました。各行から、その時点の対応表、追加した定理、未対応の箇所をたどれます。

| Emela | 仕様で変わった節 | 変わった実装・テスト等 | 新しい対応 | 定理の追加・取り下げ | その時点の定理 |
|---|---:|---:|---:|---:|---:|
| [8021dc2](https://github.com/Nyanziba/emela-ai/blob/ea0a0a2f2185e1310fbb8d6c5b114cbcf55cbcb8/docs/PROGRESS.md) | 34 | 191 | 4 組 | +22、−1 | 569 |
| [4cbafa0](https://github.com/Nyanziba/emela-ai/blob/f23f8c39592617d21135cae4bdaf799946e41bdd/docs/PROGRESS.md) | 0 | 15 | 3 組 | +17、−0 | 586 |
| [85a1898](PROGRESS.md) | 29 | 112 | 2 組 | +15、−1 | 600 |

このうち `8021dc2` で加えた 4 組には計 21 件の新しい定理があります。別に、上流が `W3003` を登録したため、[以前の未登録を示す定理](https://github.com/Nyanziba/emela-ai/blob/c8ca1959e1b7d5f0a92d26ffd847f58c3196bbaf/emela-lean/Emela/DiagnosticCodes.lean) を [登録済みであることを示す定理](../emela-lean/Emela/DiagnosticCodes.lean#L125) に置き換えました。この版では 22 件追加、1 件取り下げ、差し引き 21 件増です。

`85a1898` では、仕様に `markup` が追加されたため、[実験機能の表の違いが 1 件だった時点の定理](https://github.com/Nyanziba/emela-ai/blob/f23f8c39592617d21135cae4bdaf799946e41bdd/emela-lean/Emela/Features.lean#L49) を置き換えました。[新しい定理](../emela-lean/Emela/Features.lean#L49) は安定化済みの `unsigned-int` と未登録の `markup` を区別します。改行の先読み 12 件、機能の段階 2 件、診断表 1 件が新しい定理です。

| 対応 | Lean で確認した条件 | 実行で確認する例 |
|---|---|---|
| [共有のある自己比較](../emela-lean/docs/PAIRS.md#shared-self) | 有限の二分構造で NaN を見落とさず、子の展開回数がオブジェクト数の 8 倍以下 | JS で共有の形、深さ、NaN の位置を変え、判定と展開回数を 840 件照合 |
| [escape の末尾呼び出し](../emela-lean/docs/PAIRS.md#escape-tail) | 選択と束縛が同じとき、ループ化で枝の結果と状態を保存 | 3 環境でガード付きの再帰と入れ子のループを入力 12 万まで実行 |
| [同名の効果とハンドラ](../emela-lean/docs/PAIRS.md#named-supply) | 名前を付けた項と `by` の右側では括弧の有無で解決先が変わる | `Tasks` で括弧を外す場所により E4108 と E4301 が分かれる |
| [公開関数の注釈](../emela-lean/docs/PAIRS.md#public-signature) | W3003 の発生条件と補う注釈、補完の冪等性 | 警告 4 件の位置と編集内容を検査し、2 回目の自動修正では差分がないことを確認 |
| [解放時の一時停止](../emela-lean/docs/PAIRS.md#release-suspension) | ラムダの外に一時停止の印がある条件と、部分式の置換で判定が変わる条件 | Rust の Core で式の構造と印を変えた 8,192 件を照合 |
| [解放に必要な関数](../emela-lean/docs/PAIRS.md#release-roots) | 初期化が可能な接頭部分だけを扱い、一時停止の可能性があれば `hold` と `released` を共に要求 | 公式の不要な処理を削除するテスト 12 件 |
| [融合時の効果解析](../emela-lean/docs/PAIRS.md#pipeline-cache) | 適用数が 0 ならモジュールが不変と仮定。解析を毎回やり直しても変換結果と回数が一致し、初期状態が正しければデバッグ検査の合否も一致 | 公式の融合テスト 61 件 |
| [改行の先読み](../emela-lean/docs/PAIRS.md#continuation-cache) | 位置は次のトークンから末尾まで。空行やコメントをまたいで位置を再利用しても、改行の判定は毎回探し直した場合と一致 | 字句解析器と 7,580 例を照合。`<=` を `<` に変えた場合と、`+ 1` がない場合はいずれも証明が失敗 |
| [実験機能の登録](../emela-lean/docs/PAIRS.md#markup-stage) | `markup` は仕様にあり、機能表には未登録。E1501〜E1503 は 2 つの診断表に未登録 | 設定とフラグで W2304、不正な設定値では W2305 も確認 |

```sh
./update --check
./certificate
./emela-lean/check --replay
./tools/run tools/proofdocs.py --check --spec emela-lean/.sources/spec
```

最後のコマンドは固定コミットを含む spec のローカル複製を使います。`--main` も付けると現在の先端との一致を要求します。上流が動いている場合は `./update` の比較結果を確認してください。

[以前の検証版](https://github.com/Nyanziba/emela-ai/tree/cabf2c6472b70cc60fb24465eabcc193a8019bc8) と [公開済み v0.1.0](https://github.com/Nyanziba/emela-ai/releases/tag/v0.1.0) の検査対象と測定結果は各版で参照できます。
