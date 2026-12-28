# Grid 0.1.0

表や画像の添字計算をまとめた独立 Pome です。0 始まり、行優先、寸法は `rows, cols`、座標は `row, col` の順です。幅と高さ、x と y を受け取ったら `Grid.offset(height, width, y, x)` と書きます。

```emela
import Grid.{InvalidCell}
import Std.Array

@test
fn example() {
  assert Grid.size(2, 3) == 6
  assert Grid.offset(2, 3, 1, 1) == 4
  assert Grid.position(2, 3, 4) == (1, 1)
  assert Grid.transpose_index(2, 3, 4) == 3
  assert Grid.transpose_index(3, 2, 3) == 4
  assert Grid.row_range(2, 3, 1) == (3, 6)
  assert Grid.get(Array.from_list([3, 5, 7, 9]), 2, 2, 1, 0) == 7
  outside = {
    Grid.offset(2, 3, 0, 3)
    False
  } escape { InvalidCell(0, 3) -> True }
  assert outside
}
```

| 関数 | 成功する条件 | 失敗の例 |
|---|---|---|
| `size(rows, cols)` | 両方が非負で積が 2,147,483,647 以下。積を Int64 で検査 | `size(46341, 46341)` → `InvalidShape` |
| `offset(rows, cols, row, col)` | 形状が有効で、行と列がそれぞれ範囲内 | `offset(2, 3, 0, 3)` → `InvalidCell` |
| `position(rows, cols, index)` | `0 ≤ index < size`。空なら割り算の前に失敗 | `position(2, 0, 0)` → `InvalidIndex` |
| `row_range(rows, cols, row)` | 行が範囲内。列数が 0 なら `(0, 0)`。終端は含めない | `row_range(2, 3, 2)` → `InvalidRow` |
| `transpose_index(rows, cols, index)` | `position` と同じ。結果は転置後の形状 `(cols, rows)` の添字 | `transpose_index(2, 3, 6)` → `InvalidIndex` |
| `get(cells, rows, cols, row, col)` | 形状、配列長の完全一致、両軸を順に確認 | 4 セル必要な表に長さ 1 の配列 → `WrongLength(4, 1)` |

[利用側の設定](../examples/Pome.toml) と [証明の範囲](../docs/PROOFS.md) を参照してください。親ディレクトリで `./api Grid --hint`、`./api Grid.offset --run`、`./api Grid.get --proof`、`./check --pome grid` を実行できます。
