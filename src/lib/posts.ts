/**
 * ブログ記事のカードを、ブログ一覧（src/bodies/blog/index.html）から取り出して使い回す。
 * 一覧のカードを正とするので、題や説明を直すときは一覧のほうを直せばよい。
 */
import blogIndex from '../bodies/blog/index.html?raw';

const cards = blogIndex.match(/<a class="post-card[\s\S]*?<\/a>/g) ?? [];

/** カードの HTML。prefix はページから見た /blog/ への相対パス（トップなら "blog/"、course/ 配下なら "../blog/"） */
function card(html: string, prefix: string): string {
  return html
    .replace(/href="(?!https?:|\/|\.\.)/, `href="${prefix}`)
    .replace(/<h2>([\s\S]*?)<\/h2>/, '<h3>$1</h3>');
}

/** 新しい順に n 本 */
export function latestCards(n: number, prefix: string): string[] {
  return cards.slice(0, n).map((c) => card(c, prefix));
}

/** 指定した記事（ファイル名、.html なし）のカード。見つからないものは飛ばす */
export function cardsFor(slugs: string[], prefix: string): string[] {
  return slugs
    .map((s) => cards.find((c) => c.includes(`href="${s}.html"`)))
    .filter((c): c is string => !!c)
    .map((c) => card(c, prefix));
}

/** コース詳細ページ用の「関連する記事」の欄。alt は背景色つきにするか */
export function relatedSection(slugs: string[], alt: boolean): string {
  const list = cardsFor(slugs, '../blog/');
  if (!list.length) return '';
  return `<section${alt ? ' class="alt"' : ''} aria-labelledby="related-title"><div class="wrap"><div class="sec-head"><span class="kicker">ブログ</span><h2 id="related-title">このコースに関連する記事</h2></div><div class="grid-3">${list.join('')}</div><p class="center mt-md"><a class="text-link" href="../blog/">記事をすべて見る</a></p></div></section>\n`;
}
