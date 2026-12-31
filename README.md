# 米国マクロ指標トラッカー

FREDのデータで米国経済を「5つの問い」に分けて毎日判定する、個人用のダッシュボード。
GitHub Actions が **日本時間の火〜土 1:47**（米国の月〜金の発表分）にデータを取り直し、GitHub Pages に公開する。
mainに修正を反映した時も、その場で作り直す。
（前夜に米国で発表された指標を取り込める最も早い時刻。日次の金利は米国の前々日終値までになる）

| 問い | 主役（判定に使う） |
|---|---|
| 景気は拡大しているか | 実質GDP、鉱工業生産 |
| 雇用は崩れていないか | 雇用者数、サーム・ルール、新規失業保険申請件数 |
| インフレは2%に向かっているか | コアPCE、コアCPI |
| 金融環境は締まっているか | 実質金利、2年債 |
| 景気後退の予兆はあるか | 10年-3か月金利差、建築許可 |

補助指標（17本）と参考指標（3本：VIX・貿易収支・経常収支）は判定には使わず、確認用に表示する（合計31本）。

各指標には重要度（超重要・重要・中・低）を付けている。基準は「発表時に相場が動く大きさ＋FRBの政策への直結度」。

---

## はじめての設定（1回だけ・約10分）

1. **リポジトリを作る**
   GitHubで「New repository」→ 名前 `macro-dashboard` → **Public** を選んで作成
   （無料プランのGitHub PagesはPublicリポジトリが必要）

2. **ファイルをアップロードする**
   「uploading an existing file」→ zipを展開した中身を全部ドラッグ →「Commit changes」
   ※ `.github` フォルダは隠しフォルダ。Macは Finder で `Cmd + Shift + .` を押すと表示される。
   　アップロードされなかった場合は「Add file → Create new file」でファイル名に
   　`.github/workflows/update.yml` と入力し、中身を貼り付ける。

3. **FREDのAPIキーを登録する**
   Settings → Secrets and variables → Actions → 「New repository secret」
   Name: `FRED_API_KEY`／Secret: 自分のAPIキー

4. **Pagesを有効にする**
   Settings → Pages → Build and deployment の Source を **GitHub Actions** にする

5. **初回を手動で動かす**
   Actions タブ →「毎日データ更新」→「Run workflow」
   3〜5分で完了。ページは `https://acchan-iv.github.io/macro-dashboard/`

以降は毎朝自動で更新される。

---

## よく触る場所

| やりたいこと | 触るファイル |
|---|---|
| 判定の閾値を変える | `config/indicators.json` の `questions[].params` |
| 指標を追加・削除する | `config/indicators.json` の `indicators` に1ブロック足す／消す |
| 景気サイクル（4段階）を表示する | `config/indicators.json` の `settings.show_cycle` を `true` |
| 更新時刻を変える | `.github/workflows/update.yml` の `cron`（UTCで書く） |
| 重要度を変える | `config/indicators.json` の各指標の `tier`（S=超重要／A=重要／B=中／C=低） |
| 更新遅れと出す日数を変える | 各指標に `stale_days` を書く（例：ドル指数は週1回の公表なので14） |
| 2つの指標の差を新しい指標にする | `derived` を書く（例：`cutpricing` ＝ 2年債−FF金利） |

## 主な機能（2026-10 追加分）

- 前回の更新からの判定の変化（まとめの1行目。金融環境は3営業日続いたら変化とする。日数は `questions[].confirm_days`）
- 今日のまとめ（判定の変化・続いている警戒・直近の発表・次の超重要）
- 5つの判定に「何か月目か」と直近12か月の並び
- 12か月先の景気後退確率（NY連銀モデルの近似）
- 最近の発表結果に「改定」（前回発表時の値との比較）
- 雇用の判定ルールの候補比較（`config/indicators.json` の jobs → params → rule で切り替え：v1／v2／v2b／v2c）
- 過去の判定の「直近24か月」表示、ページ上部の目次

## 前年比・前月比の計算（2026-10-21 修正）

前年比・前月比・前月差は「データの個数」ではなく「日付」で1年前・1か月前と比べる。
FREDには未発表の月が空欄で入ることがある（2025年10月のCPIなど：政府閉鎖）。以前は個数で数えていたため、
その後の前年比が13か月前と比べた値になっていた（CPI 2026年9月：誤 4.02% → 正 3.72%）。
1年前の月だけが欠けている時（2026年10月のCPI前年比など）は、前後の月の幾何平均で補い「推定」と表示する。
回帰テスト：`python tests/test_transform.py`

## 市場予想（パスワードを入れた端末だけ表示）

「最近の発表結果」の「予想を表示（パスワード）」に入力すると、その端末だけに予想と結果の比較が出る（次回からは自動で表示。「予想を隠す」で端末から消える）。

- 予想は Forex Factory の週間カレンダー。提供元が再公開を禁止しているため、**暗号化した形でしか置いていない**（`docs/data/fc.json`）。
- 暗号：RSA-OAEP(SHA-256)＋AES-256-GCM。GitHub側は公開鍵（`config/fc_public.pem`）で暗号化するだけで、パスワードはGitHubにもページにも保存していない。秘密鍵はパスワードで暗号化して `docs/fc_key.json` に置いている（PBKDF2-SHA256 60万回）。
- 無料で取れるのは今週分だけなので、毎回の実行で週ごとに貯めて21日分を残す。前週分（2026/10/12〜16）は初回だけ TradingView の値を取り込んだ（`config/fc_seed.json`）。
- 比べる「結果」は予想と同じ基準でFREDから計算する（CPI・コアCPIの前年比は公式発表と同じ季節調整なし系列）。
- パスワードは大文字・小文字を区別しない。
- パスワードを変える：Claudeに「予想のパスワードを変えて」と頼む（今のパスワードが必要。`scripts/fc_keygen.py --change`）。

## 元に戻したい時

ブランチ `backup/2026-10-21`（予想表示の追加前）、`backup/2026-10-03`（改善一式の前）に保存してある。Claudeに「バックアップに戻して」と頼めば戻せる。

## 毎朝の通知

更新のたびに、記録の最後に「【通知】」の行を出す。Claudeの予約（平日1:50）がこの行を読み、判定が変わった時と更新に失敗した時だけスマホに知らせる。
一度知らせた変化は `summary.json` の `change_log` に印を付け、二度は知らせない。印は予約からの更新の時だけ付ける。

## AI連携

ページ上部の「AIに渡す」ボタンで、全指標・5つの判定・過去検証・発表予定をまとめたテキストをコピーできる（要約版 約1万字／直近24か月の推移つき 約2万字）。
ファイルは `data/ai_brief.md`・`data/ai_full.md` としても公開される。


`https://acchan-iv.github.io/macro-dashboard/data/summary.json` の `handoff_text` に、
その日の5つの判定・大きな変化・更新遅れ・次の発表予定が文章でまとまっている。
朝ルーティンやマクロ分析スキルからこのURLを読み込めば、手で写す必要がない。

## データの扱いについて

- **S&P500は入れていない**：S&P Dow Jones Indices が許可のない転載を禁止しているため（公開ページのため）。
- **ハイイールド債スプレッドも入れていない**：ICE社のデータで、FREDでは3年分のみ・第三者への公開は事前許可が必要なため。
- ミシガン大学指数とVIXは、FREDの表記に従って出典を明記している。ミシガン大学指数は提供元の要請でFREDでは1か月遅れ。
- ISM製造業指数は2016年にFREDから削除されたため、フィラデルフィア連銀の製造業指数で代用。

## 過去検証の注意

ページ下部の「過去の判定」は、各月末時点で発表済みだったはずのデータだけで判定している（発表までの日数は概算）。
ただし使っているのは後から改定された値なので、当時の速報値での判定とは一致しない場合がある。

## テスト（手元のPCで試す場合）

```
pip install -r requirements.txt
python tests/test_rules.py                         # 判定ルールのテスト（実データの値で検算）
python tests/test_forecast.py                      # 予想の暗号化・単位変換のテスト
python tests/test_transform.py                     # 前年比・前月比の計算（欠けた月があってもずれないか）
python tests/test_changes.py                       # 前回からの変化と通知の文（抜け・二重がないか）
python tests/test_freshness.py                     # 更新遅れの判定（週1回公表のドル指数を遅れと誤らないか）
python tests/make_fixtures.py tests/fixtures       # 偽データを作る
python scripts/build_data.py --offline tests/fixtures
cd docs && python -m http.server 8000              # http://localhost:8000 で確認（テストデータの表示が出る）
```

本番の取得を手元で試す場合は `FRED_API_KEY=xxxx python scripts/build_data.py`。

---

出典：FRED（セントルイス連邦準備銀行）ほか各統計の公表元。判定は設定ファイルのルールによる機械的な集計で、投資助言ではない。
