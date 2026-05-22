import type { ReactNode } from "react";

import { Logo } from "../../components/branding/Logo";
import { DEMO_TEAM } from "./client-portal-demo";
import "./client-portal.css";

export type PortalView = "home" | "this-week" | "leads" | "credits" | "settings";

type Props = {
  businessName: string;
  lumaBalance: number;
  view: PortalView;
  onNavigate: (v: PortalView) => void;
  onLogout?: () => void;
  children: ReactNode;
};

const NAV: { id: PortalView; label: string }[] = [
  { id: "home", label: "Home" },
  { id: "this-week", label: "This Week" },
  { id: "leads", label: "Leads" },
  { id: "credits", label: "My Credits" },
  { id: "settings", label: "Settings" },
];

export function ClientPortalLayout({
  businessName,
  lumaBalance,
  view,
  onNavigate,
  onLogout,
  children,
}: Props) {
  const hour = new Date().getHours();
  const greeting =
    hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";

  return (
    <div className="client-portal-root client-portal-layout">
      <header className="client-portal-topnav">
        <div className="flex items-center gap-3">
          <Logo variant="mark" className="h-9 w-9" />
          <div>
            <p className="font-heading text-lg text-[var(--cp-gold-soft)] m-0">Luminara</p>
            <p className="text-xs text-[var(--cp-text-muted)] m-0">{businessName}</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className="client-portal-luma-chip">◎ {lumaBalance.toLocaleString()} LUMA</span>
          <button
            type="button"
            className="client-portal-btn-ghost text-sm"
            title="Account"
            onClick={() => onNavigate("settings")}
          >
            {businessName.charAt(0).toUpperCase()}
          </button>
          {onLogout && (
            <button type="button" className="client-portal-btn-ghost text-xs" onClick={onLogout}>
              Sign out
            </button>
          )}
        </div>
      </header>

      <div className="client-portal-body">
        <aside className="client-portal-sidebar">
          <nav className="space-y-1">
            {NAV.map((item) => (
              <button
                key={item.id}
                type="button"
                className={`client-portal-nav-btn ${
                  view === item.id ? "client-portal-nav-btn--active" : ""
                }`}
                onClick={() => onNavigate(item.id)}
              >
                {item.label}
              </button>
            ))}
          </nav>

          <div className="mt-8 px-2">
            <p className="text-[10px] uppercase tracking-widest text-[var(--cp-text-muted)] mb-2">
              Your AI Team
            </p>
            <div className="space-y-2">
              {DEMO_TEAM.map((e) => (
                <div
                  key={e.id}
                  className="flex items-center gap-2 text-xs text-[var(--cp-text-muted)]"
                >
                  <span
                    className={`client-portal-team-dot ${e.online ? "" : "client-portal-team-dot--idle"}`}
                  />
                  <span className="text-[var(--cp-text)]">{e.name}</span>
                  <span className="truncate">{e.role}</span>
                </div>
              ))}
            </div>
          </div>
        </aside>

        <main className="client-portal-main">
          {view === "home" && (
            <p className="text-sm text-[var(--cp-text-muted)] mb-4">
              {greeting}, <strong className="text-[var(--cp-text)]">{businessName}</strong>.
              Here&apos;s what your team did recently.
            </p>
          )}
          {children}
        </main>
      </div>
    </div>
  );
}
