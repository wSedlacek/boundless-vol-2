// Generated legend rows identify their map pin by zone and index, even when
// The gift has no tracker checkbox or represents several starter choices.
export const giftTargets: Record<string, string> = {
  '27:0': 'gift-440-0', // Happiny Egg at the Day Care.
  '427:0': 'gift-choice-unova-starter',
  '263:0': 'leg-129-0', // Magikarp only has an appendix entry.
  '1044:2': 'gift-717-5',
  '90465:0': 'gift-490-0',
  '90232:1': 'gift-1041-0',
  '192:0': 'gift-25-7',
  '239:3': 'gift-1052-0', // Cosmog and its evolutions share a card.
  '332:0': 'gift-585-0',
  '396:1': 'gift-1052-0',
  '440:0': 'gift-1069-0',
  '440:1': 'gift-443-0',
  '568:0': 'gift-25-1',
  '1102:0': 'leg-179-0', // First of Primo's three egg entries.
  '1134:0': 'gift-133-0-2',
  '1183:0': 'gift-147-0',
  '1224:5': 'gift-236-0',
};

export function giftRowTarget(hover: string) {
  const pin = /^hiZonePin\((\d+),\s*(\d+),/.exec(hover);

  return pin && giftTargets[`${pin[1]}:${pin[2]}`];
}
