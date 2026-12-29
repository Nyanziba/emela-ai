# JSON Lines から画像の 1 行を切り出す

プロジェクトのルートで `emela run examples` を実行します。[実装](src/main.emel#L9-L17) は縦横の長さ、入力の変換、期待した要素数、指定行をこの順に検査します。行と列は 0 始まり、JSON Lines のエラーの行番号は 1 始まりです。

```text
0 2 1
2 1 2
```

[main](src/main.emel#L19) に上の画素を行優先で 1 行 1 個ずつ渡すと、行番号 1 は `[2,1,2]` です。`Data.chunks(row, 2)` は最後の端数を残して `[[2,1],[2]]`、`Data.windows(row, 2)` は完全な窓のみを返して `[[2,1],[1,2]]` になります。

## 組み合わせた処理の保証

[Lean の readRow](verification/ExampleProof.lean#L23) には、1 行分のデコーダを引数として渡します。`GridProof` の形状と行範囲、`DataProof` の変換と半開区間の規則を利用しました。リンク先の命題で正確な前提を確認できます。

| 性質 | ExampleProof の定理 |
|---|---|
| 不正な形状を先に報告し、有効な形状では最初の読み取りエラーを返す | [shape_first](verification/ExampleProof.lean#L34)・[first_decoder_error](verification/ExampleProof.lean#L39)・[first_bad_line](verification/ExampleProof.lean#L112) |
| 変換後に長さを確かめ、長さが一致したら行を調べる | [after_decode](verification/ExampleProof.lean#L45)・[length_before_row](verification/ExampleProof.lean#L58)・[row_error](verification/ExampleProof.lean#L65) |
| 有効な行を読むと幅と同じ数の要素が返り、各列の値が `Grid.get` のモデルと一致する | [row_cells](verification/ExampleProof.lean#L74)・[read_row_exact](verification/ExampleProof.lean#L93) |
| 書き出した入力から同じ行を読み、分割を連結すると元の行になる。完全な窓の数は `max(0, 幅 + 1 − 窓幅)` | [encoded_row](verification/ExampleProof.lean#L102)・[encoded_batches](verification/ExampleProof.lean#L124) |
| 2 × 2 の例で行と列を逆にすると、読み出す値が 51 から 52 に変わる | [axes_matter](verification/ExampleProof.lean#L139) |
| 有効な座標で列と行を逆にしても同じ添字になる必要十分条件は `x = y` | [xy_swap_iff](verification/ExampleProof.lean#L146) |
| 両方の形で有効な座標で、幅と高さを逆にしても同じ添字になる必要十分条件は `y = 0` または `高さ = 幅` | [shape_swap_iff](verification/ExampleProof.lean#L163) |
| 有効な添字を転置し、入れ替えた寸法で再び転置すると元に戻る | [machine_transpose_twice](verification/ExampleProof.lean#L177) |
| 転置の前後で同じ添字になる必要十分条件は `行 × (幅 − 1) = 列 × (高さ − 1)` | [transpose_fixed_iff](verification/ExampleProof.lean#L184) |
| 正の寸法を持つ表の末尾の添字は転置で変わらない | [last_cell_fixed](verification/ExampleProof.lean#L191) |
| 転置後の座標は元の列と行で、座標の組が変わらないのは対角上だけ | [transpose_pair_iff](verification/ExampleProof.lean#L199) |
| 2 行 3 列の行 1、列 0 で通常・転置・幅と高さの取り違えが 3、1、2 に分かれる | [probe_distinguishes](verification/ExampleProof.lean#L213) |
| 長さが 3 以上なら、切れ目の個数だけを使う関数では位置による分割を全入力で再現できない | [cuts_need_positions](verification/ExampleProof.lean#L220) |
| 長さ 9、切れ目 `[6,3,6]` では位置での分割と幅 3 での分割が同じになる | [cut_example_ambiguous](verification/ExampleProof.lean#L234) |
| 長さ 3、切れ目 `[2]` なら、位置での分割・幅 1 での分割・引数を逆にした分割が区別できる | [cut_probe_distinguishes](verification/ExampleProof.lean#L242) |
| 公開例に合う候補がちょうど 1 個のときだけ、その式を選ぶ | [choose_iff](verification/ExampleProof.lean#L259) |
| 意図した式が候補に含まれ、例を通るなら、一意に選ばれた式はその式に一致する | [choose_intended](verification/ExampleProof.lean#L267) |
| 異なる 2 式がともに例を通るときは選択を保留する | [choose_abstains](verification/ExampleProof.lean#L274) |
| 未解決の問ごとに 1 回生成するモデルでは、生成回数と直接選択した問数の和が全問数に等しい | [calls_saved](verification/ExampleProof.lean#L283) |

形状は非負、積は符号付き 32 ビットの上限以内、行の読み出しでは配列長と積が一致することが前提です。書き出し後の定理では、各レコードの表現に生の LF が含まれず、1 行単位の復号が元の値を返すと仮定します。分割幅は 1 以上、Int の上限以内です。標準 JSON 実装全体は検証範囲外です。

添字が違っても画素値が同じことはあります。異なる値を並べ、長方形で先頭行と対角を外した例も試してください。[Emela のテスト](src/main.emel#L50) と [AI 向けの使い方](../docs/COORDINATES.md) を参照できます。変数名の意味は呼び出し側の取り決めです。Lean がその意図を推定するわけではありません。

## 実際のコードとの照合

プロジェクトのルートで実行します。

```sh
./check --pome examples --fresh --mutations
./certificate
```

- [検証ツール](../tools/verify.py) が現在の `fn read_row` をそのまま取り出し、[実行用のコード](verification/Probe.emel) と一緒に使い捨ての Pome でコンパイルします。手で書いたモデルを [Lean の比較器](verification/Cases.lean) で実行し、値またはエラーの種類・位置などを照合します。比較器のデコーダは今回の入力用です。
- 縦横は −1〜4 の全組み合わせに `(46341,46341)`、`(2147483647,0)` を追加した 38 通りです。行番号は −1〜4 と上限の 1 つ手前・上限の 8 通りです。入力は 0〜16 件の連番に `0\n!\n`、`null\n`、`1\n\n` を加えた 20 通りです。合計 6,080 入力を JS、ネイティブ、Wasm でそれぞれ比較します。
- JS でコピー内の寸法を入れ替えると、1 行 2 列、行番号 0、入力 `0\n1\n` の期待値 `[0,1]` に対して `[0]` になり、誤りを検出します。[照合記録](verification/results.json) も同梱しています。

- 位置による分割の [例と区別用の入力](src/main.emel#L86) は 9 件の利用側テストのうち 2 件です。`./api split-plan --probe` の[使い方](../bench/updates/README.md)と同じ条件を Emela でも試します。

上記の 25 定理と `read_row` の 6,080 入力は [ライブラリ本体の集計](../docs/PROOFS.md) と分けています。候補選択の 4 定理は有限リストと判定関数についての性質です。意図した式が候補内にあること、Python や Emela と Lean の変換の正しさ、モデルが返す式の正しさは仮定できません。[分割の実測](../bench/updates/README.md) では、例を通った式にも別の入力で採点を行います。
