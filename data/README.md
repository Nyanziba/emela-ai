# Data 0.2.0

標準ライブラリだけを使うローカル Pome です。アプリ側の [依存関係の設定](../examples/Pome.toml) と [16 関数の仕様・証明](../docs/PROOFS.md) を参照してください。テスト時の契約検査には `Data.Contract` も使えます。

```emela
import Data.{InvalidSize, RangeGap}
import Data.JsonLines.{LineSyntax}

@test
fn example() {
  assert Data.chunks([1, 2, 3], 2) == [[1, 2], [3]]
  assert Data.windows([1, 2, 3], 2) == [[1, 2], [2, 3]]
  assert Data.check_ranges([(0, 2), (2, 5)], 5) == ()
  assert Data.split_at_cuts(7, [5, 2, 5, 0, 9]) == [(0, 2), (2, 5), (5, 7)]
  assert JsonLines.decode("1\n2\n") == [1, 2]
  invalid = {
    Data.chunks([1], 0)
    False
  } escape { InvalidSize(0) -> True }
  assert invalid
  gap = {
    Data.check_ranges([(0, 2), (3, 5)], 5)
    False
  } escape { RangeGap(1, 2, 3) -> True }
  assert gap
  blank = {
    JsonLines.decode("1\n\n") == [1]
    False
  } escape { LineSyntax(2, 0, _) -> True }
  assert blank
}
```

| 関数 | 契約 |
|---|---|
| `Data.chunks` | 正の幅で重ならずに区切る。最後の短い部分も残す |
| `Data.windows` | 正の幅で 1 要素ずつ進める。完全な窓だけを返す |
| `Data.chunk_ranges` | 長さを区間の列にする。正の幅、非負の長さの順に検査。終端は含めない |
| `Data.split_at_cuts` | 長さと切れ目の位置から半開区間を作る。順不同で重複・両端・範囲外は無視。長さ 0 なら空の列、負なら `InvalidLength` |
| `Data.check_ranges` | 半開区間の列が `[0, length)` を漏れ・重複・空区間なく順に覆うか検査。最初の違反で種類と 0 始まりの位置を報告 |
| `Data.slice_exact` | 配列の `[from, to)`。負・逆順・範囲外を拒否し、空区間は許す |
| `Data.zip_exact` | 長さが違えば `LengthMismatch` に 0 始まりの最初の不一致位置を入れる |
| `Data.counts`、`Data.count_by` | 値またはキーごとの出現数。各件数は符号付き 32 ビット内とする |
| `Data.group_by` | 離れた同じキーをまとめる。各グループ内の順は入力順 |
| `Data.unique`、`Data.unique_by` | 値またはキーが初めて現れた要素だけを、入力順に返す |
| `Data.Contract` | テスト時だけの契約検査 `require`・`guarantee`・`check`・`check_with`・`check_all`。本番の事前条件検査ではない |
| `JsonLines.parse`、`JsonLines.decode` | 1 行 1 件で Dynamic または指定型へ変換。空ファイルは 0 件。途中の空行は失敗 |
| `JsonLines.to_string`、`JsonLines.encode` | Dynamic または型付きの値を 1 件ずつ出力し、それぞれの末尾に LF を付ける |

`_by` のキー関数が失敗するとその場で停止します。集計のキーは `Ord` 順です。`check_ranges` は負の長さを `InvalidLength`、範囲外を `InvalidRange`、空区間・欠落・重複を `EmptyRange`・`RangeGap`・`RangeOverlap` で返します。`Data.Contract` の各関数はテスト用で、`import Data.Contract` から呼びます。JSON Lines の行番号は 1 始まり、構文エラーの行内位置は 0 始まりのコードポイントです。最後の改行は省略できます。JSON の変換処理は標準ライブラリに依存します。

本体の利用と `emela test` に Lean は不要です。親ディレクトリで `./api group_by --run`、`./api check_ranges --test`、`./api JsonLines.decode --proof`、`./check --pome data` を実行できます。
