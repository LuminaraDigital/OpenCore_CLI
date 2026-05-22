import type { LuminaraBrainTier } from "../../../shared/types";

export const ONBOARDING_STORAGE_KEY = "luminara_onboarding_v1";
export const TOTAL_STEPS = 7;

export const STEP_TITLES: Record<number, string> = {
  1: "Welcome",
  2: "System check",
  3: "Install",
  4: "Your AI brain",
  5: "Your business",
  6: "Connect tools",
  7: "First win",
};

export type BrainOption = {
  tier: LuminaraBrainTier;
  title: string;
  subtitle: string;
  ramLabel: string;
  modelTag: string;
  default?: boolean;
};

export const BRAIN_OPTIONS: BrainOption[] = [
  {
    tier: "fast",
    title: "Fast",
    subtitle: "Quick responses, lightweight. Best for most everyday tasks.",
    ramLabel: "Works well with 8GB RAM or more",
    modelTag: "luminara-brain-fast",
  },
  {
    tier: "balanced",
    title: "Balanced",
    subtitle: "Smarter analysis, moderate resources. Our recommended choice.",
    ramLabel: "Works best with 12GB RAM or more",
    modelTag: "luminara-brain-balanced",
    default: true,
  },
  {
    tier: "best",
    title: "Best quality",
    subtitle: "Maximum intelligence. Ideal for power users and larger accounts.",
    ramLabel: "Needs 16GB RAM or more for smooth performance",
    modelTag: "luminara-brain-best",
  },
];

export const INDUSTRIES = [
  "Healthcare",
  "Legal",
  "Trades",
  "Hospitality",
  "Professional Services",
  "Retail",
  "Other",
] as const;

export const TARGET_ROLES = [
  "Owner",
  "Marketing Manager",
  "Practice Manager",
  "Operations Manager",
  "Director",
  "Founder",
] as const;

export const ICP_SUGGESTIONS: Record<string, string[]> = {
  Healthcare: [
    "Struggling to fill appointment books consistently",
    "Relying on referrals instead of predictable leads",
    "Website does not rank for local treatment searches",
  ],
  Legal: [
    "High cost per lead from generic ads",
    "Need more qualified consultations, not form spam",
    "Competitors outrank them in Google Maps",
  ],
  Trades: [
    "Seasonal slowdowns with no pipeline between jobs",
    "Paying for leads that never answer the phone",
    "Weak Google Business Profile and few reviews",
  ],
  default: [
    "Inconsistent lead flow month to month",
    "Marketing feels generic and does not convert",
    "No clear picture of what is working in their data",
  ],
};

export const INSTALL_ITEMS = [
  { id: "core", label: "Luminara core components" },
  { id: "ollama", label: "Local AI runtime" },
  { id: "memory", label: "Memory system" },
  { id: "intel", label: "Intelligence tools" },
] as const;
