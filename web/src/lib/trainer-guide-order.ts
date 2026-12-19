/** Walkthrough appearance order for Trainer Dex rows. */

export interface TrainerGuideRec {
  n?: string;
  a?: string;
  ch?: string;
}

export interface GuideSectionHtml {
  html: string;
}

const VBLOCK_RE = /<div\b[^>]*\bdata-vb="(\d+)"[^>]*>\s*<\/div>/gu;
const EVENT_RE =
  /data-tid="(\d+)"|data-trainer-link="(\d+)"|data-tr-sv="([\d,]+)"|data-trk="([^"]+)"|id="(?:tr-(?:z\d+|id)|sd-tr|mb-tr)-(\d+)"|id="boss-([^"]+)"/gu;

export function assembleSectionHtml(
  shell: string,
  blocks: ReadonlyArray<string | undefined>,
  vblockCount: number,
): string {
  if (vblockCount <= 0) {
    return shell;
  }
  const parts: string[] = [];
  let pos = 0;
  for (const match of shell.matchAll(VBLOCK_RE)) {
    const index = match.index ?? 0;
    parts.push(shell.slice(pos, index), blocks[Number(match[1])] ?? '');
    pos = index + match[0].length;
  }
  parts.push(shell.slice(pos));
  return parts.join('');
}

export function overlayPackedBlocks(
  blocks: Array<string | undefined>,
  packs: ReadonlyArray<{ start: number; html: ReadonlyArray<string> }>,
): Array<string | undefined> {
  const next = blocks.slice();
  for (const pack of packs) {
    pack.html.forEach((html, index) => {
      next[pack.start + index] = html;
    });
  }
  return next;
}

function chapterNumber(ch: string | undefined): number {
  const match = /^Ch\.\s*(\d+)$/u.exec(ch ?? '');
  return match ? Number(match[1]) : 99;
}

function addGroup(groups: Map<number, Set<number>>, tids: ReadonlyArray<number>): void {
  const merged = new Set<number>();
  for (const tid of tids) {
    if (!Number.isFinite(tid) || tid <= 0) {
      continue;
    }
    merged.add(tid);
    for (const other of groups.get(tid) ?? []) {
      merged.add(other);
    }
  }
  if (merged.size === 0) {
    return;
  }
  for (const tid of merged) {
    groups.set(tid, merged);
  }
}

export function trainerGuideGroups(
  trainers: Record<string, TrainerGuideRec>,
  trTidToKey: Record<string, string>,
): Map<number, number[]> {
  const groups = new Map<number, Set<number>>();
  const byKey = new Map<string, number[]>();
  const byCard = new Map<string, number[]>();

  for (const [tidStr, rec] of Object.entries(trainers)) {
    const tid = Number(tidStr);
    if (!Number.isFinite(tid)) {
      continue;
    }
    const key = trTidToKey[tidStr];
    if (key) {
      const list = byKey.get(key) ?? [];
      list.push(tid);
      byKey.set(key, list);
    }
    if (rec.a && rec.n) {
      const card = `${rec.a}\0${rec.n}`;
      const list = byCard.get(card) ?? [];
      list.push(tid);
      byCard.set(card, list);
    }
  }

  for (const tids of byKey.values()) {
    addGroup(groups, tids);
  }
  for (const tids of byCard.values()) {
    if (tids.length > 1) {
      addGroup(groups, tids);
    }
  }

  const out = new Map<number, number[]>();
  for (const [tid, set] of groups) {
    out.set(
      tid,
      [...set].sort((a, b) => a - b),
    );
  }
  return out;
}

function tidsForTrackerKey(key: string, trTidToKey: Record<string, string>): number[] {
  if (key.startsWith('tr:')) {
    const tid = Number(key.slice(3));
    return Number.isFinite(tid) ? [tid] : [];
  }
  if (!key.startsWith('boss:')) {
    return [];
  }
  return Object.entries(trTidToKey)
    .filter(([, value]) => value === key)
    .map(([tid]) => Number(tid));
}

export function collectTrainerGuideOrder(
  sections: ReadonlyArray<GuideSectionHtml>,
  trainers: Record<string, TrainerGuideRec>,
  trTidToKey: Record<string, string>,
): number[] {
  const known = new Set(Object.keys(trainers).map(Number));
  const groups = trainerGuideGroups(trainers, trTidToKey);
  const seen = new Set<number>();
  const order: number[] = [];

  const place = (tid: number): void => {
    const members = groups.get(tid) ?? [tid];
    for (const member of members) {
      if (!known.has(member) || seen.has(member)) {
        continue;
      }
      seen.add(member);
      order.push(member);
    }
  };

  for (const section of sections) {
    for (const match of section.html.matchAll(EVENT_RE)) {
      if (match[1] || match[2] || match[5]) {
        place(Number(match[1] || match[2] || match[5]));
        continue;
      }
      if (match[3]) {
        for (const tid of match[3].split(',')) {
          place(Number(tid));
        }
        continue;
      }
      if (match[4]) {
        for (const tid of tidsForTrackerKey(match[4], trTidToKey)) {
          place(tid);
        }
        continue;
      }
      if (match[6]) {
        for (const tid of tidsForTrackerKey(`boss:${match[6]}`, trTidToKey)) {
          place(tid);
        }
      }
    }
  }

  const leftover = [...known]
    .filter((tid) => !seen.has(tid))
    .sort((a, b) => {
      const left = trainers[String(a)];
      const right = trainers[String(b)];
      return chapterNumber(left?.ch) - chapterNumber(right?.ch) || a - b;
    });
  return order.concat(leftover);
}

export function trainerGuideRankMap(order: ReadonlyArray<number>): Map<number, number> {
  return new Map(order.map((tid, index) => [tid, index]));
}

export function compareTrainerGuideRanks(a: number, b: number, ranks: Map<number, number>): number {
  return (ranks.get(a) ?? Number.MAX_SAFE_INTEGER) - (ranks.get(b) ?? Number.MAX_SAFE_INTEGER) || a - b;
}
