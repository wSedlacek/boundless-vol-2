export function loadStoredList(key: string): string[] {
  try {
    const saved: unknown = JSON.parse(localStorage.getItem(key) ?? '[]');
    if (Array.isArray(saved)) {
      return saved.filter((value): value is string => typeof value === 'string');
    }
  } catch {
    /* Storage may be unavailable. */
  }
  return [];
}

export function saveStoredList(key: string, values: Iterable<string>) {
  try {
    localStorage.setItem(key, JSON.stringify([...values]));
  } catch {
    /*Session only.*/
  }
}
