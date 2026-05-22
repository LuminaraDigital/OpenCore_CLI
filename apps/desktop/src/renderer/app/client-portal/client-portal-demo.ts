/** Demo data — Melbourne Allied Health (prospect demos without live backend). */

export const DEMO_PROFILE_ID = "melbourne-allied-health";
export const DEMO_BUSINESS_NAME = "Melbourne Allied Health";
export const DEMO_EMAIL = "demo@melbournealliedhealth.com.au";

export const DEMO_TEAM = [
  { id: "lead-gen-specialist", name: "Alex", role: "Lead research", online: true },
  { id: "sales-coach", name: "Jordan", role: "Sales coach", online: false },
  { id: "seo-specialist", name: "Sam", role: "SEO", online: true },
  { id: "ads-manager", name: "Riley", role: "Google Ads", online: true },
  { id: "analytics-analyst", name: "Casey", role: "Analytics", online: false },
  { id: "content-strategist", name: "Taylor", role: "Content", online: true },
  { id: "marketing-manager", name: "Morgan", role: "Team lead", online: true },
] as const;

export const DEMO_HOME = {
  profile_id: DEMO_PROFILE_ID,
  metrics: {
    leads_researched: 14,
    emails_ready: 5,
    opportunities_found: 8,
    actions_completed: 11,
  },
  active_team: [
    {
      assignee: "seo-specialist",
      display_name: "Sam",
      role: "SEO specialist",
      task_id: "t-seo-1",
      task_title: "Reviewing your Google rankings",
      online: true,
    },
    {
      assignee: "content-strategist",
      display_name: "Taylor",
      role: "Content",
      task_id: "t-email-2",
      task_title: "Drafting outreach for physiotherapy clinics",
      online: true,
    },
  ],
  recent_wins: [
    {
      id: "w1",
      type: "email_send",
      description: "Cold email drafted for Melbourne Dental Centre",
      luma_earned: 30,
      at: new Date(Date.now() - 3600000).toISOString(),
    },
    {
      id: "w2",
      type: "weekly_report",
      description: "Weekly intelligence report ready for review",
      luma_earned: 120,
      at: new Date(Date.now() - 86400000).toISOString(),
    },
    {
      id: "w3",
      type: "ads_change",
      description: "Paused 3 underperforming Google Ads keywords",
      luma_earned: 45,
      at: new Date(Date.now() - 172800000).toISOString(),
    },
  ],
  pending_approvals: 3,
  luma_balance: 1840,
  luma_tier: "gold",
};

export const DEMO_LEADS = [
  {
    id: "lead-1",
    business_name: "Harbour Dental Group",
    industry: "Dental",
    location: "South Melbourne, VIC",
    fit_score: 9,
    status: "drafted",
    email_draft: "Hi Sarah — we help allied health clinics reduce no-shows…",
  },
  {
    id: "lead-2",
    business_name: "Bayside Physio & Wellness",
    industry: "Physiotherapy",
    location: "Brighton, VIC",
    fit_score: 8,
    status: "sent",
    email_draft: null,
  },
  {
    id: "lead-3",
    business_name: "Northside Psychology Clinic",
    industry: "Psychology",
    location: "Carlton, VIC",
    fit_score: 7,
    status: "replied",
    email_draft: null,
  },
  {
    id: "lead-4",
    business_name: "Melbourne Hand Therapy",
    industry: "Allied Health",
    location: "Richmond, VIC",
    fit_score: 9,
    status: "meeting_booked",
    email_draft: null,
  },
];

export const DEMO_WEEK = {
  traffic_summary:
    "Your website had 23% more visitors this week — mainly from Google search after your service pages were refreshed.",
  ads_summary:
    "Your Google Ads saved about $180 this week by pausing 3 keywords that were spending without bookings.",
  actions: [
    {
      id: "a1",
      title: "Approve 4 personalised outreach emails",
      impact: "Up to 4 discovery calls",
      effort: "quick" as const,
    },
    {
      id: "a2",
      title: "Refresh meta titles on your top 5 pages",
      impact: "+12% organic clicks (est.)",
      effort: "quick" as const,
    },
    {
      id: "a3",
      title: "Add FAQ blocks to service pages",
      impact: "Better visibility in AI search",
      effort: "moderate" as const,
    },
  ],
  quick_wins: [
    { id: "q1", title: "Approve today's email drafts", impact: "Send before Tuesday 9am", minutes: 15 },
    { id: "q2", title: "Confirm paused ad keywords", impact: "Keep saving ~$180/mo", minutes: 5 },
  ],
  done: [
    { task_id: "t-done-1", title: "Weekly intelligence report", proof_hash: "a3f2…9c1e" },
    { task_id: "t-done-2", title: "Lead research — 6 clinics", proof_hash: "b8e1…4d2a" },
  ],
};

export const DEMO_LUMA = {
  balance: 1840,
  tier: "gold",
  next_tier: "platinum",
  credits_to_next: 3160,
  next_threshold: 5000,
  quests: [
    {
      key: "complete_dna",
      title: "Complete your Business Profile",
      description: "Help your AI team personalise everything.",
      target: 1,
      reward: 100,
      progress: 1,
      status: "completed",
      category: "quick",
    },
    {
      key: "approve_emails",
      title: "Approve 3 email drafts",
      description: "Review outreach prepared for you.",
      target: 3,
      reward: 150,
      progress: 2,
      status: "active",
      category: "weekly",
    },
    {
      key: "book_meeting",
      title: "Book a meeting from a Luminara lead",
      description: "Turn research into a sales conversation.",
      target: 1,
      reward: 500,
      progress: 1,
      status: "completed",
      category: "big",
    },
  ],
  rewards: [
    {
      key: "priority_support",
      name: "Priority support week",
      description: "Faster human review on approvals.",
      cost: 400,
      icon: "⚡",
      unlocked: true,
      credits_needed: 0,
    },
    {
      key: "strategy_call",
      name: "30-min strategy call",
      description: "Live session with a Luminara strategist.",
      cost: 1200,
      icon: "📞",
      unlocked: true,
      credits_needed: 0,
    },
    {
      key: "founding_badge",
      name: "Founding client badge",
      description: "Permanent recognition on your portal.",
      cost: 2500,
      icon: "★",
      unlocked: false,
      credits_needed: 660,
    },
  ],
  ledger: [
    { id: "l1", action: "Meeting booked — Melbourne Hand Therapy", credits_delta: 500, balance_after: 1840, created_at: "2026-05-18T02:00:00Z" },
    { id: "l2", action: "Weekly report approved", credits_delta: 120, balance_after: 1340, created_at: "2026-05-17T09:00:00Z" },
    { id: "l3", action: "Email draft approved", credits_delta: 30, balance_after: 1220, created_at: "2026-05-16T14:30:00Z" },
  ],
};
