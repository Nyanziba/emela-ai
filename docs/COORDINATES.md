# 同じ Int の引数を取り違えないために

画像の横を x、縦を y とする 0 始まりの座標を扱います。`Grid` は行優先なので、元の表を読む順番は **高さ、幅、y、x** です。配列を読むときは先頭に配列を加えます。この規約を使う場面だけで次のコマンドを使ってください。

## 例から式を選ぶ

幅 3、高さ 2 の画像で `(x, y) = (1, 0)` の添字を求めます。同じ変数を受け取る式を、Emela の公開型と引数の役割から絞ります。

```sh
./api image-plan --params 'w: Int, h: Int, x: Int, y: Int' --returns Int
```

```text
Grid.offset(h, w, y, x)
Grid.transpose_index(h, w, Grid.offset(h, w, y, x))
```

この点の添字は元の表では 1、転置した表では 2 です。期待する値を添えると、候補を JS 上の Emela テストで試せます。最初のコマンドでは通常の式、次のコマンドでは転置まで行う式が残ります。

```sh
./api image-plan --example '{"w":3,"h":2,"x":1,"y":0,"expect":1}'
./api image-plan --example '{"w":3,"h":2,"x":1,"y":0,"expect":2}'
```

列や行を指定する順番は自由です。`Array[Int]` の入力には整数の配列、戻り値が `(Int, Int)` のときは `expect` に 2 要素の配列を書きます。

```sh
./api image-plan --example '{"pixels":[50,51,52,53],"height":2,"width":2,"x":1,"y":0,"expect":51}'
./api image-plan --example '{"h":2,"w":3,"i":4,"expect":[1,1]}' --json
./api image-plan --example '{"h":2,"w":3,"i":4,"expect":[1,1]}' \
  --example '{"h":2,"w":3,"i":1,"expect":[1,0]}' --json
```

最後の 2 つは `i = 4` だけでは行と列がともに 1 なので転置の有無を決められない例です。`i = 1` も試すと `Grid.position(w, h, Grid.transpose_index(h, w, i))` が残ります。

画素値が符号付き 32 ビット整数の最小値でも、JSON にはそのまま書けます。`image-plan` と `split-plan` は、Emela の検査用コードでだけ `(-2147483647 - 1)` と表します。`-2147483648` を式に直接書くと負号を適用する前にリテラルの範囲検査で `E3004` が出るためです。[最小値に限ってこの処理が必要になる理由](../emela-lean/docs/PAIRS.md#int-spelling) を Lean で確認しています。

```sh
./api image-plan --example '{"h":1,"w":2,"x":1,"y":0,"cells":[2147483647,-2147483648],"expect":-2147483648}'
```

- `--json` の `candidate` は候補が 1 個のときだけ式になります。ほかの候補は `choices`、試した候補数は `tested` です。複数の候補が残ったら、区別できる例を追加するか、`schema` を構造化出力に使えます。
- 終了値は候補ありで 0、全候補が不一致で 1、解析不能や役割不明などで 2 です。自動で 1 個を採用する前に `candidate` も確認します。
- 候補は同梱 Grid の呼び出し 1〜2 回で、全入力を使います。`--params` で表示だけを行う場合は実行しません。`--example` は同じ変数名と型で最大 8 例、整数は符号付き 32 ビット、配列は 512 要素以内の成功例に対応します。任意のプログラムを JSON の中に書くことはできません。
- 残る候補はこの範囲と例で絞ったものです。負の座標、終端、要素数不足などは、利用側で `./api Grid.get --test` や独自テストを使って検査します。`image-plan` 自体はモデルを呼び出しません。

## 区別できる例を作る

転置前後で同じ添字になる条件を [Lean で証明](../examples/verification/ExampleProof.lean#L184) しました。範囲内の座標で、`行 × (幅 − 1) = 列 × (高さ − 1)` のときに限ります。右下は常にこの条件を満たします。添字から座標の組を取り出す場合は [対角上かどうか](../examples/verification/ExampleProof.lean#L199) で結果が変わります。

```sh
./api image-plan --probe --example '{"h":2,"w":4,"x":3,"y":1,"expect":7}'
```

```text
Grid.offset(h, w, y, x) {"h":2,"w":3,"x":0,"y":1,"expect":3}
Grid.transpose_index(h, w, Grid.offset(h, w, y, x)) {"h":2,"w":3,"x":0,"y":1,"expect":1}
```

`--probe` は候補が複数の場合だけ、[2 行 3 列の例](../examples/verification/ExampleProof.lean#L213) で候補を再実行します。ここではどちらも最初の例に合うため、自動選択はしません。必要な動作を仕様から決め、その行の JSON を 2 つ目の `--example` として追加してください。両方を加えると矛盾します。

```sh
./api image-plan --function moved \
  --example '{"h":2,"w":4,"x":3,"y":1,"expect":7}' \
  --example '{"h":2,"w":3,"x":0,"y":1,"expect":1}'
```

`--probe --json` では `probe` が式と追加例の組の配列です。候補が 1 個以下なら空です。`tested` は元の条件で調べた候補数だけを示します。`--params` と `--probe` の組み合わせでも、候補が複数なら例を実行します。`--probe` と `--function` は別々に使います。

### 変数名を変えずに役割を指定する

```sh
./api image-plan --roles h=ny,w=nx,x=u,y=v,i=k \
  --example '{"ny":2,"nx":3,"u":0,"v":1,"expect":1}' --function moved
```

左辺は規約上の名前、右辺はコードで使っている変数名です。使う分だけ指定しても、同じ規約を使い回しても構いません。既定の名前の上書き、対応の重複、同じ役割への複数の引数は拒否します。配列は型から識別します。対応は `image-plan` のその呼び出しだけに有効で、`--xy` の規約は変わりません。

## そのまま利用側に置ける公開関数を出す

式が一意に決まるときは、`--function` に関数名を渡せます。戻り値型と失敗を明示した関数を作り、Emela で整形と型検査を済ませて出力します。`--example` があれば、渡した全例から `@test` を生成し、JS で実行してから返します。`--json` では `module` にモジュールの全文が入ります。

```sh
./api image-plan --function read_pixel \
  --example '{"pixels":[50,51,52,53],"height":2,"width":2,"x":1,"y":0,"expect":51}'
```

```emela
import Grid.{InvalidShape, InvalidCell, WrongLength}
import Std.Array.{Array}

pub fn read_pixel(pixels: Array[Int], height: Int, width: Int, x: Int, y: Int) -> Int
  fails InvalidShape | InvalidCell | WrongLength {
  Grid.get(pixels, height, width, y, x)
}

@test
fn test_read_pixel() {
  assert read_pixel(Array.from_list([50, 51, 52, 53]), 2, 2, 1, 0) == 51
}
```

引数順には最初の例のキー順か、`--params` の記載順を使います。`Grid.get` が失敗する可能性は戻り値の `Int` だけでは表現できません。上の `fails` を省いた場合は `E3201` が出ます。複数の呼び出しを含む場合は、それぞれの公開シグネチャから失敗の種類を集め、重複を取り除きます。既存ファイルの書き換えは行いません。

## 返答済みの式を点検する

```sh
./api --xy 'Grid.get(buffer, height, width, x, y)' --json
./api --xy 'Grid.transpose_index(w, h, Grid.transpose_index(h, w, i))'
```

1 件目は `Grid.get(buffer, height, width, y, x)` を提案します。2 件目では内側が転置済みのため、外側で幅を先に渡して正解です。

| 役割 | 受け付ける名前 |
|---|---|
| 高さ | `height`、`h`、`rows` |
| 幅 | `width`、`w`、`cols` |
| 行 | `y`、`row` |
| 列 | `x`、`col` |
| 元の表の 1 次元添字 | `i`、`idx`、`index`、`source`、`flat` |
| 配列 | 上の役割に未使用の変数名。`Grid.get` の先頭に置く |

`--xy` は 300 文字以内、最大 5 呼び出しの Grid の式を点検します。終了値は規約どおりなら 0 (`aligned`)、修正を提案するときは 1 (`suggestion`)、役割の重複や不明な名前などは 2 (`unknown`) です。式を実行したりファイルを書き換えたりしません。未定義の変数、足りない関数、すでに別のコードで転置した配列の意味は判定できません。

## 反例を小さくする

| 見逃しやすい誤り | 有効な検査 |
|---|---|
| 列と行が逆 | 値が異なる 2 × 2 の表で `(0, 1)` と `(1, 0)` を比較 |
| 幅と高さが逆 | 2 × 3 の行 1、列 1 の添字は 4。3 × 2 なら 3 |
| 平坦化後にしか境界を調べない | `Grid.offset(2, 3, 0, 3)` は `InvalidCell(0, 3)` |
| 転置後も元の寸法を使う | 2 × 3 の添字 4 は転置すると 3。3 × 2 として再び転置すると 4 |

[Lean の定理](../examples/README.md) は、規約どおりの呼び出しについて、どんな入力で誤りを区別できるかを示します。変数名と役割の対応や、Python の候補選別器の正しさを示す証明はありません。[実測の条件と限界](EVALUATION.md) では、追加検査と生成前の選別を分けています。
