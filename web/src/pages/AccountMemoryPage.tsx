import React, { useEffect, useMemo, useRef, useState } from 'react'
import { motion } from 'framer-motion'
import {
  IconArrowUpRight as ArrowUpRight,
  IconCalendar as Calendar,
  IconCheckCircle as CheckCircle2,
  IconArchive as Database,
  IconProposals as FileText,
  IconMemory as GitBranch,
  IconTrade as Handshake,
  IconRefresh as RefreshCw,
  IconDiamondAlert as ShieldAlert,
  IconHold as ShieldCheck,
  IconCelestial as Sparkles,
  IconDiamondAlert as AlertTriangle,
} from '../components/Icons'
import { useApp } from '../context/AppContext'
import {
  buildRetrievedMemories,
  deriveNegotiationProfile,
  eventTypeLabel,
  formatCurrency,
  formatDate,
  getAccountEvents,
  pushbackReasonLabel,
} from '../data/store'
import { BentoCard } from '../components/BentoCard'
import { StatusBadge } from '../components/StatusBadge'
import { BulletMeter, CalibratedGauge } from '../components/EditorialViz'
import { PageNextLink } from '../components/PageNextLink'
import { RetrievalStages } from '../components/RetrievalStages'
import type { EventType } from '../types/contracts'

export const AccountMemoryPage: React.FC = () => {
  const {
    accounts,
    events,
    decisions,
    selectedAccountId,
    setSelectedAccountId,
    highlightedEventId,
    setHighlightedEventId,
    navigateTo,
  } = useApp()

  const [isRefreshing, setIsRefreshing] = useState(false)
  const [copiedNote, setCopiedNote] = useState(false)
  const [waveFilter, setWaveFilter] = useState<number | 'All'>('All')
  const [typeFilter, setTypeFilter] = useState<EventType | 'All'>('All')
  const timelineRefs = useRef<Record<string, HTMLDivElement | null>>({})

  const account = useMemo(
    () => accounts.find((a) => a.account_id === selectedAccountId) ?? accounts[0],
    [accounts, selectedAccountId]
  )

  const accountEvents = useMemo(
    () => getAccountEvents(account.account_id, events),
    [account.account_id, events]
  )

  const decision = useMemo(
    () => decisions.find((d) => d.account_id === account.account_id),
    [decisions, account.account_id]
  )

  const profile = useMemo(
    () => deriveNegotiationProfile(account, accountEvents),
    [account, accountEvents]
  )

  const retrieved = useMemo(
    () => buildRetrievedMemories(accountEvents, decision),
    [accountEvents, decision]
  )

  const filteredEvents = useMemo(() => {
    return accountEvents.filter((ev) => {
      if (waveFilter !== 'All' && ev.wave !== waveFilter) return false
      if (typeFilter !== 'All' && ev.event_type !== typeFilter) return false
      return true
    })
  }, [accountEvents, waveFilter, typeFilter])

  const currentAccIdx = accounts.findIndex((a) => a.account_id === account.account_id)
  const prevAcc = currentAccIdx > 0 ? accounts[currentAccIdx - 1] : null
  const nextAcc = currentAccIdx < accounts.length - 1 ? accounts[currentAccIdx + 1] : null

  const copyDossierSummary = () => {
    const line = `${account.account_id} (${account.account_name}) · ${account.segment} · ${formatCurrency(account.annual_spend)}/yr · ${account.observed_behaviour} · ${accountEvents.length} retained events${decision ? ` · W3: ${decision.action.toUpperCase()} at ${decision.increase_pct_offered.toFixed(1)}%` : ''}`
    navigator.clipboard?.writeText(line).catch(() => {})
    setCopiedNote(true)
    window.setTimeout(() => setCopiedNote(false), 1800)
  }

  // Subtle single hairline refresh strictly on explicit user click (no fake theatrical stall on mount)
  const runRetrievalSequence = () => {
    setIsRefreshing(true)
    window.setTimeout(() => setIsRefreshing(false), 920)
  }

  // Smooth scroll to highlighted event citation if arriving from Proposals
  useEffect(() => {
    if (highlightedEventId && timelineRefs.current[highlightedEventId]) {
      window.setTimeout(() => {
        timelineRefs.current[highlightedEventId]?.scrollIntoView({
          behavior: 'smooth',
          block: 'center',
        })
      }, 300)
    }
  }, [highlightedEventId, account.account_id])

  const eventVisual = (type: EventType) => {
    switch (type) {
      case 'pushback':
        return { Icon: AlertTriangle, tone: 'pending' as const, accent: '#340B01' }
      case 'increase_held':
        return { Icon: ShieldCheck, tone: 'hold' as const, accent: '#702B7C' }
      case 'exception_granted':
        return { Icon: ShieldAlert, tone: 'exception' as const, accent: '#270205' }
      case 'trade_agreed':
        return { Icon: Handshake, tone: 'trade' as const, accent: '#702B7C' }
      case 'increase_accepted':
        return { Icon: CheckCircle2, tone: 'approved' as const, accent: '#BDAABD' }
      case 'account_lost':
        return { Icon: AlertTriangle, tone: 'lost' as const, accent: '#270205' }
    }
  }

  return (
    <div className="space-y-5">
      {/* Header & Account Switcher */}
      <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
        <div>
          <h1 className="text-4xl font-normal tracking-tight text-[#FCF9FC] sm:text-[2.65rem]">
            Account Memory
          </h1>
          <p className="mt-1.5 max-w-xl text-sm italic text-[#E2D9E5] sm:text-base">
            Prior pushbacks, refusals, and concessions linked to today&apos;s recommendation.
          </p>
        </div>

        <div
          data-tour="memory-controls"
          className="flex flex-wrap items-center gap-2"
          data-swipe-ignore="true"
        >
          {/* Ledger page-turner: step cleanly between adjacent accounts */}
          <div className="flex items-center rounded-full bg-[#FCF9FC]/[0.045] px-1 py-1 text-xs shadow-[inset_0_1px_0_rgba(244,237,245,0.07)]">
            <button
              type="button"
              disabled={!prevAcc}
              onClick={() => {
                if (prevAcc) {
                  setHighlightedEventId(null)
                  setSelectedAccountId(prevAcc.account_id)
                }
              }}
              className="rounded-full px-2.5 py-1 text-[#E2D9E5] transition-colors hover:bg-[#FCF9FC]/[0.08] hover:text-[#FCF9FC] disabled:opacity-30"
              title={prevAcc ? `Previous: ${prevAcc.account_id}` : 'First account'}
            >
              ← {prevAcc?.account_id ?? 'Start'}
            </button>
            <button
              type="button"
              disabled={!nextAcc}
              onClick={() => {
                if (nextAcc) {
                  setHighlightedEventId(null)
                  setSelectedAccountId(nextAcc.account_id)
                }
              }}
              className="rounded-full px-2.5 py-1 text-[#E2D9E5] transition-colors hover:bg-[#FCF9FC]/[0.08] hover:text-[#FCF9FC] disabled:opacity-30"
              title={nextAcc ? `Next: ${nextAcc.account_id}` : 'Last account'}
            >
              {nextAcc?.account_id ?? 'End'} →
            </button>
          </div>

          <label className="sr-only" htmlFor="account-selector">
            Select account
          </label>
          <select
            id="account-selector"
            value={account.account_id}
            onChange={(e) => {
              setHighlightedEventId(null)
              setSelectedAccountId(e.target.value)
            }}
            className="rounded-full bg-[#FCF9FC]/[0.055] px-4 py-2 text-xs text-[#FCF9FC] shadow-[inset_0_1px_0_rgba(244,237,245,0.1)] focus:outline-none"
          >
            {accounts.map((a) => (
              <option key={a.account_id} value={a.account_id} className="bg-[#0D0819]">
                {a.account_id} — {a.account_name}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={copyDossierSummary}
            className="btn-seamless px-3.5 py-2 text-xs text-[#E2D9E5] hover:text-[#FCF9FC]"
          >
            {copiedNote ? 'Copied ✓' : 'Copy brief'}
          </button>

          <button
            type="button"
            onClick={runRetrievalSequence}
            className="btn-seamless inline-flex items-center gap-2 px-4 py-2 text-xs text-[#E2D9E5] hover:text-[#FCF9FC]"
          >
            <RefreshCw className="h-3.5 w-3.5 text-[#D4C3C7]" />
            <span>Re-index</span>
          </button>
        </div>
      </div>

      {/* Quiet provenance hairline (instant load, no fake AI loader) */}
      <RetrievalStages
        isRefreshing={isRefreshing}
        eventCount={accountEvents.length}
        citedCount={decision?.recalled_memories.length ?? 0}
        accountId={account.account_id}
      />

      {/* Main Asymmetrical Bento Grid */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* DOMINANT COMPONENT: Interactive Negotiation Memory Timeline */}
        <BentoCard dominant dataTour="memory-timeline" className="lg:col-span-8">
          <div className="mb-5 flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
            <div className="flex flex-wrap items-baseline gap-3">
              <h2 className="flex items-center gap-2.5 text-2xl font-normal text-[#FCF9FC]">
                <GitBranch className="h-[18px] w-[18px] text-[#D4C3C7]" />
                <span>Memory Timeline</span>
              </h2>
              <span className="font-annotation text-base text-[#E2D9E5]/75">
                evidence speaks
              </span>
            </div>

            <div
          data-tour="memory-controls"
          className="flex flex-wrap items-center gap-2"
          data-swipe-ignore="true"
        >
              <select
                value={waveFilter}
                onChange={(e) =>
                  setWaveFilter(e.target.value === 'All' ? 'All' : Number(e.target.value))
                }
                className="rounded-full bg-[#FCF9FC]/[0.05] px-3.5 py-1.5 text-xs text-[#FCF9FC] shadow-[inset_0_1px_0_rgba(244,237,245,0.08)] transition-colors hover:bg-[#FCF9FC]/[0.08]"
              >
                <option value="All">All waves</option>
                <option value="1">Wave 1 (2025)</option>
                <option value="2">Wave 2 (2026)</option>
              </select>

              <select
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value as EventType | 'All')}
                className="rounded-full bg-[#FCF9FC]/[0.05] px-3.5 py-1.5 text-xs text-[#FCF9FC] shadow-[inset_0_1px_0_rgba(244,237,245,0.08)] transition-colors hover:bg-[#FCF9FC]/[0.08]"
              >
                <option value="All">All event types</option>
                <option value="pushback">Pushback</option>
                <option value="increase_held">Offer Held</option>
                <option value="exception_granted">Exception Granted</option>
                <option value="trade_agreed">Trade Agreed</option>
                <option value="increase_accepted">Accepted</option>
                <option value="account_lost">Account Lost</option>
              </select>
            </div>
          </div>

          {filteredEvents.length === 0 ? (
            <div className="rounded-2xl bg-[#0D0819]/35 px-6 py-12 text-center">
              <p className="text-base text-[#FCF9FC]">Nothing recorded for this view</p>
              <p className="mt-1.5 text-xs italic text-[#E2D9E5]">
                Try switching back to all waves and event types to see {account.account_id}&apos;s full history.
              </p>
              <button
                type="button"
                onClick={() => {
                  setWaveFilter('All')
                  setTypeFilter('All')
                }}
                className="mt-4 rounded-full bg-[#FCF9FC]/[0.08] px-4 py-1.5 text-xs text-[#FCF9FC] transition-colors hover:bg-[#FCF9FC]/[0.14]"
              >
                Show full history
              </button>
            </div>
          ) : (
            <div className="relative pl-5 sm:pl-7">
              {/* Whisper-thin vertical cosmic thread */}
              <div
                className="absolute bottom-5 left-[9px] top-5 w-px bg-gradient-to-b from-[#702B7C]/55 via-[#D4C3C7]/20 to-[#340B01]/50 sm:left-[11px]"
                aria-hidden="true"
              />

              {filteredEvents.map((ev, idx) => {
                const { tone } = eventVisual(ev.event_type)
                const isHighlighted = highlightedEventId === ev.event_id
                const isCited = Boolean(decision?.recalled_memories.includes(ev.retain_text))
                const offeredPct = ev.announced_increase_pct - ev.exception_pct

                return (
                  <motion.div
                    key={ev.event_id}
                    ref={(el) => {
                      timelineRefs.current[ev.event_id] = el
                    }}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.42, delay: Math.min(idx * 0.04, 0.24), ease: [0.16, 1, 0.3, 1] }}
                    onClick={() => setHighlightedEventId(isHighlighted ? null : ev.event_id)}
                    className={`relative cursor-pointer rounded-2xl px-4 py-4 transition-colors duration-300 sm:px-5 ${
                      isHighlighted
                        ? 'bg-[#4B135B]/26 shadow-[inset_0_1px_0_rgba(244,237,245,0.14)]'
                        : 'hover:bg-[#FCF9FC]/[0.03]'
                    }`}
                  >
                    {/* Minimal thread node dot */}
                    <span
                      className={`absolute -left-[15px] top-[23px] h-2 w-2 rounded-full transition-colors sm:-left-[20px] ${
                        isHighlighted
                          ? 'bg-[#FCF9FC] shadow-[0_0_12px_rgba(244,237,245,0.65)]'
                          : isCited
                          ? 'bg-[#D4C3C7]/85'
                          : 'bg-[#C2B5CA]/55'
                      }`}
                      aria-hidden="true"
                    />

                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2.5 text-xs">
                        <StatusBadge label={eventTypeLabel(ev.event_type)} tone={tone} compact />
                        <span className="text-[#C2B5CA]">Wave {ev.wave}</span>
                        {isCited && (
                          <span className="italic text-[#D4C3C7]/85">· Cited</span>
                        )}
                      </div>
                      <span className="tabular-nums text-xs text-[#C2B5CA]">
                        {formatDate(ev.date)}
                      </span>
                    </div>

                    <p className="mt-2.5 text-[14.5px] leading-relaxed text-[#FCF9FC]/95">
                      {ev.retain_text}
                    </p>

                    <div className="mt-2 flex flex-wrap items-center gap-x-2.5 gap-y-1 text-xs text-[#C2B5CA]">
                      <span className="tabular-nums text-[#E2D9E5]">
                        {ev.event_type === 'exception_granted'
                          ? `${offeredPct.toFixed(1)}% (-${ev.exception_pct.toFixed(1)} pts)`
                          : ev.event_type === 'trade_agreed'
                          ? ev.trade_offer
                          : `${ev.announced_increase_pct.toFixed(1)}% announced`}
                      </span>
                      <span>·</span>
                      <span>
                        {ev.reason
                          ? pushbackReasonLabel(ev.reason)
                          : ev.days_to_respond !== null
                          ? `${ev.days_to_respond} day${ev.days_to_respond === 1 ? '' : 's'} to respond`
                          : `${ev.policy} policy`}
                      </span>
                      <span>·</span>
                      <span className="text-[#D4C3C7]">
                        {ev.final_increase_pct !== null
                          ? `Accepted ${ev.final_increase_pct.toFixed(1)}%`
                          : ev.event_type === 'account_lost'
                          ? 'Churned'
                          : ev.expiry_date
                          ? `Expires ${formatDate(ev.expiry_date)}`
                          : 'Logged'}
                      </span>
                      <span>·</span>
                      <span className="tabular-nums">{ev.event_id}</span>
                    </div>

                    {idx < filteredEvents.length - 1 && (
                      <div className="soft-rule mt-4" />
                    )}
                  </motion.div>
                )
              })}
            </div>
          )}

          {/* Connection Banner linking Timeline -> Wave 3 Decision */}
          {decision && (
            <div className="mt-6 rounded-2xl bg-[#FCF9FC]/[0.03] px-5 py-4 shadow-[inset_0_1px_0_rgba(244,237,245,0.08)]">
              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <div>
                  <div className="flex items-center gap-2 text-xs italic text-[#D4C3C7]">
                    <Sparkles className="h-3.5 w-3.5" strokeWidth={1.5} />
                    <span>Connected Wave 3 recommendation</span>
                  </div>
                  <p className="mt-1 text-base font-medium text-[#FCF9FC]">
                    {decision.action.charAt(0).toUpperCase() + decision.action.slice(1)} —{' '}
                    {decision.increase_pct_offered.toFixed(1)}%
                    {decision.exception_pct > 0
                      ? ` (${decision.exception_pct.toFixed(1)} pt exception)`
                      : ''}
                    {decision.trade_offer !== 'none' ? ` · ${decision.trade_offer}` : ''}
                  </p>
                  <p className="mt-0.5 text-xs italic text-[#E2D9E5]">
                    Draws from {decision.recalled_memories.length} highlighted memory records above.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => navigateTo('proposals')}
                  className="btn-primary-action shrink-0 px-5 py-2.5 text-[13px]"
                >
                  <span>Review proposal</span>
                  <ArrowUpRight className="h-3.5 w-3.5 text-[#FCF9FC]" strokeWidth={1.9} />
                </button>
              </div>
            </div>
          )}
        </BentoCard>

        {/* RIGHT SUPPORTING COLUMN: Account Profile + Negotiation Profile + Memory Retrieval */}
        <div className="space-y-5 lg:col-span-4">
          {/* Account Profile */}
          <BentoCard>
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="text-xs italic text-[#C2B5CA]">Account profile</div>
                <h2 className="mt-0.5 text-2xl font-normal text-[#FCF9FC]">
                  {account.account_name}
                </h2>
                <div className="mt-0.5 text-xs italic text-[#E2D9E5]">
                  {account.account_id} · {account.segment}
                </div>
              </div>
              <StatusBadge
                label={account.status}
                tone={account.status === 'Lost' ? 'lost' : 'approved'}
                compact
              />
            </div>

            <dl className="mt-5 grid grid-cols-2 gap-3.5 border-t border-[#FCF9FC]/8 pt-4 text-sm">
              <div>
                <dt className="text-[11px] italic text-[#C2B5CA]">Annual spend</dt>
                <dd className="mt-0.5 tabular-nums font-medium text-[#FCF9FC]">
                  {formatCurrency(account.annual_spend)}
                </dd>
              </div>
              <div>
                <dt className="text-[11px] italic text-[#C2B5CA]">Current discount</dt>
                <dd className="mt-0.5 tabular-nums text-[#FCF9FC]">
                  {account.starting_discount_pct.toFixed(1)}%
                </dd>
              </div>
              <div>
                <dt className="text-[11px] italic text-[#C2B5CA]">Contract end</dt>
                <dd className="mt-0.5 tabular-nums text-[#E2D9E5]">
                  {formatDate(account.contract_end_date)}
                </dd>
              </div>
              <div>
                <dt className="text-[11px] italic text-[#C2B5CA]">Tenure</dt>
                <dd className="mt-0.5 tabular-nums text-[#E2D9E5]">
                  {account.tenure_years} years
                </dd>
              </div>
              <div className="col-span-2">
                <dt className="text-[11px] italic text-[#C2B5CA]">Observed behaviour</dt>
                <dd className="mt-1 text-[#D4C3C7]">{account.observed_behaviour}</dd>
              </div>
            </dl>
          </BentoCard>

          {/* Negotiation Profile */}
          <BentoCard>
            <div className="flex items-center justify-between gap-2">
              <div className="text-xs italic text-[#C2B5CA]">Negotiation profile</div>
              <FileText className="h-4 w-4 text-[#D4C3C7]" strokeWidth={1.5} />
            </div>

            <div className="mt-4 space-y-3.5 text-sm">
              <div data-tour="memory-gauge">
                <div className="flex items-center justify-between text-xs mb-1">
                  <span className="text-[#E2D9E5]">Price sensitivity</span>
                  <span className="tabular-nums font-medium text-[#D4C3C7]">
                    {profile.price_sensitivity} ({profile.price_sensitivity_score}/100)
                  </span>
                </div>
                <CalibratedGauge
                  score={profile.price_sensitivity_score}
                  label="Price sensitivity"
                />
              </div>

              <div>
                <div className="text-[11px] italic text-[#C2B5CA]">Discount tolerance</div>
                <p className="mt-0.5 text-xs leading-relaxed text-[#E2D9E5]">
                  {profile.discount_tolerance}
                </p>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <div className="text-[11px] italic text-[#C2B5CA]">Contract flexibility</div>
                  <p className="mt-0.5 text-sm text-[#FCF9FC]">
                    {profile.contract_flexibility}
                  </p>
                </div>
                <div>
                  <div className="text-[11px] italic text-[#C2B5CA]">Support tickets</div>
                  <p className="mt-0.5 tabular-nums text-sm text-[#FCF9FC]">
                    {account.support_tickets_12m} (12m)
                  </p>
                </div>
              </div>

              <div>
                <div className="text-[11px] italic text-[#C2B5CA]">Exception history</div>
                <p className="mt-0.5 text-xs leading-relaxed text-[#E2D9E5]">
                  {profile.exception_history}
                </p>
              </div>

              <div>
                <div className="text-[11px] italic text-[#C2B5CA]">Preferred trade-offs</div>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {profile.preferred_trade_offs.map((t) => (
                    <span
                      key={t}
                      className="rounded-full bg-[#FCF9FC]/[0.05] shadow-[inset_0_1px_0_rgba(244,237,245,0.08)] px-2.5 py-0.5 text-xs text-[#FCF9FC]"
                    >
                      {t}
                    </span>
                  ))}
                </div>
              </div>

              <p className="border-t border-[#FCF9FC]/8 pt-3 text-xs italic leading-relaxed text-[#E2D9E5]">
                {profile.summary_note}
              </p>
            </div>
          </BentoCard>

          {/* Memory Retrieval Evidence Ranking */}
          <BentoCard>
            <div className="flex items-center justify-between gap-2">
              <div>
                <div className="text-xs italic text-[#C2B5CA]">Memory retrieval</div>
                <p className="mt-0.5 text-xs italic text-[#E2D9E5]">
                  Ranked evidence with relevance & confidence
                </p>
              </div>
              <Database className="h-4 w-4 text-[#D4C3C7]" strokeWidth={1.5} />
            </div>

            <div className="mt-4 max-h-[320px] overflow-y-auto pr-1" data-swipe-ignore="true">
              {retrieved.map((item, idx) => (
                <div key={item.event_id}>
                  <button
                    type="button"
                    onClick={() => {
                      setWaveFilter('All')
                      setTypeFilter('All')
                      setHighlightedEventId(item.event_id)
                    }}
                    className={`group relative w-full rounded-xl px-3 py-3 text-left transition-colors ${
                      highlightedEventId === item.event_id
                        ? 'bg-[#4B135B]/36'
                        : 'hover:bg-[#FCF9FC]/[0.035]'
                    }`}
                  >
                    <span
                      className={`absolute bottom-2.5 left-0 top-2.5 w-[2px] rounded-full bg-[#D4C3C7] transition-opacity ${
                        highlightedEventId === item.event_id
                          ? 'opacity-90'
                          : 'opacity-0 group-hover:opacity-55'
                      }`}
                      aria-hidden="true"
                    />
                    <div className="flex items-center justify-between gap-2 text-[11px]">
                      <span className="tabular-nums font-medium text-[#FCF9FC]">
                        {item.event_id}
                      </span>
                      <span className="tabular-nums text-[#D4C3C7]">
                        {Math.round(item.relevance_score * 100)}%
                        <span className="ml-1 italic text-[#C2B5CA]">· {item.confidence}</span>
                      </span>
                    </div>
                    <div className="mt-0.5 text-[11px] italic text-[#E2D9E5]">
                      {item.reason_tag}
                    </div>
                    <div className="mt-2">
                      <BulletMeter
                        value={item.relevance_score * 100}
                        max={100}
                        color="rgba(112, 43, 124, 0.78)"
                        height={3}
                      />
                    </div>
                  </button>
                  {idx < retrieved.length - 1 && <div className="soft-rule mx-2 opacity-60" />}
                </div>
              ))}
            </div>
          </BentoCard>
        </div>
      </div>
      <PageNextLink
        prev={{ page: 'accounts', label: 'Accounts Ledger' }}
        next={{ page: 'proposals', label: 'Proposals', hint: 'Wave 3 recommendations' }}
      />
    </div>
  )
}
