/**
 * 講座・体験会の開催日を読み、表示用のHTMLと構造化データを作る。
 * 終了した日程はビルドした時点で外す（毎日の定期ビルドで自動的に消える）。
 */
import data from '../data/events.json';
import { SITE } from '../site';

export type EventItem = {
  /** 例: "2026-12-05-taiken" */
  id: string;
  /** 例: "はじめての体験（60分）" */
  title: string;
  /** コース詳細ページのファイル名（course/◯◯.html の ◯◯） */
  course: string;
  /** 日本時間。例: "2026-12-05T10:00" */
  start: string;
  end: string;
  /** "online" ならオンライン。それ以外は会場 */
  mode: 'online' | 'offline';
  place?: { name: string; address: string };
  /** 税込の円。無料なら 0 */
  price: number;
  /** 定員。わからなければ書かない */
  capacity?: number;
  /** 申込期限（日本時間の日付）。過ぎたら「受付終了」と表示 */
  deadline?: string;
  /** 補足（持ち物など）。運営者から聞いた事実だけを書く */
  note?: string;
};

const events = (data as { events: EventItem[] }).events;

const JST = '+09:00';
const toDate = (s: string) => new Date(s.length === 10 ? `${s}T23:59${JST}` : `${s}${JST}`);

export function upcoming(now = new Date()): EventItem[] {
  return events
    .filter((e) => toDate(e.end) > now)
    .sort((a, b) => toDate(a.start).getTime() - toDate(b.start).getTime());
}

const WD = ['日', '月', '火', '水', '木', '金', '土'];
function fmtDate(s: string) {
  const d = toDate(s);
  const j = new Date(d.getTime() + 9 * 3600e3);
  return `${j.getUTCMonth() + 1}月${j.getUTCDate()}日（${WD[j.getUTCDay()]}）`;
}
const fmtTime = (s: string) => s.slice(11, 16).replace(/^0/, '');
const esc = (s: string) =>
  s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
const yen = (n: number) => (n === 0 ? '無料' : `${n.toLocaleString('ja-JP')}円`);

/** 日程カードの一覧。予定がなければ空文字。prefix はページから見たサイト直下への相対パス（course/ 配下なら "../"） */
export function eventCards(list: EventItem[], now = new Date(), prefix = ''): string {
  if (!list.length) return '';
  const cards = list.map((e) => {
    const closed = e.deadline ? toDate(e.deadline) < now : false;
    const where = e.mode === 'online' ? 'オンライン（ご自宅から）' : esc(`${e.place?.name ?? ''}（${e.place?.address ?? ''}）`);
    return `<div class="p-card ev-card">
  <p class="ev-date"><time datetime="${e.start}${JST}">${fmtDate(e.start)} ${fmtTime(e.start)}〜${fmtTime(e.end)}</time></p>
  <h3><a href="${prefix}course/${esc(e.course)}.html">${esc(e.title)}</a></h3>
  <dl class="c-spec">
    <div><dt class="k">場所</dt><dd class="v">${where}</dd></div>
    <div><dt class="k">料金</dt><dd class="v">${yen(e.price)}（税込）</dd></div>
    ${e.capacity ? `<div><dt class="k">定員</dt><dd class="v">${e.capacity}名</dd></div>` : ''}
    ${e.deadline ? `<div><dt class="k">申込期限</dt><dd class="v">${fmtDate(e.deadline)}${closed ? '・受付終了' : ''}</dd></div>` : ''}
  </dl>
  ${e.note ? `<p class="note mt-md">${esc(e.note)}</p>` : ''}
</div>`;
  });
  return `<div class="grid-2 ev-list">${cards.join('\n')}</div>`;
}

/** コース詳細ページ用：そのコースの開催予定（最大4件）。予定がなければ空文字 */
export function courseEventsSection(course: string, now = new Date()): string {
  const list = upcoming(now).filter((e) => e.course === course).slice(0, 4);
  if (!list.length) return '';
  return `<section id="schedule" aria-labelledby="ev-title"><div class="wrap"><div class="sec-head"><span class="kicker">開催日程</span><h2 id="ev-title">このコースの開催日</h2></div>${eventCards(list, now, '../')}<p class="center mt-md"><a class="text-link" href="../schedule.html">すべての日程を見る</a></p></div></section>\n`;
}

/** Event の構造化データ（@graph に入れる配列） */
export function eventJsonLd(list: EventItem[]): object[] {
  return list.map((e) => ({
    '@type': 'Event',
    '@id': `${SITE.url}/schedule.html#${e.id}`,
    name: `${e.title}｜すみだAI教室`,
    startDate: `${e.start}${JST}`,
    endDate: `${e.end}${JST}`,
    eventStatus: 'https://schema.org/EventScheduled',
    eventAttendanceMode:
      e.mode === 'online' ? 'https://schema.org/OnlineEventAttendanceMode' : 'https://schema.org/OfflineEventAttendanceMode',
    location:
      e.mode === 'online'
        ? { '@type': 'VirtualLocation', url: `${SITE.url}/online.html` }
        : { '@type': 'Place', name: e.place?.name, address: { '@type': 'PostalAddress', streetAddress: e.place?.address, addressCountry: 'JP' } },
    url: `${SITE.url}/course/${e.course}.html`,
    organizer: { '@id': `${SITE.url}/#org` },
    offers: { '@type': 'Offer', price: e.price, priceCurrency: 'JPY', url: `${SITE.url}/contact.html`, availability: 'https://schema.org/InStock' },
    ...(e.capacity ? { maximumAttendeeCapacity: e.capacity } : {}),
  }));
}
