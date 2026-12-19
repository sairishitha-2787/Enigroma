import accountsRaw from './mock/accounts.json'
import eventsRaw from './mock/events.json'
// Saved wave 3 evaluation (scripts/run_eval.py), the same file the Streamlit app reads.
import evalRaw from '../../../data/eval_wave3.json'

import type {
  AccountPublic,
  AccountSummary,
  ApprovalRecord,
  AuditLogEntry,
  ConcessionEntry,
  Decision,
  NegotiationEvent,
  NegotiationProfile,
  ObservedBehaviour,
  RetrievedMemoryItem,
  RunMetrics,
} from '../types/contracts'

export const APPROVAL_LIMIT_PTS = 2.0
export const ANNOUNCED_INCREASE_PCT = 8.0
export const DATASET_SEED = accountsRaw.seed

/**
 * Deterministic, tastefully-named synthetic company aliases keyed by Account ID.
 * Explicitly synthetic — no real customer names are used or implied.
 */
const SYNTHETIC_COMPANY_NAMES: Record<string, string> = {
  A001: 'Alder & Co.',
  A002: 'Bramwell Systems',
  A003: 'Calder Works',
  A004: 'Davenport Holdings',
  A005: 'Ellison Freight',
  A006: 'Fairview Partners',
  A007: 'Garrick Analytics',
  A008: 'Harlow Manufacturing',
  A009: 'Iveson Logistics',
  A010: 'Kestrel Digital',
  A011: 'Langley Biotech',
  A012: 'Marlowe Industries',
  A013: 'Northbridge Health',
  A014: 'Oakley Ventures',
  A015: 'Pemberton Supply',
  A016: 'Quarryside Media',
  A017: 'Redwood Materials',
  A018: 'Stanhope Advisory',
  A019: 'Thornhill Energy',
  A020: 'Upland Instruments',
  A021: 'Vanguard Textiles',
  A022: 'Waverly Solutions',
  A023: 'Yarmouth Marine',
  A024: 'Zeller Precision',
  A025: 'Ashford Retail',
  A026: 'Belmont Labs',
  A027: 'Corwin Software',
  A028: 'Dunmore Group',
  A029: 'Everett Packaging',
  A030: 'Fletcher Optics',
  A031: 'Greystone Foods',
  A032: 'Halstead Security',
  A033: 'Ingram Photonics',
  A034: 'Jarrow Engineering',
  A035: 'Kensington Care',
  A036: 'Linden Commerce',
  A037: 'Marrow Mobility',
  A038: 'Newcomb Plastics',
  A039: 'Orchard Networks',
  A040: 'Prescott Aviation',
  A041: 'Radcliffe Metals',
  A042: 'Saffron Robotics',
  A043: 'Tamarack Timber',
  A044: 'Underwood Legal',
  A045: 'Verona Medical',
  A046: 'Whitaker Cloud',
  A047: 'Alcott Publishing',
  A048: 'Bexley Components',
  A049: 'Carlisle Chemicals',
  A050: 'Dalton Marine',
  A051: 'Exeter Hydraulics',
  A052: 'Fenwick Services',
  A053: 'Grantham Telecom',
  A054: 'Henley Agriculture',
  A055: 'Ipswich Acoustics',
  A056: 'Keller Automation',
  A057: 'Larkspur Studios',
  A058: 'Mercer Architecture',
  A059: 'Norwich Climate',
  A060: 'Osborne Transit',
}

export function getSyntheticAccountName(accountId: string): string {
  return SYNTHETIC_COMPANY_NAMES[accountId] ?? `Account ${accountId}`
}

/** Guard: never let hidden planted_behavior enter the UI layer. */
function assertNoHiddenBehavior(accounts: unknown[]): asserts accounts is AccountPublic[] {
  for (const item of accounts) {
    if (item && typeof item === 'object' && 'planted_behavior' in item) {
      throw new Error('Security boundary violation: planted_behavior must never enter the UI.')
    }
  }
}

const rawAccounts = accountsRaw.accounts as unknown[]
assertNoHiddenBehavior(rawAccounts)

export const ACCOUNTS: AccountPublic[] = rawAccounts
export const EVENTS: NegotiationEvent[] = eventsRaw.events as NegotiationEvent[]
export const INITIAL_DECISIONS = evalRaw.memory_agent_decisions as Decision[]

/** Proposals above the approval limit wait for a manager; nothing is pre-approved. */
export const INITIAL_APPROVALS: ApprovalRecord[] = INITIAL_DECISIONS.filter((d) => d.needs_approval).map((d) => ({
  approval_id: `APR-W3-${d.account_id}`,
  decision_ref: `W3-${d.account_id}`,
  account_id: d.account_id,
  wave: 3,
  decision: d,
  status: 'pending',
  requested_at: evalRaw.generated_at,
  approver: null,
  decided_at: null,
  comment: '',
}))

/** Same steps as ApprovalService.propose: log, then execute anything within the limit. */
function buildAuditLog(decisions: Decision[]): AuditLogEntry[] {
  const entries: AuditLogEntry[] = []
  for (const d of decisions) {
    const approvalId = d.exception_pct > 0 ? `APR-W3-${d.account_id}` : null
    const add = (actor: string, action: string, note: string, approval: string | null = null) =>
      entries.push({
        entry_id: `LOG-${String(entries.length + 1).padStart(6, '0')}`,
        timestamp: evalRaw.generated_at,
        actor,
        action,
        account_id: d.account_id,
        wave: 3,
        decision_ref: `W3-${d.account_id}`,
        increase_pct: d.increase_pct_offered,
        exception_pct: d.exception_pct,
        approval_id: approval,
        note,
      } as AuditLogEntry)
    add('memory_agent', 'proposed', d.action)
    if (d.needs_approval) {
      add('system', 'approval_requested', `exception above ${APPROVAL_LIMIT_PTS.toFixed(1)} points`, approvalId)
      continue
    }
    if (approvalId) {
      add('system', 'approval_requested', 'within approval limit', approvalId)
      add('system', 'approved', 'within approval limit', approvalId)
    }
    add('system', 'executed', d.action, approvalId)
  }
  return entries
}

export const INITIAL_AUDIT_LOG: AuditLogEntry[] = buildAuditLog(INITIAL_DECISIONS)

export const BASELINE_METRICS = evalRaw.baseline as RunMetrics
export const MEMORY_METRICS = evalRaw.memory_agent as RunMetrics

/** Derive observable negotiation behaviour strictly from public Wave 1–2 events. */
export function deriveObservedBehaviour(events: NegotiationEvent[]): ObservedBehaviour {
  if (events.some((e) => e.event_type === 'account_lost')) {
    return 'Churned'
  }
  const pushbacks = events.filter((e) => e.event_type === 'pushback')
  if (pushbacks.length === 0) {
    return 'Quiet Renewal'
  }
  const holds = events.filter((e) => e.event_type === 'increase_held')
  const valueReasons = pushbacks.filter((e) => e.reason === 'asked_for_value_evidence')
  const exceptions = events.filter((e) => e.event_type === 'exception_granted')

  if (holds.length > 0 && events.some((e) => e.event_type === 'increase_accepted')) {
    return 'Firm-Hold Tested'
  }
  if (valueReasons.length >= Math.max(1, Math.ceil(pushbacks.length / 2))) {
    return 'Value Inquiry'
  }
  if (exceptions.length > 0) {
    return 'Concession Seeker'
  }
  return 'Quiet Renewal'
}

export function buildAccountSummaries(
  accounts: AccountPublic[],
  events: NegotiationEvent[],
  decisions: Decision[]
): AccountSummary[] {
  const decisionMap = new Map(decisions.map((d) => [d.account_id, d]))
  return accounts.map((acc) => {
    const mine = events.filter((e) => e.account_id === acc.account_id)
    const lost = mine.some((e) => e.event_type === 'account_lost')
    const days = mine
      .map((e) => e.days_to_respond)
      .filter((d): d is number => typeof d === 'number')
    const decision = decisionMap.get(acc.account_id)
    return {
      ...acc,
      account_name: getSyntheticAccountName(acc.account_id),
      observed_behaviour: deriveObservedBehaviour(mine),
      status: lost ? 'Lost' : 'Active',
      pushbacks_count: mine.filter((e) => e.event_type === 'pushback').length,
      exceptions_count: mine.filter((e) => e.event_type === 'exception_granted').length,
      holds_count: mine.filter((e) => e.event_type === 'increase_held').length,
      avg_days_to_respond:
        days.length > 0 ? Math.round((days.reduce((a, b) => a + b, 0) / days.length) * 10) / 10 : null,
      has_wave3_proposal: Boolean(decision),
      wave3_action: decision ? decision.action : null,
      total_memories: mine.length,
    }
  })
}

export function getAccountEvents(accountId: string, events: NegotiationEvent[] = EVENTS): NegotiationEvent[] {
  return events
    .filter((e) => e.account_id === accountId)
    .sort((a, b) => (a.wave !== b.wave ? a.wave - b.wave : a.event_id.localeCompare(b.event_id)))
}

export function deriveNegotiationProfile(
  account: AccountPublic,
  events: NegotiationEvent[]
): NegotiationProfile {
  const pushbacks = events.filter((e) => e.event_type === 'pushback')
  const exceptions = events.filter((e) => e.event_type === 'exception_granted')
  const holds = events.filter((e) => e.event_type === 'increase_held')
  const lost = events.some((e) => e.event_type === 'account_lost')
  const accepted = events.filter((e) => e.event_type === 'increase_accepted')
  const askedValue = pushbacks.some((e) => e.reason === 'asked_for_value_evidence')
  const budgetConstraint = pushbacks.some((e) => e.reason === 'budget_cannot_absorb')
  const maxAcceptedIncrease =
    accepted.length > 0
      ? Math.max(...accepted.map((a) => a.final_increase_pct ?? 0))
      : null

  let score = 22
  score += pushbacks.length * 16
  score += exceptions.length * 11
  score += budgetConstraint ? 14 : 0
  score += lost ? 22 : 0
  score -= holds.length > 0 && !lost ? 18 : 0
  score = Math.max(12, Math.min(96, score))

  const price_sensitivity: NegotiationProfile['price_sensitivity'] =
    score >= 66 ? 'High' : score >= 40 ? 'Moderate' : 'Low'

  const avgDiscountNote =
    account.starting_discount_pct >= 14
      ? `Elevated baseline discount (${account.starting_discount_pct.toFixed(1)}%)`
      : account.starting_discount_pct >= 7
      ? `Mid-band baseline discount (${account.starting_discount_pct.toFixed(1)}%)`
      : `Low baseline discount (${account.starting_discount_pct.toFixed(1)}%)`

  const discount_tolerance =
    maxAcceptedIncrease !== null
      ? `Accepted up to ${maxAcceptedIncrease.toFixed(1)}% increase; ${avgDiscountNote.toLowerCase()}.`
      : lost
      ? `Churned under prior increase terms; ${avgDiscountNote.toLowerCase()}.`
      : `No accepted wave record yet; ${avgDiscountNote.toLowerCase()}.`

  const contract_flexibility: NegotiationProfile['contract_flexibility'] =
    lost
      ? 'Rigid'
      : askedValue || holds.length > 0
      ? 'Flexible'
      : account.tenure_years >= 6
      ? 'Flexible'
      : 'Standard'

  const exception_history =
    exceptions.length > 0
      ? `${exceptions.length} prior exception${exceptions.length > 1 ? 's' : ''} granted (${exceptions
          .map((e) => `${e.exception_pct.toFixed(1)} pts in W${e.wave}`)
          .join(', ')}).`
      : holds.length > 0
      ? `No exceptions granted; held full increase ${holds.length} time${holds.length > 1 ? 's' : ''}.`
      : 'No prior price exceptions recorded.'

  const preferred_trade_offs: string[] = []
  if (askedValue) preferred_trade_offs.push('Bundled service')
  if (budgetConstraint) preferred_trade_offs.push('Phased increase')
  if (account.tenure_years >= 5) preferred_trade_offs.push('Longer term')
  if (preferred_trade_offs.length === 0) preferred_trade_offs.push('Direct renewal confirmation')

  const summary_note = lost
    ? 'Historical evidence shows prior refusal coincided with churn. Retain only as a cautionary benchmark.'
    : holds.length > 0 && !lost
    ? 'Account remained active after a prior full-increase hold — strong evidence against unnecessary discounting.'
    : askedValue
    ? 'Repeated value-evidence requests indicate non-monetary trade-offs outperform blanket price concessions.'
    : exceptions.length > 0
    ? 'Concessions were granted under the legacy baseline policy. Sunset clauses and budget review recommended.'
    : 'No historical pushbacks recorded across Waves 1–2; standard renewal communication applies.'

  return {
    price_sensitivity,
    price_sensitivity_score: score,
    discount_tolerance,
    contract_flexibility,
    exception_history,
    preferred_trade_offs,
    summary_note,
  }
}

/** Rank retrieved memories with deterministic, traceable relevance scores. */
export function buildRetrievedMemories(
  events: NegotiationEvent[],
  decision?: Decision
): RetrievedMemoryItem[] {
  const citedSet = new Set(decision?.recalled_memories ?? [])
  return events
    .slice()
    .sort((a, b) => b.wave - a.wave || b.event_id.localeCompare(a.event_id))
    .map((ev, idx) => {
      let score = 0.62
      if (ev.wave === 2) score += 0.14
      if (ev.wave === 1) score += 0.08
      if (ev.event_type === 'increase_held' || ev.event_type === 'account_lost') score += 0.18
      else if (ev.event_type === 'pushback') score += 0.12
      else if (ev.event_type === 'exception_granted') score += 0.11
      else if (ev.event_type === 'trade_agreed') score += 0.10
      else if (ev.event_type === 'increase_accepted') score += 0.06
      if (citedSet.has(ev.retain_text)) score += 0.06
      score = Math.min(0.99, Math.round(score * 100) / 100)

      const confidence: RetrievedMemoryItem['confidence'] =
        score >= 0.88 ? 'High' : score >= 0.76 ? 'Medium' : 'Contextual'

      const reason_tag =
        ev.event_type === 'increase_held'
          ? 'Direct refusal precedent'
          : ev.event_type === 'account_lost'
          ? 'Churn risk signal'
          : ev.event_type === 'exception_granted'
          ? 'Prior concession baseline'
          : ev.event_type === 'pushback'
          ? 'Objection pattern'
          : ev.event_type === 'trade_agreed'
          ? 'Trade preference'
          : `Outcome anchor #${idx + 1}`

      return {
        event_id: ev.event_id,
        wave: ev.wave,
        date: ev.date,
        event_type: ev.event_type,
        text: ev.retain_text,
        relevance_score: score,
        confidence,
        reason_tag,
      }
    })
    .sort((a, b) => b.relevance_score - a.relevance_score)
}

/** Build initial Concession Ledger entries strictly from historical W1-W2 exceptions and approved W3 exceptions. */
export function buildInitialConcessionLedger(
  events: NegotiationEvent[],
  approvals: ApprovalRecord[]
): ConcessionEntry[] {
  const entries: ConcessionEntry[] = []
  let seq = 1

  // Include approved Wave 3 exceptions first
  for (const apr of approvals) {
    if (apr.status === 'approved' && apr.decision.exception_pct > 0) {
      entries.push({
        concession_id: `CON-${String(seq++).padStart(6, '0')}`,
        decision_ref: apr.decision_ref,
        account_id: apr.account_id,
        wave: apr.wave,
        kind: 'exception',
        size_pct: apr.decision.exception_pct,
        trade_offer: apr.decision.trade_offer,
        increase_pct_offered: apr.decision.increase_pct_offered,
        reason: apr.decision.rationale,
        granted_at: apr.decided_at ?? apr.requested_at,
        expiry_date: apr.decision.expiry_date ?? '2027-07-15',
        approval_id: apr.approval_id,
        outcome: 'open',
        outcome_at: null,
        note: 'Wave 3 approval record',
      })
    }
  }

  // Include historical Wave 1 & Wave 2 baseline exceptions & trades
  const historical = events
    .filter((e) => e.event_type === 'exception_granted' || e.event_type === 'trade_agreed')
    .sort((a, b) => b.wave - a.wave || a.account_id.localeCompare(b.account_id))
    .slice(0, 24)

  for (const ev of historical) {
    const expired = ev.expiry_date ? ev.expiry_date < '2027-01-16' : false
    entries.push({
      concession_id: `CON-${String(seq++).padStart(6, '0')}`,
      decision_ref: `W${ev.wave}-${ev.account_id}`,
      account_id: ev.account_id,
      wave: ev.wave,
      kind: ev.event_type === 'trade_agreed' ? 'trade' : 'exception',
      size_pct: ev.exception_pct,
      trade_offer: ev.trade_offer,
      increase_pct_offered: Math.round((ev.announced_increase_pct - ev.exception_pct) * 10) / 10,
      reason:
        ev.event_type === 'exception_granted'
          ? `Baseline Wave ${ev.wave} pushback concession`
          : `Baseline Wave ${ev.wave} trade agreement`,
      granted_at: `${ev.date}T10:00:00+05:30`,
      expiry_date: ev.expiry_date ?? `${ev.wave === 1 ? '2026' : '2027'}-01-15`,
      approval_id: `LEGACY-W${ev.wave}-${ev.account_id}`,
      outcome: expired ? 'expired' : 'accepted',
      outcome_at: ev.expiry_date ? `${ev.expiry_date}T00:00:00+05:30` : null,
      note: `Historical ${ev.policy} policy`,
    })
  }

  return entries
}

export function formatCurrency(value: number, compact = false): string {
  if (compact) {
    if (value >= 1_000_000) return `$${(value / 1_000_000).toFixed(2)}M`
    if (value >= 1_000) return `$${(value / 1_000).toFixed(0)}k`
  }
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(value)
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return '—'
  const datePart = iso.slice(0, 10)
  const parts = datePart.split('-')
  if (parts.length !== 3) return iso
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
  const m = parseInt(parts[1], 10) - 1
  return `${parseInt(parts[2], 10)} ${months[m] ?? parts[1]} ${parts[0]}`
}

export function formatTimestamp(iso: string | null | undefined): string {
  if (!iso) return '—'
  const dateStr = formatDate(iso)
  const timeMatch = iso.match(/T(\d{2}:\d{2})/)
  return timeMatch ? `${dateStr}, ${timeMatch[1]}` : dateStr
}

export function eventTypeLabel(eventType: NegotiationEvent['event_type']): string {
  switch (eventType) {
    case 'pushback':
      return 'Pushback'
    case 'increase_held':
      return 'Offer Held'
    case 'exception_granted':
      return 'Exception Granted'
    case 'trade_agreed':
      return 'Trade Agreed'
    case 'increase_accepted':
      return 'Accepted'
    case 'account_lost':
      return 'Account Lost'
  }
}

export function pushbackReasonLabel(reason: NegotiationEvent['reason']): string {
  switch (reason) {
    case 'threatened_to_leave':
      return 'Threatened to leave'
    case 'budget_cannot_absorb':
      return 'Budget cannot absorb increase'
    case 'evaluating_competitors':
      return 'Evaluating competitors'
    case 'asked_for_value_evidence':
      return 'Asked for value evidence'
    default:
      return 'General pricing objection'
  }
}

export function nextAuditId(entries: AuditLogEntry[]): string {
  let maxNum = 0
  for (const e of entries) {
    const m = e.entry_id.match(/LOG-(\d+)/)
    if (m) maxNum = Math.max(maxNum, parseInt(m[1], 10))
  }
  return `LOG-${String(maxNum + 1).padStart(6, '0')}`
}

export function nextConcessionId(entries: ConcessionEntry[]): string {
  let maxNum = 0
  for (const e of entries) {
    const m = e.concession_id.match(/CON-(\d+)/)
    if (m) maxNum = Math.max(maxNum, parseInt(m[1], 10))
  }
  return `CON-${String(maxNum + 1).padStart(6, '0')}`
}

/** Format raw mock/contract rationale strings into calm, readable prose without altering honesty. */
export function humanizeRationale(text: string): string {
  return text
    .replace(/^MOCK:\s*placeholder reasoning for the UI\s*\(([^)]+)\)\.?/i, (_, inner: string) => {
      const cleaned = inner
        .replace(/wave\s+(\d+)\s+pushback:\s*/i, 'Wave $1 pushback — ')
        .replace(/budget_cannot_absorb/g, 'budget cannot absorb')
        .replace(/threatened_to_leave/g, 'threatened to leave')
        .replace(/evaluating_competitors/g, 'evaluating competitors')
        .replace(/asked_for_value_evidence/g, 'asked for value evidence')
      return `Placeholder note from ${cleaned}.`
    })
    .replace(/budget_cannot_absorb/g, 'budget cannot absorb')
    .replace(/threatened_to_leave/g, 'threatened to leave')
    .replace(/evaluating_competitors/g, 'evaluating competitors')
    .replace(/asked_for_value_evidence/g, 'asked for value evidence')
    .replace(/_/g, ' ')
}

/** Find the exact event ID matching a retained memory text string for citation deep-linking. */
export function resolveEventIdByRetainText(
  accountId: string,
  retainText: string,
  events: NegotiationEvent[] = EVENTS
): string | null {
  const exact = events.find((e) => e.account_id === accountId && e.retain_text === retainText)
  if (exact) return exact.event_id
  const fuzzy = events.find((e) => e.account_id === accountId && retainText.includes(e.date))
  return fuzzy?.event_id ?? null
}
