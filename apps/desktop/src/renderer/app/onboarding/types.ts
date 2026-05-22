import type { LuminaraBrainTier } from "../../../shared/types";

export type OnboardingStep = 1 | 2 | 3 | 4 | 5 | 6 | 7;

export type BusinessDnaSubStep = "5a" | "5b" | "5c" | "5d";

export type PersistedOnboarding = {
  currentStep: OnboardingStep;
  completedSteps: number[];
  profileId?: string;
  brainTier?: LuminaraBrainTier;
  dnaSubStep?: BusinessDnaSubStep;
  connectorsSkipped?: boolean;
  finished?: boolean;
};

export type BusinessDnaForm = {
  business_name: string;
  website: string;
  industry: string;
  locations_served: string[];
  flagship_offer: string;
  core_services: string[];
  unique_selling_point: string;
  target_industries: string[];
  target_business_size: string;
  target_roles: string[];
  pain_points: string[];
  primary_goal: string;
  monthly_lead_target?: number;
  key_conversion_event: string;
};

export const emptyBusinessDna = (): BusinessDnaForm => ({
  business_name: "",
  website: "",
  industry: "Professional Services",
  locations_served: [],
  flagship_offer: "",
  core_services: [],
  unique_selling_point: "",
  target_industries: [],
  target_business_size: "10-50",
  target_roles: [],
  pain_points: [],
  primary_goal: "Lead Generation",
  key_conversion_event: "Book a free strategy call",
});
