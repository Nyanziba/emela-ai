# 検証対象の版

[固定したコミット](upstream.json) は 2026 年 12 月 29 日 15 時 33 分（日本時間）に確認した公式 `main` です。Emela のバージョン番号が同じでも、コミットによって標準関数、診断、生成するコードが変わります。[更新手順](UPDATES.md) と [前回との差分](PROGRESS.md) も参照してください。

| 対象 | 仕様 | コンパイラ | 確認範囲 |
|---|---|---|---|
| 公式 main | [29cb3b0](https://github.com/emela-lang/spec/tree/29cb3b07a92c54a857a5b5591c907092fae75cb2) | [02b6754](https://github.com/emela-lang/emela/tree/02b675477c377b3e4341504c0b85946aec2e3016) | 同梱仕様 31 ファイルと公式の索引、コンパイラの対応表・証明・実行、ライブラリと利用例、AI 回答の再採点 |
| [正式版 v0.29.3](https://github.com/emela-lang/emela/releases/tag/v0.29.3) | [9411eb3](https://github.com/emela-lang/spec/tree/9411eb3d968012375812430106fe83279205a3a9) | [6368ef0](https://github.com/emela-lang/emela/tree/6368ef09328cc3ebc7cb4a86939706775e00f9fc) | 同梱仕様 31 ファイル、ライブラリと利用例、標準関数の有無、依存の重複、NaN の比較、AI 評価 |
| 手元の配布版 | ライブラリの基準と同じ | `0.29.2+aa404b0` | ライブラリと利用例の回帰検査 |

正式版の仕様はタグの [spec/.source](https://github.com/emela-lang/emela/blob/6368ef09328cc3ebc7cb4a86939706775e00f9fc/spec/.source) をたどり、追跡対象の本文をバイト単位で比較します。ライブラリの Lean モデルが参照する仕様の節は、どのコンパイラを使うときも同じ [main 側の 8 節](PROOFS.md) です。正式版に同梱された仕様との変更箇所は各 [検証記録](../history/) の `changed_library_sections` に残ります。

## 実際に異なる結果

| 検査 | v0.29.3 | main の 02b6754 |
|---|---|---|
| `Map` と `Set` の `any`・`all` | 4 関数とも公開されていない | 4 関数とも公開。空、成功、短絡、途中の失敗を 3 環境で各 200 通り照合 |
| 同じキーを通常依存とテスト依存に宣言 | 拒否、診断番号なし | 拒否、`E2308` |
| [定数を含む束縛](../emela-lean/tests/bindings.emel) の `E3108` | 8 行目のパターン全体に 1 件 | 6 行目の定数に 1 件、7 行目の定数に 2 件、8 行目のパターン全体に 1 件 |
| NaN を含む値の自己比較で Lean モデルと異なる結果 | JS で 48 組中 6 組。Wasm とネイティブは 0 組 | 3 環境とも 48 組中 0 組 |

たとえば `Float.parse` で得た NaN を `x` として `xs = [1.0, x]` を作ると、正式版の JS では `xs == xs` が `True` になり、固定した main では `False` になります。[比較用プログラム](../emela-lean/tests/structural.emel) と [Lean の判定](../emela-lean/docs/FINDINGS.md) で再現できます。これらの差があるため、正式版の記録で main のコンパイラ全体の検査を代用することはできません。

束縛では値を定数と比較しません。定数と比較したい場合は `match` を使います。[位置ごとの検証](../emela-lean/docs/PAIRS.md#binding-const) では、型と網羅性の判定結果、定数の位置列を入力に、どの場合に診断が増えるかを示しました。パターン自体が失敗し得る場合は、定数の個数にかかわらずパターン全体に出ます。

## コンパイラ側の検査

[別冊](../emela-lean/README.md) で仕様 293 節中 83 節と実装 83 ファイルを 76 組に対応づけました。登録定理は 548 件です。このうち 354 件が抽出した定義を直接または間接に参照します。[検証記録](../emela-lean/dist/VERIFICATION.json) には 4 組の反例と 3 組の版による差が含まれます。各節の一部の規則を扱っており、全節の証明、抽出器の正しさ、全ての変換での意味保存は引き続き課題です。

```sh
./update --check
./certificate
./emela-lean/check --replay
./tools/run tools/proofdocs.py --check --spec emela-lean/.sources/spec
```

最後のコマンドは固定コミットを含む spec のローカル複製を使います。`--main` も付けると現在の先端との一致を要求します。上流が動いている場合は `./update` の比較結果を確認してください。

[以前の検証版](https://github.com/Nyanziba/emela-ai/tree/cabf2c6472b70cc60fb24465eabcc193a8019bc8) と [公開済み v0.1.0](https://github.com/Nyanziba/emela-ai/releases/tag/v0.1.0) の検査対象と測定結果は各版で参照できます。
