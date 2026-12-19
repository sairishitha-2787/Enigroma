export type Segment = 'SMB' | 'Mid-market' | 'Enterprise'

export type EventType =
  | 'pushback'
  | 'increase_held'
  | 'exception_granted'
  | 'trade_agreed'
  | 'increase_accepted'
  | 'account_lost'

export type DecisionAction = 'hold' | 'trade' | 'exception'

export type TradeOffer =
  | 'none'
  | 'longer term'
  | 'prepayment'
  | 'bundled service'
  | 'phased increase'

export type PushbackReason =
  | 'threatened_to_leave'
  | 'budget_cannot_absorb'
  | 'evaluating_competitors'
  | 'asked_for_value_evidence'

export type ApprovalStatus = 'pending' | 'approved' | 'rejected'
export type AuditActor = 'baseline_policy' | 'memory_agent' | 'manager' | 'system'
export type AuditAction =
  | 'proposed'
  | 'approval_requested'
  | 'approved'
  | 'rejected'
  | 'executed'

/** Strictly mirrors Account.public_dict() — never includes hidden planted_behavior. */
export interface AccountPublic {
  account_id: string
  segment: Segment
  annual_spend: number
  starting_discount_pct: number
  tenure_years: number
  contract_end_date: string
  support_tickets_12m: number
}

export interface NegotiationEvent {
  event_id: string
  wave: number
  date: string
  account_id: string
  event_type: EventType
  announced_increase_pct: number
  policy: string
  reason: PushbackReason | null
  exception_pct: number
  trade_offer: TradeOffer
  final_increase_pct: number | null
  expiry_date: string | null
  days_to_respond: number | null
  retain_text: string
}

/** Fixed Decision JSON contract from docs/CONTRACTS.md & src/contracts.py */
export interface Decision {
  account_id: string
  action: DecisionAction
  increase_pct_offered: number
  exception_pct: number
  expiry_date: string | null
  trade_offer: TradeOffer
  rationale: string
  recalled_memories: string[]
  draft_message: string
  needs_approval: boolean
}

export interface WaveMetrics {
  policy: string
  wave: number
  accounts: number
  realization_rate: number
  exception_rate: number
  avg_exception_pct: number
  trade_rate: number
  accounts_lost: number
  revenue_before: number
  revenue_retained: number
  revenue_retained_pct: number
  increase_intended: number
  increase_collected: number
}

export interface RunMetrics {
  seed: number
  policy: string
  announced_increase_pct: number
  waves: WaveMetrics[]
  learning_curve: number[]
  mock?: boolean
  note?: string
}

export interface ApprovalRecord {
  approval_id: string
  decision_ref: string
  account_id: string
  wave: number
  decision: Decision
  status: ApprovalStatus
  requested_at: string
  approver: string | null
  decided_at: string | null
  comment: string
}

export interface AuditLogEntry {
  entry_id: string
  timestamp: string
  actor: AuditActor
  action: AuditAction
  account_id: string
  wave: number
  decision_ref: string
  increase_pct: number
  exception_pct: number
  approval_id: string | null
  note: string
}

export interface ConcessionEntry {
  concession_id: string
  decision_ref: string
  account_id: string
  wave: number
  kind: 'exception' | 'trade'
  size_pct: number
  trade_offer: TradeOffer
  increase_pct_offered: number
  reason: string
  granted_at: string
  expiry_date: string
  approval_id: string | null
  outcome: 'open' | 'accepted' | 'account_lost' | 'expired' | 'renewed' | 'withdrawn'
  outcome_at: string | null
  note: string
}

/** UI-enriched public view model (derived strictly from public account fields & events) */
export type ObservedBehaviour =
  | 'Quiet Renewal'
  | 'Concession Seeker'
  | 'Value Inquiry'
  | 'Firm-Hold Tested'
  | 'Churned'

export interface AccountSummary extends AccountPublic {
  account_name: string
  observed_behaviour: ObservedBehaviour
  status: 'Active' | 'Lost'
  pushbacks_count: number
  exceptions_count: number
  holds_count: number
  avg_days_to_respond: number | null
  has_wave3_proposal: boolean
  wave3_action: DecisionAction | null
  total_memories: number
}

export interface NegotiationProfile {
  price_sensitivity: 'Low' | 'Moderate' | 'High'
  price_sensitivity_score: number
  discount_tolerance: string
  contract_flexibility: 'Standard' | 'Flexible' | 'Rigid'
  exception_history: string
  preferred_trade_offs: string[]
  summary_note: string
}

export interface RetrievedMemoryItem {
  event_id: string
  wave: number
  date: string
  event_type: EventType
  text: string
  relevance_score: number
  confidence: 'High' | 'Medium' | 'Contextual'
  reason_tag: string
}

export type AppPage =
  | 'landing'
  | 'overview'
  | 'accounts'
  | 'memory'
  | 'proposals'
  | 'approvals'
  | 'results'

export const DASHBOARD_PAGES: {
  id: Exclude<AppPage, 'landing'>
  index: string
  title: string
  subtitle: string
  description: string
}[] = [
  {
    id: 'overview',
    index: '01',
    title: 'Overview',
    subtitle: 'System pulse',
    description: 'Portfolio metrics, baseline versus memory comparison, and recent agent activity.',
  },
  {
    id: 'accounts',
    index: '02',
    title: 'Accounts',
    subtitle: '60 synthetic profiles',
    description: 'Searchable ledger of customer renewals, discounts, and observed history.',
  },
  {
    id: 'memory',
    index: '03',
    title: 'Account Memory',
    subtitle: 'Evidence timeline',
    description: 'Interactive negotiation history linking past refusals and concessions to present calls.',
  },
  {
    id: 'proposals',
    index: '04',
    title: 'Proposals',
    subtitle: 'Wave 3 decisions',
    description: 'AI-structured hold, trade, and exception recommendations with cited evidence.',
  },
  {
    id: 'approvals',
    index: '05',
    title: 'Approvals & Audit',
    subtitle: 'Governance control',
    description: 'Manager queue above 2.0 points, immutable audit trail, and concession ledger.',
  },
  {
    id: 'results',
    index: '06',
    title: 'Results',
    subtitle: 'Three-wave impact',
    description: 'Realization rate progression, exception rate, retention, and experiment summary.',
  },
]
