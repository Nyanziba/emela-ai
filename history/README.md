# Emela の版ごとの検証記録

[今回の版と前回との比較](../docs/PROGRESS.md) から、各記録と新しい定理を開けます。[版で違う挙動](../docs/UPSTREAM.md) と [測定の読み方](../bench/updates/README.md) も参照してください。

`./update --verify` が最後まで通ったときだけ、ここに JSON を 1 件置きます。ファイル名は正式版のタグまたは `main`、Emela のコミットの先頭 10 桁、内容に由来する 16 桁で構成します。同じ版を検証し直しても、結果が同一なら既存の記録を使い、異なる場合は追加します。

| 項目 | 読み方 |
|---|---|
| `release`・`sources` | 正式版は GitHub の公開情報、タグのオブジェクトとコンパイラのコミットを保持。開発版では `release` が `null` になり、2 本の `main` から固定したコミットを記録 |
| `library_spec`・`changed_library_sections` | ライブラリのモデルを結び付けた仕様と、対象版に同梱された仕様で本文が異なる関連節。差のある節への適合は別途確認が必要 |
| `models`・`targets` | Data、Grid、利用例ごとの証明数、1 環境あたりの照合入力数、環境別のテスト数、JS で検出した誤実装数 |
| `observed` | 公開された Map と Set の対象関数、依存先重複と定数束縛の診断、NaN を含む構造の自己比較とモデルに差があった入力。既知の差が再現されても記録される |
| `companion` | 固定した開発版について実施したコンパイラ側の証明、対応範囲、反例。正式版の個別検査では `null` |
| `assessment` | 参考解答、公開例だけで決めた分割候補とその採点、測定した場合の回答ログとトークン。生成時の版は `answers[].generated_with`、採点時の版は記録の `compiler` |
| `assessment_inputs`・`certificate_manifest` | 実行した比較コード・評価課題と、ライブラリの証明目録を区別するハッシュ |

`example-plan` を含む回答ログでは `header.selection` に使用した証明目録のハッシュと、最初の公開例での選択結果を残します。各試行の `stop` が `direct` のときは生成を省き、入出力を 0 と記録します。新しいログの `metrics` にはモデルの生成回数 `calls` もあります。過去の試算と今回の実測は [成績表](../docs/PROGRESS.md) で分けて表示します。

`./update --check` でログの混在や現在の固定版とのずれを調べられます。過去の版のソースや証明をたどるときは、その記録を追加した Git コミットを使ってください。[4cbafa0 の時点](https://github.com/Nyanziba/emela-ai/blob/f23f8c39592617d21135cae4bdaf799946e41bdd/docs/PROGRESS.md)、[8021dc2 の時点](https://github.com/Nyanziba/emela-ai/blob/ea0a0a2f2185e1310fbb8d6c5b114cbcf55cbcb8/docs/PROGRESS.md) と [その前の版](https://github.com/Nyanziba/emela-ai/tree/c8ca1959e1b7d5f0a92d26ffd847f58c3196bbaf) の履歴と測定ログは変更せず残しています。ハッシュは署名の代わりにはなりません。[次の版を検査する手順](../docs/UPDATES.md) に再実行の方法があります。
