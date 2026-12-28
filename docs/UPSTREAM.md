# どの版を基準にしたか

[固定値](upstream.json) は 2026 年 12 月 28 日 21 時 35 分（日本時間）に確認した公式リポジトリの `main` です。比較に使った仕様とコンパイラのリビジョンを別々に記録しています。

| 対象 | リビジョン | 何を照合したか |
|---|---|---|
| [emela-lang/spec](https://github.com/emela-lang/spec/tree/47c373e26e09dc0f3d816dd233759e9ce6121cd5) | `47c373e` | [対応表](PROOFS.md) の標準 API と数値規則の 8 節と行番号 |
| [emela-lang/emela](https://github.com/emela-lang/emela/tree/8e113a0eb16fde5c127f7bf938da62393ae7cc33) | `8e113a0` | 同梱仕様の [.source](https://github.com/emela-lang/emela/blob/8e113a0eb16fde5c127f7bf938da62393ae7cc33/spec/.source) と実体、ライブラリと利用例、コンパイラ側の対応表 |
| 照合中の旧スナップショット | [8f97d96](https://github.com/emela-lang/emela/tree/8f97d967f9156ca1f568ceeedcc8768b1d9bca08)、[d9a7064](https://github.com/emela-lang/emela/tree/d9a7064447c0ed3b7debae038975162e99bf07db)、[4fe285d](https://github.com/emela-lang/emela/tree/4fe285d3ee815328ae8397669f5d07f9cbd9ea83) | ライブラリ、利用例、保存済みの回答 |
| 手元の配布版 | `0.29.2+aa404b0` | 同じ照合に加え、モデルを呼び出す測定と入力文の復元 |

Data の基準は `emela-data-0.1.0.zip`（SHA-256 `77f9d236310db606a8b613dd539b3df050b90f4c12d97901a8a9cdd822892c9a`）です。この基準の 14 関数に区間検査の `Data.check_ranges` を加えた 15 関数（Grid の 6 関数と合わせて計 21 関数）を Lean モデルの検証対象とし、別途 `src/contract.emel`（`test/contract_test.emel` を含む）にテスト時契約補助の `Data.Contract` 群を追加しています。`Data.Contract` の補助関数は Lean モデルの集計には含めません。別の版の公開 API は `./api --pome /path/to/pome 関数名 --brief` で調べられます。

## 変更を検出する

```sh
./tools/run tools/proofdocs.py --check
./tools/run tools/proofdocs.py --check --spec /path/to/spec --main
```

`--spec` は該当コミットを含むローカルの spec リポジトリを使い、`git show` で固定した節の位置を調べます。作業ツリーの切り替えは不要です。`--main` は両方の公式リポジトリにネットワーク経由で問い合わせ、先端と記録が異なると終了します。自動で固定値を書き換えません。差分を確認してから [再検証の手順](AUTHORING.md) を使います。

[d9a7064 から 4fe285d への変更](https://github.com/emela-lang/emela/compare/d9a7064447c0ed3b7debae038975162e99bf07db...4fe285d3ee815328ae8397669f5d07f9cbd9ea83) は、型や `fails` を書いたループでの `break` の扱いです。コンパイラ側で `index-expression`、`numerals`、`text-expression` の 3 組が変更ファイルを参照していました。追加された `LocalFn.breaks` と初期化箇所を確認し、型検査とコード生成を含む検証を再実行しました。[上流が追加した回帰例](https://github.com/emela-lang/emela/blob/4fe285d3ee815328ae8397669f5d07f9cbd9ea83/crates/emela-codegen-c/tests/programs/break_in_a_typed_loop.emel) を一時 Pome で試すと、旧版では `E3201`、新版の JS、ネイティブ、Wasm ではそれぞれ [期待出力](https://github.com/emela-lang/emela/blob/4fe285d3ee815328ae8397669f5d07f9cbd9ea83/crates/emela-codegen-c/tests/programs/break_in_a_typed_loop.expected) と一致しました。ループの意味論全体の証明は今後の課題です。

[4fe285d から 8e113a0 への変更](https://github.com/emela-lang/emela/compare/4fe285d3ee815328ae8397669f5d07f9cbd9ea83...8e113a0eb16fde5c127f7bf938da62393ae7cc33) は、`with` の項目が自身と同じ効果を要求するときの型検査です。変更した 8 ファイルに直接対応する 7 組と、そこを参照する 2 組を確認しました。`rows` の Lean モデルが扱うのは単相の式です。今回修正された型引数の推論は実行照合の対象です。

[公式の回帰例](https://github.com/emela-lang/emela/blob/8e113a0eb16fde5c127f7bf938da62393ae7cc33/crates/emela-types/tests/effects/handlers.rs#L476-L615) から `Adds` と `Holds` を使う最小例を作り、両版の `emela check` で比較しました。`Adds` の初期化には外側からの `Box[Int]` が必要です。

| 条件 | `4fe285d` | `8e113a0` |
|---|---|---|
| 同じ `with` に `Holds(v: 41)` を置き、型を推論 | 成功 | `E4301` |
| 同じ `with` に `Holds[Int](v: 41)` を置き、型を明記 | `E4301` | `E4301` |
| さらに外側の `with` から `Holds(v: 123)` を供給 | 成功 | 成功 |

## 別冊のコンパイラ検証

同じリビジョンに合わせた独立プロジェクトを `emela-lean-8e113a0.zip` として別に用意しています。このライブラリの利用や `./certificate` には不要です。展開した `emela-lean` で次を実行できます。

```sh
./check --replay
./check --full --main --export
./check --preview-main
```

`--replay` は配布内容と保存した証明を検査します。`--full --main --export` は上流の取得、ビルド、実行照合を含みます。`--preview-main` は新しい先端を別ディレクトリで調査するコマンドです。上流の作業中のソースは変更しません。`docs/index.html` で仕様の節と実装・定理を両方向にたどれます。

- 仕様の 292 節中 77 節、実装 78 ファイルについて 71 組の対応が登録されています。登録定理は 512 件で、そのうち 324 件は実装から抽出した定義を直接または間接に参照します。
- 一致する性質に加えて、5 件の反例と 3 件の版による差を含みます。`docs/FINDINGS.md` に条件と具体例があります。
- 未対応の節、抽出や変換自体、各バックエンドまでの意味の保存は引き続き課題です。対応のある節も、節全体を証明済みという意味ではありません。
