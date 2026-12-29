# Emela の API を使うとき

- まず `./api 検索語 --hint`。型と import は `--brief`、境界例は `--usage`、根拠は `--proof` で必要な分だけ読む。
- ジェネリック関数は呼び出し時に `[Type]` を付けない（`E1109` になる）。戻り値型だけで決まる関数（`JsonLines.decode`、`Json.decode`、`Map.empty` 等）は `--brief` の `call:` 行に従い、`xs: List[Int] = JsonLines.decode(text)` のように束縛や戻り値型で推論させる。
- 区間分割の結果が `[0, length)` を隙間・重複・空区間なしで覆うかの検査には `Data.check_ranges(ranges, length)` を使う（Lean で 10 定理検証済み）。
- 切れ目の位置が指定されたら `Data.split_at_cuts(length, cuts)`、一定幅なら `Data.chunk_ranges(length, width)`。区別がつかない例には `./api split-plan --probe --example '{"n":9,"points":[6,3,6],"expect":[[0,3],[3,6],[6,9]]}'` を使う。
- 検証済みの分割候補を優先するときは `./api split-plan --verified --example …`。一意なら別の入力でテストし、曖昧なら `--probe` で例を補う。ローカル推論を選んだ場合に限り `--ask-local '目的'` を使う。
- `Data.Contract`（`require`、`guarantee`、`check`、`check_with`、`check_all`）はテスト時の契約確認ヘルパーであり、本番 API の事前条件検査の置き換えには使わない。
- 式の候補は `./api Data.chunks --plan --params 'xs: List[Int], n: Int' --returns 'List[List[Int]]'`。同じ型でも引数の役割は確認する。
- 画像で x が列、y が行なら `./api image-plan --example '{"h":2,"w":3,"x":1,"y":0,"expect":1}' --json`。候補が 1 個なら `--function 名前` で import、fails、テストを含む関数を取得して利用側のテストへ。複数なら `--probe` で違いが出る入力を確かめて、仕様に合う方を例に加える。変数名が既定と違えば `--roles h=ny,w=nx,x=u,y=v,i=k` で対応を明示する。すでにある式の順番は `./api --xy 'Grid.offset(h, w, y, x)'` で点検できる。
- `Data.JsonLines` を import したら `JsonLines.decode` の形で呼ぶ。配列・行列は 0 始まり、範囲は半開。JSON Lines の行番号は 1 始まり。
- `./api check -` にモジュールを渡すと型検査のみ行う。`--json` を付けると `E1109`（明示型引数 `explicit_type_args` / `omit_type_args`）・`E2106`・`E3201` 等の構造化診断と修復ヒントを返す。`./api 関数名 --run` は信頼する例だけに使う。
- 修正後は `./check --quick`。モデルや実装を変えたら [再検証の手順](docs/AUTHORING.md) で対応と照合を確認する。
- 上流の更新確認は `./update --json`。新しい版を検証するときは [版ごとの手順](docs/UPDATES.md) に従い、以前の履歴はそのまま残す。
