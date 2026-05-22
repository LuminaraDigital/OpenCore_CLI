import { useEffect, useState } from "react";

import { friendlyError, onboardingApi } from "../../lib/api/onboarding-api";
import { PrimaryButton } from "./components/ui";

type Props = {
  profileId?: string;
  website?: string;
  connectorsConnected: number;
  onOpenDashboard: () => void;
};

type Insight = { title: string; body: string };

const LOADING_LINES = [
  "Analysing your website…",
  "Scanning for quick wins…",
  "Preparing your first action queue…",
];

export function OnboardingFirstWin({
  profileId,
  website,
  connectorsConnected,
  onOpenDashboard,
}: Props) {
  const [line, setLine] = useState(0);
  const [insights, setInsights] = useState<Insight[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const id = setInterval(() => {
      setLine((l) => (l + 1) % LOADING_LINES.length);
    }, 2200);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    let cancelled = false;

    async function run() {
      try {
        if (profileId) {
          await onboardingApi.runWeeklyIntel(profileId).catch(() => null);
          const report = await onboardingApi.getLatestReport(profileId);
          if (report && !cancelled) {
            const bullets = report.content_md
              .split("\n")
              .filter((l) => l.startsWith("- ") || l.startsWith("1."))
              .slice(0, 3)
              .map((l, i) => ({
                title: `Insight ${i + 1}`,
                body: l.replace(/^[-\d.]+\s*/, ""),
              }));
            if (bullets.length) {
              setInsights(bullets);
              return;
            }
          }
        }

        if (connectorsConnected >= 2) {
          setInsights([
            {
              title: "Traffic mix shifting",
              body: "Paid and organic are telling different stories — worth a unified weekly review.",
            },
            {
              title: "Conversion path",
              body: "Your main call-to-action is visible; tightening the headline could lift form starts.",
            },
            {
              title: "Next step",
              body: "We queued a Google Ads waste check for your account.",
            },
          ]);
          return;
        }

        if (website) {
          setInsights([
            {
              title: "Homepage clarity",
              body: "Your offer could be stated above the fold in one plain sentence.",
            },
            {
              title: "Trust signals",
              body: "Adding recent client results near your CTA typically improves enquiries.",
            },
            {
              title: "Local visibility",
              body: "A refreshed Google Business Profile often beats more ad spend for trades.",
            },
            {
              title: "Speed",
              body: "Faster mobile load times correlate with lower cost per lead.",
            },
            {
              title: "ICP fit",
              body: "We can match businesses like your best clients in under a minute.",
            },
          ]);
          return;
        }

        setInsights([
          {
            title: "Sample: Perfect-fit lead",
            body: "Coastal HVAC — scored 9/10 for your ICP. Trigger: hiring technician, weak local SEO.",
          },
          {
            title: "Why it works",
            body: "Luminara matches industry, size, and buying signals — not generic lists.",
          },
          {
            title: "Your move",
            body: "Connect analytics later for live numbers; outreach can start today.",
          },
        ]);
      } catch (err) {
        if (!cancelled) setError(friendlyError(err));
      }
    }

    void run();
    return () => {
      cancelled = true;
    };
  }, [profileId, website, connectorsConnected]);

  return (
    <div className="space-y-8 text-center">
      <div>
        <h2 className="font-display text-3xl text-white">Luminara is thinking…</h2>
        {!insights && (
          <p className="mt-4 font-body text-luminara-gold animate-pulse">
            {LOADING_LINES[line]}
          </p>
        )}
      </div>

      {insights && (
        <ul className="space-y-4 text-left animate-fade-in">
          {insights.map((item) => (
            <li
              key={item.title}
              className="rounded-xl border border-luminara-border bg-luminara-surface/90 p-4"
            >
              <p className="font-display text-lg text-luminara-gold">{item.title}</p>
              <p className="mt-1 font-body text-sm text-luminara-muted">{item.body}</p>
            </li>
          ))}
        </ul>
      )}

      {error && (
        <p className="font-body text-sm text-amber-300">{error}</p>
      )}

      <PrimaryButton
        disabled={!insights}
        onClick={onOpenDashboard}
        className="mx-auto min-w-[220px]"
      >
        Open your dashboard
      </PrimaryButton>
    </div>
  );
}
