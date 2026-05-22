import { GmailAppPasswordPanel } from "./GmailAppPasswordPanel";
import { GoogleOAuthPanel } from "./GoogleOAuthPanel";

/**
 * Two-path Google setup: app password (recommended) vs OAuth (technical).
 */
export function GoogleAccountSetup() {
  return (
    <div className="mt-8 space-y-0">
      <section className="luminara-card p-6">
        <h2 className="font-heading text-2xl text-[var(--gold)]">Google &amp; Gmail</h2>
        <p className="mt-2 font-body text-sm text-[var(--text-secondary)]">
          Choose how you connect. Most teams only need the <strong>recommended</strong> path for
          cold outreach; use OAuth when you want Analytics, Ads, Search Console, or API-level Gmail.
        </p>

        <div className="mt-5 grid gap-3 md:grid-cols-2">
          <div className="rounded-xl border-2 border-[var(--gold)]/50 bg-[var(--gold)]/5 p-4">
            <p className="text-xs font-medium uppercase tracking-wide text-[var(--gold-light)]">
              Recommended · non-technical
            </p>
            <p className="mt-2 font-heading text-lg text-[var(--text-primary)]">
              Gmail + app password
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-4 font-body text-xs text-[var(--text-secondary)]">
              <li>Send branded outreach (SMTP)</li>
              <li>Auto-stop sequences when prospects reply (IMAP)</li>
              <li>No Google Cloud project</li>
            </ul>
          </div>

          <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-secondary)] p-4">
            <p className="text-xs font-medium uppercase tracking-wide text-[var(--text-muted)]">
              Advanced · technical
            </p>
            <p className="mt-2 font-heading text-lg text-[var(--text-primary)]">
              Google OAuth
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-4 font-body text-xs text-[var(--text-secondary)]">
              <li>GA4, Google Ads, Search Console</li>
              <li>Optional Gmail via Google API</li>
              <li>Requires Desktop OAuth client JSON</li>
            </ul>
          </div>
        </div>
      </section>

      <GmailAppPasswordPanel embedded />
      <GoogleOAuthPanel embedded />
    </div>
  );
}
