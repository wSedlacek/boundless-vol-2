// Older guide workers cached Vite source modules with expired dependency URLs.
// Retire only this app's worker before the browser requests any of those modules.
const retireGuideWorker = async (): Promise<boolean> => {
  if (!('serviceWorker' in navigator)) {
    return false;
  }

  const workers = navigator.serviceWorker;
  const url = new URL('/sw.js', location.origin).href;
  const registration = await workers.getRegistration('/');

  if (registration?.active?.scriptURL !== url) {
    return false;
  }

  const controlled = workers.controller?.scriptURL === url;

  return (await registration.unregister()) && controlled;
};

if (await retireGuideWorker().catch(() => false)) {
  location.reload();
} else {
  // A tab can request an old optimized URL during a dependency restart.
  // Retry the document once, without masking application exceptions or looping.
  const retryKey = 'guide:dev:module-retry';

  try {
    await import('./main');
    sessionStorage.removeItem(retryKey);
  } catch (error) {
    const failedImport =
      error instanceof TypeError &&
      /dynamically imported module|importing a module script failed|loading module/iu.test(error.message);

    if (!failedImport || Date.now() - Number(sessionStorage.getItem(retryKey)) < 30_000) {
      throw error;
    }

    sessionStorage.setItem(retryKey, String(Date.now()));
    location.reload();
  }
}
