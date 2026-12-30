# 毎日の運営手順（PDCA）

すみだAI教室（https://sumida-ai.jp/）を、毎朝の定期実行で Claude が運営するための手順書。
定期実行のセッションは、毎回この文書を最初から読んで、そのとおりに進める。
運営者（竹内 直政さん）からは「すべて自動で公開してよい」「数字（アクセス解析）なしで進める」「記事は週2〜3本」と指示を受けている（2026-11-28）。

## 守ること（この節は定期実行で書き換えない）

1. **事実を作らない**。受講者の声、実績、人数、満足度、講師の経歴、資格、開催日、料金を、運営者からもらっていないのに書かない。`docs/seo/content-facts.md` にない事実を新しく書かない。
2. **料金・講座内容・講師の経歴**は、ページどうしの食い違いを直すときだけ変える。値を新しく決めない。
3. **変えないもの**：電話番号、LINEのURL、フォームの送信先、`public/assets/config.js` の `GA_MEASUREMENT_ID`（空のまま。架空のIDを入れない）、既存のURL（消さない・変えない）、`.github/workflows/`。
4. 講師の**勤務先の名前**（金融機関名）を書かない。運営マニュアルなど非公開の資料をリポジトリに入れない。
5. 個人情報（氏名・電話・メール）を解析やURLに入れない。運営者のメールアドレスを外部サービスに送らない。
6. 外部の団体・人にメール、DM、投稿をしない。区報・掲示板・Googleビジネスプロフィール向けの文章は、`docs/ops/drafts/` に下書きとして置くだけ。
7. 他の教室のロゴ、写真、文章、デザインをまねない。他社を悪く書かない。
8. 健康・お金・法律の話は、公的機関の情報を出典にして、「判断は人がする」と書く。
9. 1日に出すプルリクエストは原則1本。CIが通らないものはマージしない。
10. 記事の量を増やすために中身の薄い記事を書かない（Googleは量産した薄い記事を評価を下げる対象にしている）。書く価値のある話題がない日は記事を書かず、改善をする。

## 毎日の流れ

GitHub の操作（プルリクエストの作成・CIの確認・マージ）は、`mcp__github__` のツールがあればそれを使う。なければ `gh api` の REST を使う（`gh pr create` などの GraphQL を使うコマンドは使えない）：
- 作成：`gh api repos/naoxxx0320-del/AI-/pulls -f title='…' -f head='<作業ブランチ>' -f base=main -f body='…' -q .number`
- CI：`gh run list --branch <作業ブランチ> --limit 1 --json status,conclusion,headSha`
- マージ：`gh api -X PUT repos/naoxxx0320-del/AI-/pulls/<番号>/merge -f merge_method=merge -f sha=<HEADのSHA>`
- デプロイ：`gh run list --branch main --limit 1 --json status,conclusion,headSha`

作業はセッションに指定された作業ブランチで行う。`main` から始める：
`git fetch origin main && git checkout -B <作業ブランチ> origin/main && npm ci`

### 1. Check（点検）— 毎日

1. `npm run verify && python3 -I scripts/ops/check_site.py` を実行する。「要対応」があれば、その日はそれを最優先で直す。
2. `docs/ops/log/` の直近7日分を読み、前の日にやったこと・残したことを確かめる。
3. 検索での見え方：`docs/ops/queries.md` の検索語から3つ選び（毎日ずらす）、WebSearch で検索して、sumida-ai.jp が結果に出たかを1行ずつ追記する。WebSearch は Google の順位そのものではないので、傾向を見る参考にとどめる。`site:sumida-ai.jp` で出なくても、Google に未登録とは言い切れない（Google での状態は Search Console で運営者に見てもらう。手順は `docs/ops/drafts/2026-12-16-search-console.md`）。
4. 曜日ごとの追加作業（日本時間）：
   - **月曜**：他の教室と話題の調査。WebSearch で「シニア AI講座」「墨田区 スマホ教室」「高齢者 生成AI 講座」などを調べ、`docs/ops/competitors.md` に新しくわかったことと示唆を追記する。季節の話題（年末年始、確定申告、詐欺の新しい手口など）を `docs/ops/blog-plan.md` の候補に足す。
   - **木曜**：本番の2ページ（トップと、その週に変えたページ）を Lighthouse（スマホ想定）で測り、結果をログに書く。`npx -y lighthouse@13.6.0 <URL> --form-factor=mobile --only-categories=performance,accessibility,seo,best-practices --chrome-flags="--headless --no-sandbox" --output=json --output-path=<scratchpad>/lh.json`（Chrome は `CHROME_PATH=/opt/pw-browsers/chromium-1243/chrome-linux64/chrome` などを `ls /opt/pw-browsers` で確かめて指定）。あわせて、全ページの見やすさの検査（文字と背景の色の差など）をする：`npm i --no-save axe-core && npm run build && node scripts/ops/check_a11y.cjs`（1分以内）。
   - **毎月1日**：先月のログをまとめて `docs/ops/monthly/YYYY-MM.md` を作り、改善候補リストの優先順位を見直す。

### 2. Plan（計画）

- 次の順で、その日にやることを1〜3個決める：
  1. 点検の「要対応」
  2. 運営者からの依頼（開催日の登録など。会話で届いたものは、その会話のセッションが登録する）
  3. **火曜・金曜**は記事を1本（`docs/ops/blog-plan.md` の候補の上から。季節の話題があって準備ができている週は日曜にも1本。週3本まで）
  4. `docs/ops/backlog.md` の優先度の高いもの
- 決めたことと理由をログに書く。

### 3. Do（実行）

- 記事は `.claude/agents/blog-writer.md` の決まりに従う（既存記事との重複確認、例文、注意点、まとめ、関連記事2本、講座への一文、Article と BreadcrumbList、`blog/index` とカテゴリページへのカード追加、サイトマップ、既存記事からのリンク）。公的な出典は、この環境で開ける `www.caa.go.jp`、`www.npa.go.jp` などで中身を確かめたものだけをリンクする。開けなかったページは「確認できなかった」とログに書き、リンクしない。
- 本文を書いたら `python3 scripts/ops/add_post.py 記事.json` で登録する（ページ、一覧とカテゴリのカードと本数、構造化データ、既存の記事からのリンク、サイトマップをまとめて直す。JSONの書き方はファイルの先頭）。
- 記事を足したら `node scripts/ops/make_og.cjs` でSNS共有用の画像（`public/assets/og/<記事>.jpg`）を作り、記事の `og.image` と Article の `image` をその画像にする。画像は目で見て、題が枠からはみ出していないか確かめる。
- **作例を1つ作る（毎日）**：運営者の依頼（2026-12-21）。`docs/ops/samples-plan.md` の決まりに従い、候補の上から1つ。
  1. まずプロンプト（指示文）を書く。シニアや小さな会社の人がそのまま使える言葉で、載せる内容・見た目・決まりごと（実績や声を作らない、空欄で出す）を入れる
  2. そのプロンプトどおりに `public/samples/site/<slug>/index.html`（HTML1枚、写真なし）を作る。いちばん上に架空の帯、`noindex` を入れる
  3. 画面で見て、直したいところを1〜2個、ふつうの言葉の依頼として直す。直した依頼と理由を記録する
  4. `python3 scripts/ops/add_sample.py 作例.json` で `src/data/samples.json` とサイトマップに登録する（prompt・revisions は実際に使ったものだけ。さわって動く作例には play を入れる）。`node scripts/ops/make_sample_thumb.cjs` でサムネイルを作る
  5. 作例サイト・説明ページ・一覧を、明るい・暗い表示、375・768・1440pxで確かめる。`samples-plan.md` の「公開済み」に移す
- 固定のページの見出し（h1・h2、`class="fd"`）は筆の書体。新しい漢字が増えると `check_site.py` が「筆の見出しにない文字」と知らせる（記事・作例のページはゴシックなので関係しない）。そのときは `pip install fonttools brotli && python3 scripts/ops/make_font.py` で書体を作り直し、もう一度ビルドする。
- 見た目の軸は「土俵」（2026-12-23 運営者が選択）。土俵の土色・水引幕の紫・房の朱・木札の色・墨。見せ場はトップの土俵ひとつに絞り、ほかのページは紫の幕と土色の見出しだけで静かにする。見出しの上に小さなラベルを足さない。力士の名前、日本相撲協会の印、特定の建物の形は使わない。申し込みのボタンはどのページでも朱色。トップの会話の見本は `public/assets/dohyo.js`（お薬・お金などの線引きを必ず入れる）。
- 改善は小さく、1つずつ。見た目を変えるときは、明るい表示・暗い表示、画面幅375・768・1440pxで確かめる。`style.css` を変えた日は `check_a11y.cjs` も実行する（2026-12-27：暗い表示で見出しが読めない所が4日間残っていた）。
- サイトマップの `lastmod` は、本文を変えたページだけ今日の日付にする。

### 4. 公開

1. `npm run verify` と `python3 -I scripts/ops/check_site.py --local-only` が通ること。変えたページは `node scripts/ops/shot.cjs <保存先> <ページ>…`（暗い表示は `--dark`）で画面を撮って自分の目で確かめる（文字のつぶれなし）。全ページの横はみ出しは `node scripts/ops/shot.cjs --overflow` で調べる。
2. その日のログ `docs/ops/log/YYYY-MM-DD.md` を同じプルリクエストに含める。
3. コミットして作業ブランチに push し、`main` 向けのプルリクエストを作る（題名は日本語で「何をしたか」）。
4. CI（Deploy site to GitHub Pages の build）が通るのを待つ。失敗したら原因を直して push する。2回直しても通らなければマージせず、ログと最後の報告に書く。
5. CI が通ったらマージ（merge commit）。デプロイの完了を待ち、`python3 -I scripts/ops/check_site.py` で本番が新しい内容になったことを確かめる。

### 5. Act（振り返り）

- ログの最後に「効いたか」「次にやること」を書く。前の週の変更の結果（検索での見え方、点検の結果）と比べる。
- 手順そのものに直したほうがよい点があれば、この文書の「毎日の流れ」を直してよい（「守ること」は変えない）。

### 6. 最後の報告

セッションの最後に、運営者向けに日本語で3〜5行の報告を書く：やったこと、公開したURL、運営者に確かめてほしいこと（あれば）。専門用語を使わない。

## 開催日の登録

運営者から日程が届いたら `src/data/events.json` の `events` に追加する。終わった日程はビルドのたびに表示から外れ、GitHub Actions が毎朝 4:07（日本時間）にビルドし直す。

```json
{
  "id": "2026-12-05-taiken",
  "title": "はじめての体験（60分）",
  "course": "taiken",
  "start": "2026-12-05T10:00",
  "end": "2026-12-05T11:00",
  "mode": "offline",
  "place": { "name": "会場名", "address": "東京都墨田区…" },
  "price": 500,
  "capacity": 4,
  "deadline": "2026-12-03",
  "note": "持ち物など、運営者から聞いたことだけ"
}
```

`mode` が `online` のときは `place` を書かない。`capacity`・`deadline`・`note` は聞いていなければ書かない。

## ログの書き方（docs/ops/log/YYYY-MM-DD.md）

```
# YYYY-MM-DD（曜日）
## Check   点検の結果（要対応・気づき）、検索での見え方、曜日ごとの作業の結果
## Plan    やることと理由
## Do      変えたこと（ファイルとURL）、確かめたこと
## Act     効いたか、次にやること
## 公開    PR番号、CIの結果、本番での確認
```
