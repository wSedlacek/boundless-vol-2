// Route 1's northwest cell is map_outsea filler. Use the decoded 630 × 960 atlas
// as a tileset for scenery only, leaving route coordinates and pins unchanged.
export function routeOneShore(canvas: HTMLCanvasElement) {
  const map = canvas.parentElement?.querySelector<HTMLImageElement>('img.atlas-img');
  if (!map) {
    return;
  }
  const paint = () => {
    const ctx = canvas.getContext('2d');
    if (ctx && map.naturalWidth === 630 && map.naturalHeight === 960) {
      drawShore(ctx, map);
    }
  };
  if (map.complete) {
    paint();
    return;
  }
  map.addEventListener('load', paint, { once: true });
  return () => map.removeEventListener('load', paint);
}

function drawShore(ctx: CanvasRenderingContext2D, map: HTMLImageElement) {
  ctx.imageSmoothingEnabled = false;
  function tile(x: number, y: number, w: number, h: number) {
    const c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    c.getContext('2d')?.drawImage(map, x, y, w, h, 0, 0, w, h);
    return ctx.createPattern(c, 'repeat') ?? 'transparent';
  }
  const grass = tile(74, 549, 37, 28);
  const flowers = tile(388, 220, 52, 36);
  const water = tile(0, 56, 270, 308);
  ctx.fillStyle = grass;
  ctx.fillRect(0, 0, 321, 366);
  const lake = new Path2D(`M144 380 V310 Q144 300 134 300 H102 Q92 300 92 290 V244 Q92 233 103 233 H137 Q148 233 148 222
 V176 Q148 166 158 166 H176 Q186 166 186 156 V137 Q186 127 196 127 H237 Q248 127 248 138
 V191 Q248 202 259 202 H263 Q274 202 274 213 V239 Q274 250 263 250 H235 Q225 250 225 260
 V310 Q225 320 235 320 H249 Q259 320 259 330 V380 Z`);
  const sea = new Path2D('M-30 400 H23 V291 Q23 277 9 277 H6 Q-6 277 -6 265 V222 Q-6 210 -18 210 H-30 Z');
  function bank(path: Path2D, bands: [number, string | CanvasPattern][]) {
    ctx.lineJoin = 'round';
    for (const [width, paint] of bands) {
      ctx.lineWidth = width * 2;
      ctx.strokeStyle = paint;
      ctx.stroke(path);
    }
    ctx.fillStyle = water;
    ctx.fill(path);
  }
  const soil = tile(265, 386, 9, 46);
  bank(lake, [
    [19, '#71603e'],
    [17, soil],
    [9, '#715039'],
    [7, '#bd9571'],
    [5, '#d5dde3'],
    [3, '#f9fcf6'],
    [1, '#7cacca'],
  ]);
  bank(sea, [
    [37, '#684a36'],
    [35, soil],
    [27, '#b99176'],
    [24, '#f8edce'],
    [10, '#fffbf2'],
    [8, '#a8c4d1'],
    [6, '#5f91ad'],
    [2, '#3276ab'],
  ]);
  const trees = [
    '################',
    '################',
    '#######..#######',
    '####......######',
    '###....##....###',
    '####..##......##',
    '######........##',
    '######........##',
    '####..........##',
    '###...........##',
    '##.............#',
    '..#............#',
    '..#...........##',
    '.............###',
    '.............###',
    '...###........##',
    '...###........##',
    '...###........##',
  ];
  for (const [row, line] of trees.entries()) {
    const y = Math.round(row * 20.625) + 6;
    for (let col = 0; col < line.length; col++) {
      const x = Math.round(col * 20.625) - 10;
      if (line[col] === '#') {
        ctx.save();
        ctx.beginPath();
        ctx.roundRect(x, y, 21, 21, 6);
        ctx.clip();
        ctx.drawImage(map, 321, 89, 20, 20, x, y, 21, 21);
        ctx.restore();
      }
    }
  }
  // Match the three bank edges exactly where the playable cell begins.
  ctx.drawImage(map, 0, 382, 58, 66, 0, 300, 58, 66);
  ctx.drawImage(map, 124, 379, 24, 34, 124, 332, 24, 34);
  ctx.drawImage(map, 255, 379, 25, 34, 255, 332, 25, 34);
  for (const [x, y, r] of [
    [111, 190, 12],
    [95, 196, 9],
    [114, 177, 8],
    [198, 86, 8],
    [211, 90, 6],
    [256, 275, 6],
    [253, 287, 7],
    [265, 268, 4],
    [118, 75, 6],
    [104, 84, 4],
  ] as const) {
    ctx.fillStyle = flowers;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }
  for (const [x, y] of [
    [112, 264],
    [132, 269],
    [222, 160],
    [247, 231],
    [177, 302],
  ] as const) {
    ctx.drawImage(map, 227, 426, 21, 23, x - 10, y - 11, 21, 23);
  }
}
