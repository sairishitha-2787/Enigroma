import React, { useMemo } from 'react'
import {
  IconPulse as Activity,
  IconArrowUpRight as ArrowUpRight,
  IconAccounts as Building2,
  IconChrono as Clock,
  IconArchive as Database,
  IconProposals as FileCheck2,
  IconInfo as Info,
  IconDiamondAlert as ShieldAlert,
} from '../components/Icons'
import { useApp } from '../context/AppContext'
import {
  BASELINE_METRICS,
  MEMORY_PLACEHOLDER_METRICS,
  formatCurrency,
  formatDate,
  formatTimestamp,
  humanizeRationale,
} from '../data/store'
import { BentoCard } from '../components/BentoCard'
import { StatusBadge } from '../components/StatusBadge'
import { EditorialDumbbellChart, type DumbbellRow } from '../components/EditorialViz'
import { PageNextLink } from '../components/PageNextLink'

function getTimeGreeting(): string {
  const hour = new Date().getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 17) return 'Good afternoon'
  return 'Good evening'
}

export const OverviewPage: React.FC = () => {
  const { accounts, events, decisions, approvals, auditLog, getProposalStatus, navigateTo } = useApp()

  const pendingApprovals = useMemo(
    () => approvals.filter((a) => a.status === 'pending'),
    [approvals]
  )
  const greeting = useMemo(() => getTimeGreeting(), [])
  const todayLabel = useMemo(
    () =>
      new Date().toLocaleDateString('en-GB', {
        weekday: 'long',
        day: 'numeric',
        month: 'long',
      }),
    []
  )

  const actionMix = useMemo(() => {
    const total = decisions.length || 1
    const hold = decisions.filter((d) => d.action === 'hold').length
    const trade = decisions.filter((d) => d.action === 'trade').length
    const exception = decisions.filter((d) => d.action === 'exception').length
    return {
      total,
      hold,
      trade,
      exception,
      holdPct: (hold / total) * 100,
      tradePct: (trade / total) * 100,
      excPct: (exception / total) * 100,
    }
  }, [decisions])

  const memoriesRetrieved = useMemo(
    () => decisions.reduce((acc, d) => acc + d.recalled_memories.length, 0),
    [decisions]
  )

  const latestDecisions = useMemo(() => decisions.slice(0, 4), [decisions])
  const recentAudit = useMemo(() => auditLog.slice(0, 5), [auditLog])

  const dumbbellRows: DumbbellRow[] = useMemo(() => {
    const b3 = BASELINE_METRICS.waves[2]
    const m3 = MEMORY_PLACEHOLDER_METRICS.waves[2]
    return [
      {
        id: 'realization',
        metric: 'Realization rate',
        sublabel: '0–100% scale · higher is better',
        baseline: Number((b3.realization_rate * 100).toFixed(1)),
        agent: Number((m3.realization_rate * 100).toFixed(1)),
        min: 0,
        max: 100,
        higherIsBetter: true,
        note: 'Share of the intended 8.0% price increase actually collected in Wave 3.',
        dollarNote: `${formatCurrency(b3.increase_collected, true)} → ${formatCurrency(m3.increase_collected, true)} mock`,
      },
      {
        id: 'exception',
        metric: 'Exception rate',
        sublabel: '0–100% scale · lower is better',
        baseline: Number((b3.exception_rate * 100).toFixed(1)),
        agent: Number((m3.exception_rate * 100).toFixed(1)),
        min: 0,
        max: 100,
        higherIsBetter: false,
        note: 'Concessions granted on pushbacks instead of holding price or proposing a trade.',
        dollarNote: `avg ${b3.avg_exception_pct.toFixed(1)} pts → ${m3.avg_exception_pct.toFixed(1)} pts mock`,
      },
      {
        id: 'trade',
        metric: 'Trade usage',
        sublabel: '0–100% scale · non-monetary exchanges',
        baseline: Number((b3.trade_rate * 100).toFixed(1)),
        agent: Number((m3.trade_rate * 100).toFixed(1)),
        min: 0,
        max: 100,
        higherIsBetter: true,
        note: 'Negotiations resolved via term, prepayment, phased increase, or bundled value.',
      },
      {
        id: 'retention',
        metric: 'Revenue retained',
        sublabel: '80–110% zoomed scale · base + increase',
        baseline: Number((b3.revenue_retained_pct * 100).toFixed(1)),
        agent: Number((m3.revenue_retained_pct * 100).toFixed(1)),
        min: 80,
        max: 110,
        higherIsBetter: true,
        note: 'Total Wave 3 revenue retained relative to starting portfolio revenue (includes 8.0% target uplift).',
        dollarNote: `${formatCurrency(b3.revenue_retained, true)} → ${formatCurrency(m3.revenue_retained, true)} mock`,
      },
    ]
  }, [])

  const kpis = [
    {
      label: 'Total accounts',
      value: accounts.length.toString(),
      sub: `${accounts.filter((a) => a.status === 'Active').length} active · ${accounts.filter((a) => a.status === 'Lost').length} lost in W1–2`,
      Icon: Building2,
      action: () => navigateTo('accounts'),
    },
    {
      label: 'Memories retrieved',
      value: memoriesRetrieved.toString(),
      sub: `${events.length} total events retained`,
      Icon: Database,
      action: () => navigateTo('memory'),
    },
    {
      label: 'Active proposals',
      value: decisions.length.toString(),
      sub: 'Wave 3 mock recommendations',
      Icon: FileCheck2,
      action: () => navigateTo('proposals'),
    },
    {
      label: 'Pending approvals',
      value: pendingApprovals.length.toString(),
      sub: 'Exceptions above 2.0 pts',
      Icon: ShieldAlert,
      highlight: pendingApprovals.length > 0,
      action: () => navigateTo('approvals'),
    },
  ]

  return (
    <div className="space-y-5">
      {/* Page Header — clean editorial opening, zero AI-template eyebrow */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-4xl font-normal tracking-tight text-[#FCF9FC] sm:text-[2.65rem]">
            Overview
          </h1>
          <p className="mt-2 max-w-2xl text-[15px] italic text-[#E2D9E5] sm:text-base">
            {todayLabel} · {greeting}.{' '}
            {pendingApprovals.length === 0 ? (
              'Everything is up to date — nothing is waiting for your review.'
            ) : (
              <button
                type="button"
                data-tour="greeting-action"
                onClick={() => navigateTo('approvals')}
                className="border-b border-[#D4C3C7]/75 pb-0.5 text-[#FCF9FC] transition-colors hover:border-[#FCF9FC]"
              >
                {pendingApprovals.length === 1
                  ? 'You have 1 proposal waiting for review →'
                  : `You have ${pendingApprovals.length} proposals waiting for review →`}
              </button>
            )}
          </p>
        </div>

        <div className="inline-flex items-center gap-2 self-start rounded-full bg-[#FCF9FC]/[0.045] px-3.5 py-1.5 text-xs text-[#E2D9E5] backdrop-blur-md shadow-[inset_0_1px_0_rgba(244,237,245,0.07)]">
          <Info className="h-3.5 w-3.5 shrink-0 text-[#D4C3C7]" />
          <span>Synthetic data · W3 mock placeholder</span>
        </div>
      </div>

      {/* Asymmetric Open-Canvas Metric Strip (breaks robotic 4-identical-box grid) */}
      <div className="grid grid-cols-2 items-end gap-x-8 gap-y-6 py-4 lg:grid-cols-12">
        <button
          type="button"
          onClick={() => navigateTo('accounts')}
          className="group col-span-2 text-left lg:col-span-5"
        >
          <div className="text-xs italic text-[#E2D9E5]">Tracked portfolio</div>
          <div className="mt-1 flex items-baseline gap-3">
            <span className="tabular-nums text-5xl font-normal text-[#FCF9FC] sm:text-6xl">
              {accounts.length}
            </span>
            <span className="text-base italic text-[#E2D9E5]">
              accounts · {accounts.filter((a) => a.status === 'Active').length} active
            </span>
          </div>
          <div className="mt-1.5 text-xs text-[#C2B5CA] transition-colors group-hover:text-[#D4C3C7]">
            {accounts.filter((a) => a.status === 'Lost').length} churned in Waves 1–2 · Browse ledger →
          </div>
        </button>

        {kpis.slice(1).map(({ label, value, sub, highlight, action }) => (
          <button
            key={label}
            type="button"
            onClick={action}
            className="group col-span-1 text-left transition-colors lg:col-span-2 lg:pb-1.5"
          >
            <div className="text-xs italic text-[#E2D9E5]">{label}</div>
            <div
              className={`mt-1 tabular-nums text-3xl font-normal sm:text-[2.1rem] ${
                highlight ? 'text-[#D4C3C7]' : 'text-[#FCF9FC]'
              }`}
            >
              {value}
            </div>
            <div className="mt-1 text-[11px] text-[#C2B5CA] transition-colors group-hover:text-[#D4C3C7]">
              {sub}
            </div>
          </button>
        ))}

        <div className="hidden lg:col-span-1 lg:flex lg:justify-end lg:pb-2">
          <span className="font-annotation text-[#C2B5CA]/80">seed 1896</span>
        </div>
      </div>

      <div className="soft-rule" />

      {/* Main Asymmetrical Bento Grid */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* DOMINANT COMPONENT: FT / Tufte Connected Dumbbell Comparison */}
        <BentoCard dominant dataTour="overview-chart" className="lg:col-span-8">
          <div className="mb-5 flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
            <div>
              <h2 className="text-[1.35rem] font-normal leading-snug tracking-tight text-[#FCF9FC]">
                Memory replaces blanket concessions with targeted holds and value trades
              </h2>
              <p className="mt-1 text-xs italic text-[#E2D9E5]">
                Wave 3 gap chart · 55 active accounts · 8.0% increase · hover any row
              </p>
            </div>

            <div className="flex shrink-0 flex-wrap items-center gap-4 text-[11.5px] text-[#E2D9E5]">
              <span className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full border-[1.8px] border-[#E2D9E5] bg-[#0D0819]" />
                Baseline
              </span>
              <span className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full border-[1.8px] border-[#FCF9FC] bg-[#340B01]" />
                Memory Agent (Mock)
              </span>
            </div>
          </div>

          <EditorialDumbbellChart rows={dumbbellRows} />

          <div className="soft-rule my-4" />
          <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
            <span className="italic text-[#C2B5CA]">
              Source: simulator baseline (seed {BASELINE_METRICS.seed}) vs mock Wave 3 placeholder
            </span>
            <button
              type="button"
              onClick={() => navigateTo('results')}
              className="inline-flex items-center gap-1 text-[#D4C3C7] transition-colors hover:text-[#FCF9FC]"
            >
              <span>Explore 3-wave divergence</span>
              <ArrowUpRight className="h-3.5 w-3.5" strokeWidth={1.6} />
            </button>
          </div>
        </BentoCard>

        {/* Supporting: Pending approval notifications */}
        <BentoCard dataTour="overview-pending" className="flex flex-col justify-between lg:col-span-4">
          <div>
            <div className="flex items-center justify-between gap-2">
              <div>
                <div className="flex items-baseline gap-2.5">
                  <h2 className="text-[1.2rem] font-normal text-[#FCF9FC]">Pending approvals</h2>
                  {pendingApprovals.length > 0 && (
                    <span className="font-annotation text-sm text-[#D4C3C7]/80">
                      your call
                    </span>
                  )}
                </div>
                <p className="mt-0.5 text-xs italic text-[#E2D9E5]">Exceptions above 2.0 pts</p>
              </div>
              <ShieldAlert className="h-4 w-4 text-[#BFA8AE]" strokeWidth={1.5} />
            </div>

            <div className="mt-5 space-y-2">
              {pendingApprovals.length === 0 ? (
                <div className="py-8 text-center">
                  <p className="text-sm text-[#FCF9FC]">Nothing here just yet</p>
                  <p className="mt-1.5 mx-auto max-w-[220px] text-xs italic leading-relaxed text-[#C2B5CA]">
                    All Wave 3 exceptions have been signed off. Browse Proposals to inspect past calls.
                  </p>
                  <button
                    type="button"
                    onClick={() => navigateTo('proposals')}
                    className="mt-3 text-xs text-[#D4C3C7] transition-colors hover:text-[#FCF9FC]"
                  >
                    Open Proposals →
                  </button>
                </div>
              ) : (
                pendingApprovals.map((apr, idx) => {
                  const acc = accounts.find((a) => a.account_id === apr.account_id)
                  return (
                    <button
                      key={apr.approval_id}
                      type="button"
                      onClick={() => navigateTo('approvals')}
                      className="relative w-full rounded-2xl bg-[#FCF9FC]/[0.03] px-3.5 py-3 text-left transition-colors hover:bg-[#FCF9FC]/[0.06]"
                    >
                      <span
                        className="absolute bottom-3 left-0 top-3 w-[2.5px] rounded-full bg-[#FCF9FC]/80"
                        aria-hidden="true"
                      />
                      <div className="flex items-center justify-between gap-2">
                        <div className="min-w-0">
                          <span className="font-medium text-[#FCF9FC]">
                            {acc?.account_name ?? apr.account_id}
                          </span>
                          <span className="ml-2 text-[11px] italic text-[#C2B5CA]">
                            {apr.account_id}
                          </span>
                        </div>
                        <StatusBadge
                          label={`${apr.decision.exception_pct.toFixed(1)} pts`}
                          tone="pending"
                          compact
                        />
                      </div>

                      {acc && (
                        <div className="mt-1 text-[11px] italic text-[#C2B5CA]">
                          {acc.segment} · {formatCurrency(acc.annual_spend, true)}/yr · renews{' '}
                          {formatDate(acc.contract_end_date)}
                        </div>
                      )}

                      <p className="mt-2.5 text-[13.5px] leading-relaxed text-[#E2D9E5]">
                        {humanizeRationale(apr.decision.rationale)}
                      </p>

                      <div className="mt-3.5 flex items-center justify-between text-[12px] text-[#C2B5CA]">
                        <span className="tabular-nums">
                          {apr.decision.increase_pct_offered.toFixed(1)}% offered · sunset{' '}
                          {formatDate(apr.decision.expiry_date)}
                        </span>
                        <span className="font-medium text-[#FCF9FC]">Review now →</span>
                      </div>
                      {idx < pendingApprovals.length - 1 && <div className="soft-rule mt-3" />}
                    </button>
                  )
                })
              )}
            </div>
          </div>

          {/* Quiet Wave 3 stance mix bar */}
          <div className="mt-6">
            <div className="soft-rule mb-4" />
            <div className="mb-1.5 flex items-baseline justify-between text-[11px] italic text-[#C2B5CA]">
              <span>Wave 3 stance mix</span>
              <span className="tabular-nums">{decisions.length} proposals</span>
            </div>
            <div className="flex h-1.5 w-full overflow-hidden rounded-full bg-[#FCF9FC]/[0.06]">
              <div
                className="h-full bg-[#702B7C]/80 transition-all duration-500"
                style={{ width: `${actionMix.holdPct}%` }}
                title={`Hold: ${actionMix.hold}`}
              />
              <div
                className="h-full bg-[#E2D9E5]/65 transition-all duration-500"
                style={{ width: `${actionMix.tradePct}%` }}
                title={`Trade: ${actionMix.trade}`}
              />
              <div
                className="h-full bg-[#340B01] transition-all duration-500"
                style={{ width: `${actionMix.excPct}%` }}
                title={`Exception: ${actionMix.exception}`}
              />
            </div>
            <div className="mt-2 flex items-center justify-between text-[10.5px] italic text-[#C2B5CA]">
              <span>{actionMix.hold} hold</span>
              <span>{actionMix.trade} trade</span>
              <span>{actionMix.exception} exception</span>
            </div>

            <button
              type="button"
              data-tour="overview-review-btn"
              onClick={() => navigateTo('approvals')}
              className={`mt-4 w-full py-2.5 text-[13px] ${
                pendingApprovals.length > 0
                  ? 'btn-primary-action'
                  : 'btn-seamless text-[#FCF9FC]'
              }`}
            >
              {pendingApprovals.length > 0
                ? `Review ${pendingApprovals.length} pending ${pendingApprovals.length === 1 ? 'approval' : 'approvals'} →`
                : 'Open Approvals & Audit'}
            </button>
          </div>
        </BentoCard>

        {/* Supporting: Latest Decisions */}
        <BentoCard className="lg:col-span-6">
          <div className="mb-4 flex items-center justify-between gap-2">
            <div>
              <h2 className="text-[1.2rem] font-normal text-[#FCF9FC]">Latest decisions</h2>
              <p className="text-xs italic text-[#E2D9E5]">Wave 3 placeholder recommendations</p>
            </div>
            <button
              type="button"
              onClick={() => navigateTo('proposals')}
              className="text-xs text-[#D4C3C7] hover:text-[#FCF9FC]"
            >
              View all ({decisions.length}) →
            </button>
          </div>

          <div className="divide-y divide-[#FCF9FC]/[0.04]">
            {latestDecisions.map((d) => {
              const st = getProposalStatus(d.account_id)
              const acc = accounts.find((a) => a.account_id === d.account_id)
              const actorNote =
                st === 'approved'
                  ? 'Human approved'
                  : st === 'rejected'
                  ? 'Human rejected'
                  : st === 'pending_approval'
                  ? 'Awaiting human'
                  : 'AI draft'
              return (
                <button
                  key={d.account_id}
                  type="button"
                  onClick={() => navigateTo('memory', { accountId: d.account_id })}
                  className="flex w-full items-center justify-between gap-3 rounded-xl px-2.5 py-3 text-left transition-colors hover:bg-[#FCF9FC]/[0.035]"
                >
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-baseline gap-2">
                      <span className="font-medium text-[#FCF9FC]">
                        {acc?.account_name ?? d.account_id}
                      </span>
                      <span className="text-[11px] italic text-[#C2B5CA]">
                        {d.account_id} · {actorNote} · {d.recalled_memories.length} memories
                      </span>
                    </div>
                    <p className="mt-0.5 truncate text-xs text-[#E2D9E5]">
                      Offered {d.increase_pct_offered.toFixed(1)}%
                      {d.exception_pct > 0 ? ` (${d.exception_pct.toFixed(1)} pt exception)` : ''}
                      {d.trade_offer !== 'none' ? ` · ${d.trade_offer}` : ''}
                    </p>
                  </div>
                  <StatusBadge label={d.action} tone={d.action} compact />
                </button>
              )
            })}
          </div>
        </BentoCard>

        {/* Supporting: Recent Agent Activity */}
        <BentoCard className="lg:col-span-6">
          <div className="mb-4 flex items-center justify-between gap-2">
            <div>
              <h2 className="text-[1.2rem] font-normal text-[#FCF9FC]">Recent activity</h2>
              <p className="text-xs italic text-[#E2D9E5]">Latest entries from the audit trail</p>
            </div>
            <Activity className="h-4 w-4 text-[#D4C3C7]" strokeWidth={1.5} />
          </div>

          <div className="divide-y divide-[#FCF9FC]/[0.04]">
            {recentAudit.map((entry) => (
              <div
                key={entry.entry_id}
                className="flex items-center justify-between gap-3 rounded-xl px-2.5 py-2.5 transition-colors hover:bg-[#FCF9FC]/[0.03]"
              >
                <div className="min-w-0">
                  <div className="flex flex-wrap items-baseline gap-2 text-sm">
                    <span className="font-medium text-[#FCF9FC]">{entry.account_id}</span>
                    <span className="capitalize text-[#E2D9E5]">
                      {entry.action.replace('_', ' ')}
                    </span>
                    <span className="tabular-nums text-xs text-[#D4C3C7]">
                      {entry.increase_pct.toFixed(1)}%
                    </span>
                  </div>
                  <div className="mt-0.5 flex items-center gap-1.5 text-[11px] italic text-[#C2B5CA]">
                    <Clock className="h-3 w-3" strokeWidth={1.4} />
                    <span>{formatTimestamp(entry.timestamp)}</span>
                    <span>·</span>
                    <span>{entry.entry_id}</span>
                  </div>
                </div>
                <span className="flex items-center gap-1.5 text-[11px] italic text-[#E2D9E5]">
                  <span
                    className="h-1.5 w-1.5 rounded-full"
                    style={{
                      backgroundColor:
                        entry.actor === 'manager' ? '#FCF9FC' : '#8A6F94',
                    }}
                    aria-hidden="true"
                  />
                  {entry.actor === 'manager'
                    ? 'Human'
                    : entry.actor === 'memory_agent'
                    ? 'Agent'
                    : entry.actor === 'baseline_policy'
                    ? 'Baseline'
                    : 'System'}
                </span>
              </div>
            ))}
          </div>
        </BentoCard>
      </div>

      {/* Guided next step */}
      <PageNextLink next={{ page: 'accounts', label: 'Accounts Ledger', hint: '60 accounts' }} />

      {/* Quiet editorial colophon */}
      <p className="pt-2 text-center text-[11.5px] italic text-[#C2B5CA]">
        Enigroma · Synthetic Wave 1–3 archive · Seed 1896 · Not Tonight palette
      </p>
    </div>
  )
}
