import React, { useMemo, useState } from 'react'
import {
  IconCheck as Check,
  IconChevronDown as ChevronDown,
  IconChevronUp as ChevronUp,
  IconArrowUpRight as ExternalLink,
  IconInfo as Info,
  IconMessage as MessageSquareText,
  IconCelestial as Sparkles,
  IconClose as X,
} from '../components/Icons'
import { useApp } from '../context/AppContext'
import {
  formatCurrency,
  formatDate,
  formatTimestamp,
  humanizeRationale,
  resolveEventIdByRetainText,
} from '../data/store'
import { BentoCard } from '../components/BentoCard'
import { StatusBadge } from '../components/StatusBadge'
import { PageNextLink } from '../components/PageNextLink'
import type { DecisionAction } from '../types/contracts'

export const ProposalsPage: React.FC = () => {
  const {
    accounts,
    events,
    decisions,
    approvals,
    getProposalStatus,
    approveDecision,
    rejectDecision,
    navigateTo,
  } = useApp()

  const [actionFilter, setActionFilter] = useState<DecisionAction | 'all'>('all')
  const [copiedId, setCopiedId] = useState<string | null>(null)
  const [expandedIds, setExpandedIds] = useState<Record<string, boolean>>({
    A002: true,
  })

  const copyDraft = (accountId: string, text: string) => {
    navigator.clipboard?.writeText(text).catch(() => {})
    setCopiedId(accountId)
    window.setTimeout(() => setCopiedId((prev) => (prev === accountId ? null : prev)), 1600)
  }

  const accountMap = useMemo(
    () => new Map(accounts.map((a) => [a.account_id, a])),
    [accounts]
  )

  const counts = useMemo(() => {
    return {
      all: decisions.length,
      hold: decisions.filter((d) => d.action === 'hold').length,
      trade: decisions.filter((d) => d.action === 'trade').length,
      exception: decisions.filter((d) => d.action === 'exception').length,
    }
  }, [decisions])

  const filtered = useMemo(() => {
    if (actionFilter === 'all') return decisions
    return decisions.filter((d) => d.action === actionFilter)
  }, [decisions, actionFilter])

  const toggleExpand = (accountId: string) => {
    setExpandedIds((prev) => ({ ...prev, [accountId]: !prev[accountId] }))
  }

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-4xl font-normal tracking-tight text-[#FCF9FC] sm:text-[2.65rem]">
            Proposals
          </h1>
          <p className="mt-1.5 max-w-xl text-sm italic text-[#E2D9E5] sm:text-base">
            HOLD, TRADE, and EXCEPTION recommendations with cited evidence.
          </p>
        </div>

        <div className="inline-flex items-center gap-2 self-start rounded-full bg-[#270205]/38 shadow-[inset_0_1px_0_rgba(244,237,245,0.06)] px-3.5 py-1.5 text-xs text-[#D4C3C7]">
          <Info className="h-3.5 w-3.5 shrink-0" strokeWidth={1.6} />
          <span>Saved evaluation result · not a live run</span>
        </div>
      </div>

      {/* Open-canvas editorial underline filter tabs (replaces 4 boxy tiles) */}
      <div
        data-tour="proposals-filters"
        className="inline-flex flex-wrap items-center gap-6 py-2"
      >
        {(
          [
            { key: 'all', label: 'All proposals', count: counts.all },
            { key: 'hold', label: 'Hold', count: counts.hold },
            { key: 'trade', label: 'Trade', count: counts.trade },
            { key: 'exception', label: 'Exception', count: counts.exception },
          ] as const
        ).map((item) => {
          const active = actionFilter === item.key
          return (
            <button
              key={item.key}
              type="button"
              onClick={() => setActionFilter(item.key)}
              className={`flex items-baseline gap-2 pb-1.5 text-sm transition-colors ${
                active
                  ? 'border-b border-[#D4C3C7]/75 text-[#FCF9FC]'
                  : 'text-[#C2B5CA] hover:text-[#FCF9FC]'
              }`}
            >
              <span>{item.label}</span>
              <span className="tabular-nums text-xs opacity-75">{item.count}</span>
            </button>
          )
        })}
      </div>

      <div className="soft-rule" />

      {/* DOMINANT COMPONENT: Proposal Decision Cards Grid */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {filtered.map((decision, idx) => {
          const acc = accountMap.get(decision.account_id)
          const status = getProposalStatus(decision.account_id)
          const approvalRecord = approvals.find((a) => a.account_id === decision.account_id)
          const expanded = Boolean(expandedIds[decision.account_id])
          const lastPushback = events
            .filter((e) => e.account_id === decision.account_id && e.event_type === 'pushback')
            .sort((a, b) => b.wave - a.wave)[0]
          const isPendingHuman = decision.needs_approval && status === 'pending_approval'

          const statusTone =
            status === 'pending_approval'
              ? 'pending'
              : status === 'approved'
              ? 'approved'
              : status === 'rejected'
              ? 'rejected'
              : 'muted'

          const statusLabel =
            status === 'pending_approval'
              ? 'Awaiting Approval'
              : status === 'approved'
              ? 'Approved'
              : status === 'rejected'
              ? 'Rejected'
              : 'Auto-Executed'

          return (
            <BentoCard
              key={decision.account_id}
              dataTour={idx === 0 ? 'proposals-card' : undefined}
              dominant={isPendingHuman}
              className={`flex flex-col justify-between ${isPendingHuman ? 'lg:col-span-2 ring-1 ring-[#FCF9FC]/15' : ''}`}
            >
              {isPendingHuman && (
                <span
                  className="pointer-events-none absolute bottom-5 left-0 top-5 w-[3px] rounded-full bg-[#FCF9FC]/80"
                  aria-hidden="true"
                />
              )}
              <div>
                {/* Top header */}
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-baseline gap-2.5">
                      <span className="tabular-nums text-lg font-medium text-[#FCF9FC]">
                        {acc?.account_name ?? decision.account_id}
                      </span>
                      <span className="text-xs italic text-[#C2B5CA]">
                        {decision.account_id}
                      </span>
                      {isPendingHuman && (
                        <span className="font-annotation text-base text-[#D4C3C7]/85">
                          needs your sign-off
                        </span>
                      )}
                    </div>
                    <div className="mt-0.5 text-xs italic text-[#C2B5CA]">
                      {acc ? `${acc.segment} · ${formatCurrency(acc.annual_spend)}/yr · Discount ${acc.starting_discount_pct.toFixed(1)}%` : ''}
                    </div>
                    {/* Visible AI vs Human attribution line */}
                    <div className="mt-1.5 text-[11px] text-[#E2D9E5]">
                      {status === 'approved' && approvalRecord?.approver
                        ? `AI recommendation · Human-approved by ${approvalRecord.approver} (${formatTimestamp(approvalRecord.decided_at)})`
                        : status === 'rejected' && approvalRecord?.approver
                        ? `AI recommendation · Human-rejected by ${approvalRecord.approver} (${formatTimestamp(approvalRecord.decided_at)})`
                        : status === 'approved'
                        ? 'AI recommendation · Approved in session by manager'
                        : status === 'rejected'
                        ? 'AI recommendation · Rejected in session by manager'
                        : status === 'pending_approval'
                        ? 'AI recommendation · Waiting for human decision'
                        : 'AI recommendation · Within policy limit (no override needed)'}
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge
                      label={decision.action}
                      tone={decision.action}
                      compact
                    />
                    <StatusBadge label={statusLabel} tone={statusTone} compact />
                  </div>
                </div>

                {/* Summary concession strip (borderless soft rule instead of nested box) */}
                <div className="soft-rule mt-4" />
                <div className="grid grid-cols-3 gap-2.5 py-3 text-xs">
                  <div>
                    <div className="text-[11px] italic text-[#C2B5CA]">Offer</div>
                    <div className="mt-0.5 tabular-nums font-medium text-[#FCF9FC]">
                      {decision.increase_pct_offered.toFixed(1)}%
                    </div>
                  </div>
                  <div>
                    <div className="text-[11px] italic text-[#C2B5CA]">Concession</div>
                    <div className="mt-0.5 tabular-nums text-[#D4C3C7]">
                      {decision.exception_pct > 0
                        ? `${decision.exception_pct.toFixed(1)} pts`
                        : decision.trade_offer !== 'none'
                        ? decision.trade_offer
                        : 'None (0.0 pts)'}
                    </div>
                  </div>
                  <div>
                    <div className="text-[11px] italic text-[#C2B5CA]">Expiry</div>
                    <div className="mt-0.5 tabular-nums text-[#E2D9E5]">
                      {decision.expiry_date ? formatDate(decision.expiry_date) : '—'}
                    </div>
                  </div>
                </div>

                {/* Customer pushback context */}
                {lastPushback && (
                  <div className="mt-3.5 text-[13.5px] leading-relaxed text-[#E2D9E5]">
                    <span className="italic text-[#C2B5CA]">Prior pushback — </span>
                    <span>{lastPushback.retain_text}</span>
                  </div>
                )}

                {/* Expandable Reasoning & Memory Citations */}
                <div className="mt-4 border-t border-[#FCF9FC]/8 pt-3">
                  <button
                    type="button"
                    onClick={() => toggleExpand(decision.account_id)}
                    className="flex w-full items-center justify-between gap-2 text-xs text-[#D4C3C7] transition-colors hover:text-[#FCF9FC]"
                    aria-expanded={expanded}
                  >
                    <span className="inline-flex items-center gap-1.5">
                      <Sparkles className="h-3.5 w-3.5" strokeWidth={1.6} />
                      <span>
                        Reasoning & {decision.recalled_memories.length} cited{' '}
                        {decision.recalled_memories.length === 1 ? 'memory' : 'memories'}
                      </span>
                    </span>
                    {expanded ? (
                      <ChevronUp className="h-4 w-4" strokeWidth={1.6} />
                    ) : (
                      <ChevronDown className="h-4 w-4" strokeWidth={1.6} />
                    )}
                  </button>

                  {expanded && (
                    <div className="mt-3 space-y-3">
                      <p className="text-[15px] leading-relaxed text-[#FCF9FC]">
                        {humanizeRationale(decision.rationale)}
                      </p>

                      {/* Linked Memory Citations */}
                      <div className="space-y-1.5">
                        <div className="text-[11px] italic text-[#C2B5CA]">
                          Cited memories
                        </div>
                        {decision.recalled_memories.map((memText, idx) => {
                          const targetEventId = resolveEventIdByRetainText(
                            decision.account_id,
                            memText,
                            events
                          )
                          return (
                            <button
                              key={`${decision.account_id}-mem-${idx}`}
                              type="button"
                              onClick={() =>
                                navigateTo('memory', {
                                  accountId: decision.account_id,
                                  highlightEventId: targetEventId,
                                })
                              }
                              className="group flex w-full items-start justify-between gap-2 rounded-2xl bg-[#0D0819]/38 shadow-[inset_0_1px_0_rgba(244,237,245,0.04)] px-3 py-2 text-left text-xs text-[#E2D9E5] transition-colors hover:shadow-[inset_0_1px_0_rgba(244,237,245,0.16)] hover:text-[#FCF9FC]"
                            >
                              <span className="leading-snug">{memText}</span>
                              <ExternalLink
                                className="mt-0.5 h-3 w-3 shrink-0 text-[#C2B5CA] group-hover:text-[#D4C3C7]"
                                strokeWidth={1.6}
                              />
                            </button>
                          )
                        })}
                      </div>

                      {/* Draft Customer Response */}
                      <div className="rounded-2xl bg-[#FCF9FC]/[0.04] p-3.5 shadow-[inset_0_1px_0_rgba(244,237,245,0.05)]">
                        <div className="mb-1.5 flex items-center justify-between gap-2 text-[11px] text-[#C2B5CA]">
                          <span className="inline-flex items-center gap-1.5 italic">
                            <MessageSquareText className="h-3 w-3 text-[#D4C3C7]" />
                            Draft reply
                          </span>
                          <button
                            type="button"
                            onClick={() => copyDraft(decision.account_id, decision.draft_message)}
                            className="italic text-[#E2D9E5] transition-colors hover:text-[#FCF9FC]"
                          >
                            {copiedId === decision.account_id ? 'Copied ✓' : 'Copy draft'}
                          </button>
                        </div>
                        <p className="text-xs italic leading-relaxed text-[#E2D9E5]">
                          {decision.draft_message}
                        </p>
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* Action Controls */}
              <div className="mt-5 flex flex-wrap items-center justify-between gap-2.5 border-t border-[#FCF9FC]/8 pt-4">
                <button
                  type="button"
                  onClick={() => navigateTo('memory', { accountId: decision.account_id })}
                  className="text-[13px] font-medium text-[#E2D9E5] transition-colors hover:text-[#FCF9FC]"
                >
                  Open Account Memory →
                </button>

                <div className="flex items-center gap-2.5">
                  {status !== 'rejected' && (
                    <button
                      type="button"
                      onClick={() => rejectDecision(decision.account_id)}
                      className="btn-danger-action px-4 py-2 text-[13px]"
                    >
                      <X className="h-3.5 w-3.5" strokeWidth={1.8} />
                      <span>Reject</span>
                    </button>
                  )}

                  {status !== 'approved' && (
                    <button
                      type="button"
                      onClick={() => approveDecision(decision.account_id)}
                      className="btn-primary-action px-5 py-2 text-[13px]"
                    >
                      <Check className="h-3.5 w-3.5 text-[#FCF9FC]" strokeWidth={2} />
                      <span>Approve</span>
                    </button>
                  )}
                </div>
              </div>
            </BentoCard>
          )
        })}
      </div>
      <PageNextLink
        prev={{ page: 'memory', label: 'Account Memory' }}
        next={{ page: 'approvals', label: 'Approvals & Audit', hint: 'Sign-off & trail' }}
      />
    </div>
  )
}
