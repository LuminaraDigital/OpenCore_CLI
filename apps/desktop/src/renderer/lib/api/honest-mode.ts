/** When false (default), UI shows empty states — never fabricated metrics. */
export function isDemoEnabled(): boolean {
  return import.meta.env.VITE_LUMINARA_DEMO === "1";
}
