import type { FC } from "react";

import { Logo } from "../branding/Logo";
import {
  IconBarChart,
  IconCheckCircle,
  IconGear,
  IconHome,
  IconPlug,
  IconTarget,
} from "../ui/Icons";

export type AppView =
  | "dashboard"
  | "kanban"
  | "qa"
  | "provenance"
  | "exchange"
  | "leads"
  | "approvals"
  | "reports"
  | "connectors"
  | "settings";

type NavItem = {
  id: AppView;
  label: string;
  icon: FC<{ className?: string }>;
  badge?: number;
  badgeGold?: boolean;
};

type Props = {
  active: AppView;
  onNavigate: (view: AppView) => void;
  pendingLeads?: number;
  pendingApprovals?: number;
  connectorsOk?: boolean;
  profileId: string;
  onProfileChange?: (id: string) => void;
  version?: string;
  collapsed?: boolean;
  onToggleCollapsed?: () => void;
};

function NavButton({
  item,
  isActive,
  onNavigate,
  connectorsOk,
  collapsed,
}: {
  item: NavItem;
  isActive: boolean;
  onNavigate: (view: AppView) => void;
  connectorsOk: boolean;
  collapsed: boolean;
}) {
  const Icon = item.icon;
  return (
    <button
      type="button"
      onClick={() => onNavigate(item.id)}
      title={collapsed ? item.label : undefined}
      className={`flex w-full items-center rounded-lg text-left text-sm transition-colors ${
        collapsed ? "justify-center px-2 py-2.5" : "gap-3 px-3 py-2.5"
      } ${
        isActive
          ? "bg-[var(--bg-hover)] text-[var(--text-primary)]"
          : "text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
      }`}
    >
      <Icon className={`h-5 w-5 shrink-0 ${isActive ? "text-[var(--gold)]" : ""}`} />
      {!collapsed && <span className="flex-1 font-body">{item.label}</span>}
      {!collapsed && item.id === "connectors" && (
        <span
          className={`h-2 w-2 rounded-full ${connectorsOk ? "bg-[var(--success)]" : "bg-[var(--text-muted)]"}`}
          title={connectorsOk ? "Connected" : "Needs attention"}
        />
      )}
      {!collapsed && item.badge != null && item.badge > 0 && (
        <span className={item.badgeGold ? "badge-gold" : "badge-gold opacity-80"}>
          {item.badge}
        </span>
      )}
      {collapsed && item.badge != null && item.badge > 0 && (
        <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-[var(--gold)] px-1 text-[10px] font-bold text-black">
          {item.badge > 9 ? "9+" : item.badge}
        </span>
      )}
    </button>
  );
}

export function Sidebar({
  active,
  onNavigate,
  pendingLeads = 0,
  pendingApprovals = 0,
  connectorsOk = true,
  profileId,
  onProfileChange,
  version = "1.0.0",
  collapsed = false,
  onToggleCollapsed,
}: Props) {
  const primary: NavItem[] = [
    { id: "dashboard", label: "Chat", icon: IconHome },
    {
      id: "leads",
      label: "Leads",
      icon: IconTarget,
      badge: pendingLeads || undefined,
    },
    {
      id: "approvals",
      label: "Approvals",
      icon: IconCheckCircle,
      badge: pendingApprovals || undefined,
      badgeGold: true,
    },
    { id: "reports", label: "Reports", icon: IconBarChart },
    { id: "kanban", label: "Kanban", icon: IconBarChart },
    { id: "connectors", label: "Connectors", icon: IconPlug },
    { id: "settings", label: "Settings", icon: IconGear },
  ];

  const advanced: NavItem[] = [
    { id: "qa", label: "QA Audit", icon: IconCheckCircle },
    { id: "provenance", label: "Provenance", icon: IconPlug },
    { id: "exchange", label: "Exchange", icon: IconBarChart },
  ];

  const employees = [
    { name: "Aria", online: true },
    { name: "Max", online: true },
    { name: "Nova", online: false },
  ];

  return (
    <aside
      className={`sidebar-shell flex h-full shrink-0 flex-col border-r border-[var(--border)] bg-[var(--bg-secondary)] transition-[width] duration-200 ${
        collapsed ? "sidebar-shell--collapsed" : ""
      }`}
    >
      <div className={`flex items-center ${collapsed ? "justify-center px-2 py-4" : "justify-between px-4 py-5"}`}>
        <div className={`flex items-center ${collapsed ? "" : "gap-2"}`}>
          <Logo className="h-9 w-9 shrink-0" />
          {!collapsed && (
            <span className="font-heading text-xl tracking-wide text-[var(--gold)]">
              Luminara
            </span>
          )}
        </div>
        {onToggleCollapsed && (
          <button
            type="button"
            className={`rounded-md border border-[var(--border)] px-2 py-1 text-xs text-[var(--text-muted)] hover:border-[var(--gold-dim)] hover:text-[var(--gold)] ${
              collapsed ? "mt-2 w-full" : ""
            }`}
            onClick={onToggleCollapsed}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? "»" : "«"}
          </button>
        )}
      </div>

      <nav className={`flex-1 space-y-0.5 ${collapsed ? "px-1" : "px-2"}`}>
        {!collapsed && <p className="sidebar-section-label">Workspace</p>}
        {primary.map((item) => (
          <div key={item.id} className="relative">
            <NavButton
              item={item}
              isActive={active === item.id}
              onNavigate={onNavigate}
              connectorsOk={connectorsOk}
              collapsed={collapsed}
            />
          </div>
        ))}

        {!collapsed && <p className="sidebar-section-label mt-4">Advanced</p>}
        {advanced.map((item) => (
          <div key={item.id} className="relative">
            <NavButton
              item={item}
              isActive={active === item.id}
              onNavigate={onNavigate}
              connectorsOk={connectorsOk}
              collapsed={collapsed}
            />
          </div>
        ))}
      </nav>

      <div className={`space-y-4 border-t border-[var(--border)] ${collapsed ? "px-2 py-3" : "px-4 py-4"}`}>
        {!collapsed && (
          <>
            <div>
              <p className="mb-2 text-[10px] uppercase tracking-widest text-[var(--text-muted)]">
                Team
              </p>
              <div className="flex flex-wrap gap-2">
                {employees.map((e) => (
                  <span
                    key={e.name}
                    title={`${e.name} — ${e.online ? "active" : "idle"}`}
                    className="inline-flex items-center gap-1 rounded-md bg-[var(--bg-card)] px-2 py-1 text-xs text-[var(--text-secondary)]"
                  >
                    <span
                      className={`h-1.5 w-1.5 rounded-full ${e.online ? "bg-[var(--success)]" : "bg-[var(--text-muted)]"}`}
                    />
                    {e.name}
                  </span>
                ))}
              </div>
            </div>

            <label className="block">
              <span className="text-[10px] uppercase tracking-widest text-[var(--text-muted)]">
                Profile
              </span>
              <select
                className="mt-1 w-full rounded-lg border border-[var(--border)] bg-[var(--bg-card)] px-2 py-1.5 font-body text-xs text-[var(--text-primary)]"
                value={profileId}
                onChange={(e) => onProfileChange?.(e.target.value)}
              >
                <option value={profileId}>{profileId}</option>
                <option value="default">default</option>
              </select>
            </label>

            <p className="text-center text-[10px] text-[var(--text-muted)]">v{version}</p>
          </>
        )}
        {collapsed && (
          <p className="text-center text-[10px] text-[var(--text-muted)]" title={`v${version}`}>
            v{version.split(".")[0]}
          </p>
        )}
      </div>
    </aside>
  );
}
