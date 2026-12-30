/**
 * 作例（AIで作ったサンプルのコーポレートサイト）の一覧。
 * データは src/data/samples.json。サイト本体は public/samples/site/<slug>/index.html。
 */
import data from '../data/samples.json';
import { SITE } from '../site';

export type Sample = {
  slug: string;
  date: string;
  name: string;
  industry: string;
  summary: string;
  point: string;
  /** さわって動く作例だけ：何をすると、どうなるか（1文） */
  play?: string;
  prompt: string;
  revisions: { ask: string; why: string }[];
  colors: string[];
};

/** 新しい順 */
export const samples: Sample[] = [...(data as { samples: Sample[] }).samples].sort((a, b) => b.date.localeCompare(a.date));

export const siteUrl = (s: Sample) => `/samples/site/${s.slug}/`;
export const pageUrl = (s: Sample) => `/samples/${s.slug}.html`;
export const thumbUrl = (s: Sample) => `/assets/samples/${s.slug}.jpg`;
export const absolute = (p: string) => `${SITE.url}${p}`;

const WD = ['日', '月', '火', '水', '木', '金', '土'];
export function fmtDate(d: string) {
  const [y, m, day] = d.split('-').map(Number);
  const w = WD[new Date(Date.UTC(y, m - 1, day)).getUTCDay()];
  return `${y}年${m}月${day}日（${w}）`;
}
