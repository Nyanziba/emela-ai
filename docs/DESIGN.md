# 短い式で境界条件を扱う

画素を 1 つ読むために、行の検査、列の検査、積のオーバーフロー、配列長、行優先の計算を毎回生成すると、1 か所抜けても型検査を通ることがあります。そこで繰り返す条件を `Grid.get(cells, rows, cols, row, col)` に集めました。必要なときにだけ `./api Grid.get --proof` で前提と反例を取得できます。

## 他言語の使い方から選んだ機能

| 目的 | Python | Rust | C++ | Emela で用意したもの |
|---|---|---|---|---|
| 末尾の短いバッチも保持 | [itertools.batched](https://docs.python.org/3/library/itertools.html#itertools.batched) | [slice::chunks](https://doc.rust-lang.org/std/primitive.slice.html#method.chunks) | [views::chunk](https://eel.is/c++draft/range.chunk) | `Data.chunks` と半開区間だけを返す `Data.chunk_ranges` |
| 切れ目の位置から範囲を求める | [NumPy の split](https://numpy.org/doc/stable/reference/generated/numpy.split.html) に整列した位置列を指定 | [slice::split_at_checked](https://doc.rust-lang.org/std/primitive.slice.html#method.split_at_checked) で 1 か所を分割 | [span::subspan](https://eel.is/c++draft/span.sub) に開始位置と個数を指定 | `Data.split_at_cuts`。位置を整列し、両端・重複・範囲外を除いて空でない半開区間を返す |
| 完全な移動窓 | [itertools の sliding_window レシピ](https://docs.python.org/3/library/itertools.html#itertools-recipes) | [slice::windows](https://doc.rust-lang.org/std/primitive.slice.html#method.windows) | [views::slide](https://eel.is/c++draft/range.slide) | `Data.windows`。幅が入力長を超えたら空 |
| 行優先の座標と添字 | NumPy の [ravel_multi_index](https://numpy.org/doc/stable/reference/generated/numpy.ravel_multi_index.html) と [unravel_index](https://numpy.org/doc/stable/reference/generated/numpy.unravel_index.html) | [ndarray の Array2](https://docs.rs/ndarray/latest/ndarray/type.Array2.html) | [mdspan の layout_right](https://eel.is/c++draft/mdspan.layout.right.obs) | `Grid.offset`、`position`、`transpose_index`、`row_range`、`get`、`size` |
| 件数とグループの集計 | [collections.Counter](https://docs.python.org/3/library/collections.html#collections.Counter) | [BTreeMap::entry](https://doc.rust-lang.org/std/collections/struct.BTreeMap.html#method.entry) | [map の要素アクセス](https://eel.is/c++draft/map.access) | `Data.counts`、`count_by`、`group_by`。順序を保つ `unique` と `unique_by` も用意 |

標準機能と外部ライブラリを含む、用途ごとの比較です。異なる実装で全ての挙動や計算量が一致するとは限りません。Emela では既存の [Array](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/library/api.md#L403)、[Map](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/library/api.md#L439)、[Json](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/library/api.md#L562) の上に、短い呼び出しで利用できる処理を載せています。多次元配列ライブラリ全体や他言語全機能の網羅は扱っていません。

## AI が受け取る情報を段階に分ける

1. 探すときは日本語や既知の名前から `./api` で引きます。型がわかっていれば `--plan` が関係する関数と引数順を絞ります。
2. 書くときは式が 1 個に決まれば直接検査し、複数なら短い文脈と JSON Schema を渡します。生成するトークンにも、次の入力に再掲されるトークンにも費用がかかるためです。
3. 直すときは最初に失敗した具体例と `./api check` の先頭の診断を扱います。添字の順を間違えても型が合うため、異なる行と列の例を用意します。
4. 保証を調べるときは `--proof` で関連節、定理、仮定、確認した対象、意図的に入れた誤りの反例を取得します。モデルの公理や抽出の前提、未確認のバックエンドは生成中の短い説明だけから推測できません。

[Type-Constrained Code Generation with Language Models](https://arxiv.org/abs/2504.09246) では、生成中に型の制約を使う手法が評価されています。今回実装したのは、公開型から 1〜2 回の呼び出しの候補を列挙する小さな補助です。型検査は Emela に任せ、Lean の証明はライブラリの規則を確認するために使います。モデルそのものを再学習する処理はありません。

[Clover](https://arxiv.org/abs/2310.17807) はコード、仕様を表す注釈、説明の整合性を使い、誤った出力をふるいにかける研究です。ここではライブラリのモデルに対して証明した性質を、呼び出し候補の違いが出る小さな入力に使いました。たとえば [`cuts_need_positions`](../examples/verification/ExampleProof.lean#L220) から、切れ目の個数しか見ていない式には区別できない入力があると分かります。`--probe` が示す候補ごとの結果は Emela で実行して確かめます。[今回の比較](../bench/updates/README.md) だけで、形式証明を読んだモデルの正答率が上がるかは判断できません。

## 注意する境界

- 切れ目を指定する分割では `List.length(cuts)` に変換すると位置が失われます。`Data.split_at_cuts(n, cuts)` は範囲内の切れ目を区間の終端にします。たとえば長さ 3 で切れ目が 2 のとき、`[(0, 2), (2, 3)]` です。[実行できる例](../bench/updates/README.md) も用意しています。
- 画像と分割で JSON の整数から検査用の Emela 式を作るときは、[共通の変換](../tools/grade.py) を使います。`Int` の最小値だけ減算式に置き換えると全範囲を表現できることを、[抽出した数値の範囲と定数畳み込み](../emela-lean/Emela/IntSpelling.lean#L36) に対して示しました。Python の変換コードとモデルの一致は [画像](../tests/test_image_plan.py) と [分割](../tests/test_split_plan.py) の境界例で確認します。

- `Grid.offset(2, 3, 0, 3)` は 1 次元の数値 3 が配列に収まっても失敗します。列の範囲外だからです。
- 2 行 2 列で対角の `(1, 1)` だけを検査すると、行と列の取り違えが見えません。`[50, 51, 52, 53]` の `(0, 1)` と `(1, 0)` はそれぞれ 51 と 52 です。
- `46341 × 46341` の積は符号付き 32 ビットを超えます。Grid は [数値規則](https://github.com/emela-lang/spec/blob/29cb3b07a92c54a857a5b5591c907092fae75cb2/spec/targets/16-targets.md#L11-L25) を前提に、64 ビットで積を調べてから変換します。
- `Data.chunks([1, 2, 3], 2)` の末尾は `[3]` です。`Data.windows` は完全な 2 要素の窓だけを返します。
- JSON Lines の末尾 LF と空行は別です。`"1\n"` は 1 件、`"1\n\n"` は 2 行目の構文エラーです。

[実測の条件と限界](EVALUATION.md) と [Lean で示した性質](PROOFS.md) を別々に確認できます。
