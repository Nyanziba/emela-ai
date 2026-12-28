# Bounds の最小例

`Bounds.contains(length, index)` は `0 ≤ index < length` のときだけ真を返します。プロジェクトのルートから試します。

```sh
./api --pome templates/bounds 範囲内 --proof
./api --pome templates/bounds Bounds.contains --run
./check --pome templates/bounds
```

[Emela](src/lib.emel)・[検索用のカード](cards.json)・[Lean の 3 定理](verification/BoundsProof.lean)・[比較する 36 入力](verification/Cases.lean) を結び付けた独立した Pome です。長さと添字はそれぞれ −1、0、1、2、3、2,147,483,647 の 6 通りで照合します。

自分の Pome に適用するときは [導入手順](../../docs/AUTHORING.md) を参照してください。前のライブラリの記録をコピーしても、ソースが違えば照合済みにはなりません。
