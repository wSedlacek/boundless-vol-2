export function downloadUrl(url: string, filename: string) {
  // A modal can make everything outside its content inert, including links appended to body.
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
}

export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  try {
    downloadUrl(url, filename);
  } finally {
    setTimeout(() => {
      URL.revokeObjectURL(url);
    }, 5000);
  }
}

export function downloadBytes(bytes: Uint8Array, filename: string) {
  downloadBlob(new Blob([new Uint8Array(bytes)], { type: 'application/octet-stream' }), filename);
}
