const KEY = "resumelens-owner";

let inMemory: string | null = null;

function newToken(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  return btoa(String.fromCharCode(...bytes))
    .replaceAll("+", "-")
    .replaceAll("/", "_")
    .replaceAll("=", "");
}

/** The secret that makes saved reports belong to this browser. */
export function ownerToken(): string {
  try {
    const saved = localStorage.getItem(KEY);
    if (saved) return saved;
    const token = newToken();
    localStorage.setItem(KEY, token);
    return token;
  } catch {
    // Storage is blocked: history lasts until the page is closed.
    inMemory ??= newToken();
    return inMemory;
  }
}
