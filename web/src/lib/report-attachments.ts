const mib = 1024 * 1024;

async function downscale(file: File): Promise<Blob | null> {
  if (!file.size || file.size > 20 * mib || !/^image\/(png|jpeg|webp|bmp|x-ms-bmp)$/.test(file.type)) {
    return null;
  }
  const bitmap = await createImageBitmap(file);
  try {
    const canvas = document.createElement('canvas');
    const context = canvas.getContext('2d', { alpha: false });
    if (!context) {
      return null;
    }
    for (const edge of [1600, 1024, 720]) {
      const scale = Math.min(1, edge / Math.max(bitmap.width, bitmap.height));
      canvas.width = Math.max(1, Math.round(bitmap.width * scale));
      canvas.height = Math.max(1, Math.round(bitmap.height * scale));
      context.imageSmoothingQuality = 'high';
      context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
      const jpeg = await new Promise<Blob | null>((resolve) => {
        canvas.toBlob(resolve, 'image/jpeg', 0.85);
      });
      if (jpeg?.type === 'image/jpeg' && jpeg.size <= mib) {
        return jpeg;
      }
    }
    return null;
  } finally {
    bitmap.close();
  }
}

export async function reportBody(area: string, details: string, screenshot?: File, telemetry?: File) {
  const body = new FormData();
  body.set('area', area);
  body.set('details', details.trim());
  if (telemetry) {
    const suffix = /\.(otel\.bin|txt|log|jsonl)$/i.exec(telemetry.name)?.[1]?.toLowerCase();
    if (!suffix || !telemetry.size || telemetry.size > 8 * mib) {
      return null;
    }
    body.set('telemetry', telemetry, 'telemetry.' + suffix);
  }
  if (screenshot) {
    const jpeg = await downscale(screenshot);
    if (!jpeg) {
      return null;
    }
    body.set('screenshot', jpeg, 'screenshot.jpg');
  }
  return body;
}
