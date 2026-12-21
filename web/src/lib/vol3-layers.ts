const layerNames: Record<string, string> = {
  '389': 'Nuvema Town',
  '390': 'Home 1F',
  '391': 'Bedroom 2F',
  '16': 'Nacrene City',
  '23': 'Trade House',
  '96': 'Driftveil City',
  '101': 'Trade House',
  '343': 'Trade House',
  '378': 'Route 15',
  '382': 'Trailer',
  '388': 'Rest Cabin',
  '412': 'Undella Town',
  '415': 'Trade House',
  '152': '1F',
  '153': 'B1F',
  '160': '1F',
  '161': 'B1F',
  '155': 'East Highway',
  '15502': 'West Woods',
  '253': 'East Span',
  '25302': 'West Span',
  '263': 'West Span',
  '26302': 'East Span',
  '326': 'North',
  '32601': 'South',
  '331': 'East River',
  '33102': 'Northwest',
  '337': 'West Trail',
  '33702': 'Northeast',
  '370': 'South Coast',
  '37002': 'North Cliffs',
  '374': 'Lower Bridges',
  '37402': 'Waterfalls',
  '238': 'P2 Laboratory',
  '387': 'Route 18',
  '338': '1F',
  '339': '2F',
  bw1_nacrene_gym: '1F',
  bw1_zone_19: 'B1F',
  bw1_zone_30: 'Plaza',
  bw1_zone_32: 'North',
  bw1_zone_49: 'B1',
  bw1_zone_58: 'B2',
  bw1_zone_60: 'B3',
  bw1_zone_340: '3F',
  bw1_zone_341: '4F',
  bw1_zone_342: 'Roof',
  bw1_challengers_cave: 'B1F',
  bw1_zone_354: 'B2F',
  bw1_zone_352: '1F',
  bw1_zone_355: 'Route 10',
  bw1_ns_castle: '1F',
  bw1_black_city: 'Black City',
};

export function floorLabel(layer: string, index: number) {
  const zone = Number(layer.replace('bw1_zone_', ''));
  if (zone >= 356 && zone <= 364) {
    return 'Gate ' + (zone - 355);
  }
  if (zone >= 1 && zone <= 5) {
    return 'B' + zone;
  }
  if (zone >= 265 && zone <= 277) {
    const floor = Math.floor((zone - 265) / 4) + 2;
    const room = (zone - 265) % 4;
    return floor + 'F' + (room ? ' · ' + room : '');
  }
  if (zone === 278) {
    return '6F';
  }
  return layerNames[layer] ?? String(index + 1).padStart(2, '0');
}
