import guideData from './vol3-data.json';

const exclusive = new Set(guideData.statics.bw1Exclusives);
export const firstJourney = new Map(
  guideData.statics.linked.filter((entry) => exclusive.has(entry.species)).map((entry) => [entry.speciesId, entry]),
);

export function firstJourneyEncounter(anchor: string) {
  const id = /(?:static|leg)-(\d+)-0\b/u.exec(anchor)?.[1];
  return id ? firstJourney.get(Number(id)) : undefined;
}

export function updateLegendaryReferences(fragment: DocumentFragment) {
  const castle = fragment.querySelector('#lvar-5-b2')?.closest('.var-switcher');
  if (castle) {
    castle.querySelector('.var-sw-bar')?.remove();
    castle.querySelector('#lvar-5-w2')?.remove();
  }
  for (const paragraph of fragment.querySelectorAll('p, .sd-bul li, .ev-beat-body')) {
    if (!paragraph.textContent.includes('Dragonspiral') && !paragraph.textContent.includes('Reshiram or Zekrom')) {
      continue;
    }
    if (paragraph.textContent.includes('Visit Dragonspiral Tower for Reshiram and Zekrom')) {
      paragraph.textContent =
        'Ride the Brown Line to Anville Town for Team Galactic and the Distortion World. Bring Oak’s Letter to Flower Paradise for Shaymin. Search Wellspring Cave for Mewtwo, Abyssal Ruins for Kyogre and Clay Tunnel for Groudon. Find Regirock, Regice and Registeel in the Underground Ruins, then visit Regigigas in Twist Mountain. Look for Dialga and Heatran in Reversal Mountain, Palkia in Seaside Cave, Zekrom at Dragonspiral Tower and Eternatus on Route 10. Take the Lunar Wing to Marvelous Bridge for Cresselia.';
    } else if (paragraph.textContent.includes('Unlocks Dragonspiral Legendaries')) {
      paragraph.textContent = 'Climb Dragonspiral Tower with the Dark Stone to awaken Zekrom.';
    } else {
      for (const node of paragraph.childNodes) {
        if (node.nodeType === Node.TEXT_NODE && node.textContent) {
          node.textContent = node.textContent
            .replace('Reshiram or Zekrom', 'Zekrom')
            .replace('the Light or Dark Stone', 'the Dark Stone')
            .replace('Dark/Light Stone', 'Dark Stone')
            .replace(' That also wakes Kyurem in Giant Chasm.', '');
        }
      }
    }
  }
  for (const card of fragment.querySelectorAll<HTMLElement>('.leg-dex-card[id^="leg-"]')) {
    const entry = firstJourneyEncounter(card.id);
    if (!entry) {
      continue;
    }
    if (entry.requiresBw1Clear) {
      card.remove();
      continue;
    }
    const gate = entry.minBadges + ' badges';
    card.dataset['staticLv'] = String(entry.level);
    card.dataset['staticZone'] = entry.location;
    card.dataset['staticCat'] = 'Act 1 · ' + gate;
    card.dataset['staticStory'] = entry.note;
    card.dataset['q'] = [entry.species, entry.location, entry.note].join(' ').toLowerCase();
    const detail = card.querySelector('.dex-desc-snip');
    if (detail) {
      detail.textContent = entry.note;
    }
  }
  for (const el of fragment.querySelectorAll<HTMLElement>('.ak-row[onclick*="static-"],article[id^="static-"]')) {
    const anchor = el.getAttribute('onclick') ?? el.id;
    if (!firstJourneyEncounter(anchor)) {
      continue;
    }
    if (el.classList.contains('ak-row') && anchor.includes('static-643-0')) {
      el.setAttribute('onclick', anchor.replace('static-643-0', 'static-644-0'));
      const link = el.querySelector('.ak-link');
      if (link) {
        link.textContent = 'Zekrom (Lv 66)';
      }
    } else {
      el.remove();
    }
  }
}
