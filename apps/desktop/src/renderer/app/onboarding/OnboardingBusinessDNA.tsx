import { useState, type ReactNode } from "react";

import { onboardingApi } from "../../lib/api/onboarding-api";
import { ICP_SUGGESTIONS, INDUSTRIES, TARGET_ROLES } from "./constants";
import { GhostLink, PrimaryButton, SecondaryButton } from "./components/ui";
import type { BusinessDnaForm, BusinessDnaSubStep } from "./types";
import type { OnboardingFlowState } from "../../hooks/useOnboardingFlow";

type Props = Pick<
  OnboardingFlowState,
  | "businessDna"
  | "setBusinessDna"
  | "dnaSubStep"
  | "setDnaSubStep"
  | "skipBusinessDna"
  | "setProfileId"
  | "completeStep"
  | "goToStep"
  | "setBusy"
  | "setError"
>;

export function OnboardingBusinessDNA(props: Props) {
  const { businessDna: d, setBusinessDna: setD, dnaSubStep, setDnaSubStep } = props;
  const suggestions = ICP_SUGGESTIONS[d.industry] ?? ICP_SUGGESTIONS.default;

  const nextSub = (): BusinessDnaSubStep | null => {
    const order: BusinessDnaSubStep[] = ["5a", "5b", "5c", "5d"];
    const i = order.indexOf(dnaSubStep);
    return i < order.length - 1 ? order[i + 1] : null;
  };

  const saveAndAdvance = async () => {
    const n = nextSub();
    if (n) {
      setDnaSubStep(n);
      if (n === "5c" && d.pain_points.length === 0) {
        setD((prev) => ({ ...prev, pain_points: [...suggestions] }));
      }
      return;
    }
    props.setBusy(true);
    try {
      const payload = {
        business_name: d.business_name,
        website: d.website,
        industry: d.industry,
        locations_served: d.locations_served,
        flagship_offer: d.flagship_offer,
        core_services: d.core_services.length ? d.core_services : [d.flagship_offer],
        unique_selling_point: d.unique_selling_point,
        target_industries: d.target_industries,
        target_business_size: d.target_business_size,
        target_roles: d.target_roles,
        pain_points: d.pain_points,
        primary_goal: d.primary_goal,
        monthly_lead_target: d.monthly_lead_target,
        key_conversion_event: d.key_conversion_event,
        onboarding_complete: true,
      };
      const res = await onboardingApi.saveBusinessDna(payload);
      props.setProfileId(res.profile_id);
      if (res.profile_id) {
        await onboardingApi.ingestMemory(res.profile_id).catch(() => null);
      }
      await props.completeStep(5);
      props.goToStep(6);
    } catch (err) {
      props.setError(err instanceof Error ? err.message : "Could not save");
    } finally {
      props.setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display text-2xl text-white">
          Tell Luminara about your business
        </h2>
        <p className="mt-2 font-body text-sm text-luminara-muted">
          The more you share, the smarter Luminara gets. Everything stays
          private on your computer.
        </p>
      </div>

      {dnaSubStep === "5a" && (
        <div className="space-y-4 animate-slide-up">
          <Field label="Business name">
            <input
              className="input"
              value={d.business_name}
              onChange={(e) => setD({ ...d, business_name: e.target.value })}
              placeholder="Acme Plumbing"
            />
          </Field>
          <Field label="Website">
            <input
              className="input"
              value={d.website}
              onChange={(e) => setD({ ...d, website: e.target.value })}
              placeholder="https://yoursite.com.au"
            />
          </Field>
          <Field label="Industry">
            <select
              className="input"
              value={d.industry}
              onChange={(e) => setD({ ...d, industry: e.target.value })}
            >
              {INDUSTRIES.map((ind) => (
                <option key={ind} value={ind}>
                  {ind}
                </option>
              ))}
            </select>
          </Field>
          <TagInput
            label="Locations you serve"
            tags={d.locations_served}
            onChange={(tags) => setD({ ...d, locations_served: tags })}
            placeholder="e.g. Sydney, Melbourne"
          />
        </div>
      )}

      {dnaSubStep === "5b" && (
        <div className="space-y-4 animate-slide-up">
          <Field label="Your main service">
            <input
              className="input"
              value={d.core_services[0] ?? ""}
              onChange={(e) => setD({ ...d, core_services: [e.target.value] })}
              placeholder="Google Ads management"
            />
          </Field>
          <Field label="Your flagship offer">
            <input
              className="input"
              value={d.flagship_offer}
              onChange={(e) => setD({ ...d, flagship_offer: e.target.value })}
              placeholder="$1,500/month Google Ads + reporting"
            />
          </Field>
          <Field label="What makes you different">
            <textarea
              className="input min-h-[100px]"
              maxLength={200}
              value={d.unique_selling_point}
              onChange={(e) =>
                setD({ ...d, unique_selling_point: e.target.value })
              }
            />
            <span className="text-xs text-luminara-muted">
              {d.unique_selling_point.length}/200
            </span>
          </Field>
        </div>
      )}

      {dnaSubStep === "5c" && (
        <div className="space-y-4 animate-slide-up">
          <TagInput
            label="Target industries"
            tags={d.target_industries}
            onChange={(tags) => setD({ ...d, target_industries: tags })}
          />
          <Field label="Typical business size (employees)">
            <input
              type="range"
              min={0}
              max={3}
              value={["1-10", "10-50", "50-200", "200+"].indexOf(
                d.target_business_size
              )}
              onChange={(e) => {
                const sizes = ["1-10", "10-50", "50-200", "200+"];
                setD({
                  ...d,
                  target_business_size: sizes[Number(e.target.value)] ?? "10-50",
                });
              }}
              className="w-full accent-luminara-gold"
            />
            <p className="font-body text-sm text-luminara-gold">
              {d.target_business_size} employees
            </p>
          </Field>
          <TagInput
            label="Target roles"
            tags={d.target_roles}
            onChange={(tags) => setD({ ...d, target_roles: tags })}
            suggestions={[...TARGET_ROLES]}
          />
          <Field label="Why they need you">
            <textarea
              className="input min-h-[120px]"
              value={d.pain_points.join("\n")}
              onChange={(e) =>
                setD({
                  ...d,
                  pain_points: e.target.value
                    .split("\n")
                    .map((s) => s.trim())
                    .filter(Boolean),
                })
              }
            />
          </Field>
        </div>
      )}

      {dnaSubStep === "5d" && (
        <div className="space-y-4 animate-slide-up">
          <Field label="Primary goal">
            <div className="space-y-2">
              {[
                ["Lead Generation", "Get more leads"],
                ["Revenue Growth", "Increase revenue"],
                ["Brand Awareness", "Build brand"],
                ["Market Expansion", "Expand market"],
              ].map(([value, label]) => (
                <label
                  key={value}
                  className="flex cursor-pointer items-center gap-2 rounded-lg border border-luminara-border px-3 py-2"
                >
                  <input
                    type="radio"
                    name="goal"
                    checked={d.primary_goal === value}
                    onChange={() => setD({ ...d, primary_goal: value })}
                    className="accent-luminara-gold"
                  />
                  <span className="font-body text-sm">{label}</span>
                </label>
              ))}
            </div>
          </Field>
          <Field label="Monthly lead target (optional)">
            <input
              type="number"
              className="input"
              min={0}
              value={d.monthly_lead_target ?? ""}
              onChange={(e) =>
                setD({
                  ...d,
                  monthly_lead_target: e.target.value
                    ? Number(e.target.value)
                    : undefined,
                })
              }
            />
          </Field>
          <Field label="Key action you want clients to take">
            <input
              className="input"
              value={d.key_conversion_event}
              onChange={(e) =>
                setD({ ...d, key_conversion_event: e.target.value })
              }
            />
          </Field>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
        <GhostLink onClick={() => void props.skipBusinessDna()}>
          Skip for now
        </GhostLink>
        <div className="flex gap-2">
          {dnaSubStep !== "5a" && (
            <SecondaryButton
              onClick={() => {
                const order = ["5a", "5b", "5c", "5d"] as const;
                const i = order.indexOf(dnaSubStep);
                if (i > 0) setDnaSubStep(order[i - 1]);
              }}
            >
              Previous
            </SecondaryButton>
          )}
          <PrimaryButton onClick={() => void saveAndAdvance()}>
            {dnaSubStep === "5d" ? "Save & continue" : "Next"}
          </PrimaryButton>
        </div>
      </div>
    </div>
  );
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1.5 block font-body text-xs uppercase tracking-wide text-luminara-muted">
        {label}
      </span>
      {children}
    </label>
  );
}

function TagInput({
  label,
  tags,
  onChange,
  placeholder,
  suggestions = [],
}: {
  label: string;
  tags: string[];
  onChange: (tags: string[]) => void;
  placeholder?: string;
  suggestions?: readonly string[];
}) {
  const [draft, setDraft] = useState("");
  const add = (value: string) => {
    const v = value.trim();
    if (v && !tags.includes(v)) onChange([...tags, v]);
    setDraft("");
  };
  return (
    <Field label={label}>
      <div className="flex flex-wrap gap-2">
        {tags.map((t) => (
          <span
            key={t}
            className="inline-flex items-center gap-1 rounded-full border border-luminara-gold/40 bg-luminara-gold/10 px-2 py-1 font-body text-xs"
          >
            {t}
            <button
              type="button"
              className="text-luminara-muted hover:text-white"
              onClick={() => onChange(tags.filter((x) => x !== t))}
            >
              ×
            </button>
          </span>
        ))}
      </div>
      <input
        className="input mt-2"
        value={draft}
        placeholder={placeholder}
        onChange={(e) => setDraft(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter") {
            e.preventDefault();
            add(draft);
          }
        }}
      />
      {suggestions.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1">
          {suggestions.map((s) => (
            <button
              key={s}
              type="button"
              className="rounded border border-luminara-border px-2 py-0.5 font-body text-xs text-luminara-muted hover:border-luminara-gold"
              onClick={() => add(s)}
            >
              + {s}
            </button>
          ))}
        </div>
      )}
    </Field>
  );
}
