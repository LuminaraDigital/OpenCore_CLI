import { friendlyError } from "./client";
import { isDemoEnabled } from "./honest-mode";

export async function fetchWithFallback<T>(
  fetcher: () => Promise<T>,
  fallback: T,
  onError?: (message: string) => void
): Promise<T> {
  try {
    return await fetcher();
  } catch (err) {
    onError?.(friendlyError(err));
    if (isDemoEnabled()) return fallback;
    throw err;
  }
}
