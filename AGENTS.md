# Emela の API を使うとき

- まず `./api 検索語 --hint`。型と import は `--brief`、境界例は `--usage`、根拠は `--proof` で必要な分だけ読む。
- 式の候補は `./api Data.chunks --plan --params 'xs: List[Int], n: Int' --returns 'List[List[Int]]'`。同じ型でも引数の役割は確認する。
- 画像で x が列、y が行なら `./api image-plan --example '{"h":2,"w":3,"x":1,"y":0,"expect":1}' --json`。候補が 1 個なら `--function 名前` で import、fails、テストを含む関数を取得して利用側のテストへ。複数なら `--probe` で違いが出る入力を確かめて、仕様に合う方を例に加える。変数名が既定と違えば `--roles h=ny,w=nx,x=u,y=v,i=k` で対応を明示する。すでにある式の順番は `./api --xy 'Grid.offset(h, w, y, x)'` で点検できる。
- `Data.JsonLines` を import したら `JsonLines.decode` の形で呼ぶ。配列・行列は 0 始まり、範囲は半開。JSON Lines の行番号は 1 始まり。
- `./api check -` にモジュールを渡すと型検査のみ行う。`./api 関数名 --run` は信頼する例だけに使う。
- 修正後は `./check --quick`。モデルや実装を変えたら [再検証の手順](docs/AUTHORING.md) で対応と照合を確認する。
