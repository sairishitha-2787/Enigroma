import React, { useMemo, useState } from 'react'
import {
  IconSortDesc as ArrowDown,
  IconSortAsc as ArrowUp,
  IconSortNeutral as ArrowUpDown,
  IconArrowUpRight as ArrowUpRight,
  IconChevronLeft as ChevronLeft,
  IconChevronRight as ChevronRight,
  IconInfo as Info,
  IconSearch as Search,
} from '../components/Icons'
import { useApp } from '../context/AppContext'
import { formatCurrency, formatDate } from '../data/store'
import { BentoCard } from '../components/BentoCard'
import { StatusBadge } from '../components/StatusBadge'
import { BulletMeter, HistoryDotSparkline } from '../components/EditorialViz'
import { PageNextLink } from '../components/PageNextLink'
import type { ObservedBehaviour, Segment } from '../types/contracts'

type SortKey =
  | 'account_id'
  | 'account_name'
  | 'segment'
  | 'annual_spend'
  | 'starting_discount_pct'
  | 'contract_end_date'
  | 'observed_behaviour'

const PAGE_SIZE = 12

export const AccountsPage: React.FC = () => {
  const { accounts, events, navigateTo } = useApp()

  const [search, setSearch] = useState('')
  const [segmentFilter, setSegmentFilter] = useState<Segment | 'All'>('All')
  const [behaviourFilter, setBehaviourFilter] = useState<ObservedBehaviour | 'All'>('All')
  const [sortKey, setSortKey] = useState<SortKey>('account_id')
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc')
  const [page, setPage] = useState(1)

  const segments: Array<Segment | 'All'> = ['All', 'SMB', 'Mid-market', 'Enterprise']
  const behaviours: Array<ObservedBehaviour | 'All'> = [
    'All',
    'Quiet Renewal',
    'Concession Seeker',
    'Value Inquiry',
    'Firm-Hold Tested',
    'Churned',
  ]

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    const list = accounts.filter((a) => {
      if (segmentFilter !== 'All' && a.segment !== segmentFilter) return false
      if (behaviourFilter !== 'All' && a.observed_behaviour !== behaviourFilter) return false
      if (q) {
        return (
          a.account_id.toLowerCase().includes(q) ||
          a.account_name.toLowerCase().includes(q) ||
          a.segment.toLowerCase().includes(q)
        )
      }
      return true
    })

    list.sort((a, b) => {
      let cmp = 0
      const va = a[sortKey]
      const vb = b[sortKey]
      if (typeof va === 'number' && typeof vb === 'number') {
        cmp = va - vb
      } else {
        cmp = String(va).localeCompare(String(vb))
      }
      return sortDir === 'asc' ? cmp : -cmp
    })

    return list
  }, [accounts, search, segmentFilter, behaviourFilter, sortKey, sortDir])

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE))
  const safePage = Math.min(page, totalPages)
  const pagedRows = useMemo(
    () => filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE),
    [filtered, safePage]
  )

  const totalSpend = useMemo(
    () => filtered.reduce((acc, a) => acc + a.annual_spend, 0),
    [filtered]
  )

  const avgDiscount = useMemo(() => {
    if (filtered.length === 0) return 0
    return filtered.reduce((acc, a) => acc + a.starting_discount_pct, 0) / filtered.length
  }, [filtered])

  const portfolioAvgDiscount = useMemo(() => {
    if (accounts.length === 0) return 0
    return accounts.reduce((acc, a) => acc + a.starting_discount_pct, 0) / accounts.length
  }, [accounts])

  const maxSpend = useMemo(
    () => Math.max(1, ...accounts.map((a) => a.annual_spend)),
    [accounts]
  )

  const eventsByAccount = useMemo(() => {
    const map = new Map<string, typeof events>()
    for (const ev of events) {
      const list = map.get(ev.account_id)
      if (list) list.push(ev)
      else map.set(ev.account_id, [ev])
    }
    return map
  }, [events])

  const segmentSpendShares = useMemo(() => {
    const total = totalSpend || 1
    const defs: Array<{ seg: Segment; color: string }> = [
      { seg: 'Enterprise', color: '#D4C3C7' },
      { seg: 'Mid-market', color: '#702B7C' },
      { seg: 'SMB', color: '#4B135B' },
    ]
    return defs.map(({ seg, color }) => {
      const spend = filtered
        .filter((a) => a.segment === seg)
        .reduce((acc, a) => acc + a.annual_spend, 0)
      return { seg, color, spend, pct: (spend / total) * 100 }
    })
  }, [filtered, totalSpend])

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortKey(key)
      setSortDir(key === 'annual_spend' ? 'desc' : 'asc')
    }
    setPage(1)
  }

  const SortIcon = ({ col }: { col: SortKey }) => {
    if (sortKey !== col) return <ArrowUpDown className="h-3 w-3 opacity-45" strokeWidth={1.6} />
    return sortDir === 'asc' ? (
      <ArrowUp className="h-3 w-3 text-[#D4C3C7]" strokeWidth={1.8} />
    ) : (
      <ArrowDown className="h-3 w-3 text-[#D4C3C7]" strokeWidth={1.8} />
    )
  }

  const behaviourTone = (b: ObservedBehaviour) => {
    switch (b) {
      case 'Churned':
        return 'lost' as const
      case 'Firm-Hold Tested':
        return 'hold' as const
      case 'Value Inquiry':
        return 'trade' as const
      case 'Concession Seeker':
        return 'pending' as const
      default:
        return 'muted' as const
    }
  }

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-4xl font-normal tracking-tight text-[#FCF9FC] sm:text-[2.65rem]">
            Accounts
          </h1>
          <p className="mt-1.5 max-w-xl text-sm italic text-[#E2D9E5] sm:text-base">
            60 synthetic accounts. Click any row to open its memory timeline.
          </p>
        </div>

        <div className="inline-flex items-center gap-2 self-start rounded-full bg-[#FCF9FC]/[0.04] shadow-[inset_0_1px_0_rgba(244,237,245,0.06)] px-3.5 py-1.5 text-xs text-[#E2D9E5]">
          <Info className="h-3.5 w-3.5 shrink-0 text-[#D4C3C7]" strokeWidth={1.6} />
          <span>Behaviour inferred from W1–2 history</span>
        </div>
      </div>

      {/* Open-canvas summary & interactive segment quick-tally (replaces 3 rigid boxes) */}
      <div className="flex flex-wrap items-end justify-between gap-6 py-2">
        <div className="flex flex-wrap items-baseline gap-x-8 gap-y-3">
          <div>
            <div className="text-xs italic text-[#E2D9E5]">In view</div>
            <div className="mt-0.5 tabular-nums text-3xl font-normal text-[#FCF9FC]">
              {filtered.length}
              <span className="ml-1.5 text-sm italic text-[#C2B5CA]">/ {accounts.length}</span>
            </div>
          </div>
          <div>
            <div className="text-xs italic text-[#E2D9E5]">Annual spend</div>
            <div className="mt-0.5 tabular-nums text-2xl font-normal text-[#FCF9FC]">
              {formatCurrency(totalSpend, true)}
            </div>
          </div>
          <div>
            <div className="text-xs italic text-[#E2D9E5]">Avg discount</div>
            <div className="mt-0.5 tabular-nums text-2xl font-normal text-[#D4C3C7]">
              {avgDiscount.toFixed(1)}%
            </div>
          </div>
        </div>

        {/* Clickable segment tally for instant filtering */}
        <div
          data-tour="accounts-segments"
          className="flex flex-wrap items-center gap-4 text-xs"
          data-swipe-ignore="true"
        >
          {(['SMB', 'Mid-market', 'Enterprise'] as const).map((seg) => {
            const count = accounts.filter((a) => a.segment === seg).length
            const active = segmentFilter === seg
            return (
              <button
                key={seg}
                type="button"
                onClick={() => {
                  setSegmentFilter(active ? 'All' : seg)
                  setPage(1)
                }}
                className={`pb-0.5 transition-colors ${
                  active
                    ? 'border-b border-[#D4C3C7]/70 text-[#FCF9FC]'
                    : 'text-[#C2B5CA] hover:text-[#FCF9FC]'
                }`}
              >
                {seg} <span className="tabular-nums opacity-75">· {count}</span>
              </button>
            )
          })}
        </div>
      </div>

      {/* Whisper-thin spend concentration composition bar (live with filters) */}
      <div className="space-y-1.5">
        <div className="flex h-[3px] w-full overflow-hidden rounded-full bg-[#FCF9FC]/[0.06]">
          {segmentSpendShares.map((s) =>
            s.pct > 0 ? (
              <div
                key={s.seg}
                style={{ width: `${s.pct}%`, backgroundColor: s.color }}
                className="h-full transition-all duration-500"
                title={`${s.seg}: ${formatCurrency(s.spend, true)} (${s.pct.toFixed(0)}%)`}
              />
            ) : null
          )}
        </div>
        <div className="flex flex-wrap items-center justify-between gap-2 text-[10.5px] italic text-[#C2B5CA]">
          <span>
            Portfolio spend mix in view ·{' '}
            {segmentSpendShares
              .filter((s) => s.pct > 0)
              .map((s) => `${s.seg} ${s.pct.toFixed(0)}%`)
              .join(' · ')}
          </span>
          <span className="tabular-nums">
            Discount ticks mark {portfolioAvgDiscount.toFixed(1)}% portfolio avg
          </span>
        </div>
      </div>

      <div className="soft-rule" />

      {/* DOMINANT COMPONENT: Searchable, filterable, sortable, paginated 60-account table */}
      <BentoCard dominant dataTour="accounts-table" className="overflow-hidden p-0 sm:p-0">
        {/* Controls Toolbar */}
        <div
          className="flex flex-col gap-3 border-b border-[#FCF9FC]/10 p-5 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between"
          data-swipe-ignore="true"
        >
          <div className="relative w-full sm:max-w-xs">
            <Search
              className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[#C2B5CA]"
              strokeWidth={1.6}
            />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value)
                setPage(1)
              }}
              placeholder="Search ID, account name, segment..."
              className="w-full rounded-full bg-[#0D0819]/58 shadow-[inset_0_1px_0_rgba(244,237,245,0.06)] py-2.5 pl-10 pr-4 text-sm text-[#FCF9FC] placeholder-[#C2B5CA] transition-colors focus:border-[#340B01]/65 focus:outline-none"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <label className="sr-only" htmlFor="segment-filter">
              Filter by segment
            </label>
            <select
              id="segment-filter"
              value={segmentFilter}
              onChange={(e) => {
                setSegmentFilter(e.target.value as Segment | 'All')
                setPage(1)
              }}
              className="rounded-full bg-[#0D0819]/62 shadow-[inset_0_1px_0_rgba(244,237,245,0.06)] px-3.5 py-2.5 text-sm text-[#FCF9FC] focus:border-[#340B01]/65 focus:outline-none"
            >
              {segments.map((s) => (
                <option key={s} value={s} className="bg-[#0D0819]">
                  {s === 'All' ? 'All segments' : s}
                </option>
              ))}
            </select>

            <label className="sr-only" htmlFor="behaviour-filter">
              Filter by negotiation behaviour
            </label>
            <select
              id="behaviour-filter"
              value={behaviourFilter}
              onChange={(e) => {
                setBehaviourFilter(e.target.value as ObservedBehaviour | 'All')
                setPage(1)
              }}
              className="rounded-full bg-[#0D0819]/62 shadow-[inset_0_1px_0_rgba(244,237,245,0.06)] px-3.5 py-2.5 text-sm text-[#FCF9FC] focus:border-[#340B01]/65 focus:outline-none"
            >
              {behaviours.map((b) => (
                <option key={b} value={b} className="bg-[#0D0819]">
                  {b === 'All' ? 'All behaviours' : b}
                </option>
              ))}
            </select>

            {(search || segmentFilter !== 'All' || behaviourFilter !== 'All') && (
              <button
                type="button"
                onClick={() => {
                  setSearch('')
                  setSegmentFilter('All')
                  setBehaviourFilter('All')
                  setPage(1)
                }}
                className="rounded-xl bg-[#270205]/55 shadow-[inset_0_1px_0_rgba(244,237,245,0.06)] px-3 py-2 text-xs text-[#D4C3C7] transition-colors hover:bg-[#270205]/25"
              >
                Reset
              </button>
            )}
          </div>
        </div>

        {/* Mobile scroll affordance */}
        <div className="flex items-center justify-end border-b border-[#702B7C]/18 px-5 py-1.5 text-[11px] italic text-[#C2B5CA] md:hidden">
          Swipe table horizontally to view all columns →
        </div>

        {/* Scrollable table container */}
        <div className="overflow-x-auto" data-swipe-ignore="true">
          <table className="w-full min-w-[940px] border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-[#FCF9FC]/20 text-[12px] italic tracking-wide text-[#E2D9E5]">
                {[
                  { key: 'account_id' as SortKey, label: 'ID', align: 'left' },
                  { key: 'account_name' as SortKey, label: 'Account', align: 'left' },
                  { key: 'segment' as SortKey, label: 'Segment', align: 'left' },
                  { key: 'annual_spend' as SortKey, label: 'Annual Spend', align: 'right' },
                  { key: 'starting_discount_pct' as SortKey, label: 'Discount', align: 'right' },
                  { key: 'contract_end_date' as SortKey, label: 'Renewal', align: 'right' },
                  { key: 'observed_behaviour' as SortKey, label: 'Behaviour', align: 'left' },
                ].map((col) => (
                  <th
                    key={col.key}
                    className={`px-4 py-3.5 font-normal first:pl-5 ${
                      col.align === 'right' ? 'text-right' : 'text-left'
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => handleSort(col.key)}
                      className={`inline-flex items-center gap-1 transition-colors hover:text-[#FCF9FC] ${
                        sortKey === col.key
                          ? 'border-b border-[#D4C3C7]/60 pb-0.5 text-[#FCF9FC]'
                          : ''
                      }`}
                    >
                      <span>{col.label}</span>
                      <SortIcon col={col.key} />
                    </button>
                  </th>
                ))}
                <th className="px-4 py-3.5 font-normal">W1 | W2 Trail</th>
                <th className="px-5 py-3.5 text-right font-normal">Dossier</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#FCF9FC]/[0.045]">
              {pagedRows.length === 0 ? (
                <tr>
                  <td colSpan={9} className="px-5 py-16 text-center">
                    <p className="text-base text-[#FCF9FC]">Nothing here just yet</p>
                    <p className="mt-1.5 text-xs italic text-[#E2D9E5]">
                      No accounts match that search or filter combination. Try loosening your criteria.
                    </p>
                    <button
                      type="button"
                      onClick={() => {
                        setSearch('')
                        setSegmentFilter('All')
                        setBehaviourFilter('All')
                        setPage(1)
                      }}
                      className="mt-4 rounded-full bg-[#FCF9FC]/[0.08] px-4 py-1.5 text-xs text-[#FCF9FC] transition-colors hover:bg-[#FCF9FC]/[0.14]"
                    >
                      Show all 60 accounts
                    </button>
                  </td>
                </tr>
              ) : (
                pagedRows.map((acc) => {
                  const accEvents = eventsByAccount.get(acc.account_id) ?? []
                  return (
                    <tr
                      key={acc.account_id}
                      onClick={() => navigateTo('memory', { accountId: acc.account_id })}
                      className="group cursor-pointer transition-colors hover:bg-[#FCF9FC]/[0.035]"
                    >
                      <td className="relative py-3.5 pl-5 pr-4 tabular-nums font-medium text-[#FCF9FC]">
                        <span
                          className="absolute bottom-2.5 left-0 top-2.5 w-[2px] rounded-full bg-[#D4C3C7] opacity-0 transition-opacity duration-200 group-hover:opacity-80"
                          aria-hidden="true"
                        />
                        {acc.account_id}
                      </td>
                      <td className="px-4 py-3.5 text-[#FCF9FC]">
                        <div className="leading-snug text-[14.5px]">{acc.account_name}</div>
                        <div className="text-[11.5px] italic text-[#C2B5CA]">
                          {acc.tenure_years} yr tenure · {acc.support_tickets_12m} tickets
                        </div>
                      </td>
                      <td className="px-4 py-3.5 text-xs text-[#E2D9E5]">{acc.segment}</td>
                      <td className="px-4 py-3.5 text-right">
                        <div className="tabular-nums text-[#FCF9FC]">
                          {formatCurrency(acc.annual_spend)}
                        </div>
                        <div className="mt-1 ml-auto w-20">
                          <BulletMeter
                            value={acc.annual_spend}
                            max={maxSpend}
                            color="rgba(189, 170, 189, 0.42)"
                            height={2.5}
                          />
                        </div>
                      </td>
                      <td className="px-4 py-3.5 text-right">
                        <div className="tabular-nums text-xs text-[#E2D9E5]">
                          {acc.starting_discount_pct.toFixed(1)}%
                        </div>
                        <div className="mt-1.5 ml-auto w-16">
                          <BulletMeter
                            value={acc.starting_discount_pct}
                            max={25}
                            targetTick={portfolioAvgDiscount}
                            color="rgba(112, 43, 124, 0.72)"
                            overTargetColor="rgba(212, 195, 199, 0.78)"
                            height={3}
                            title={`${acc.starting_discount_pct.toFixed(1)}% vs ${portfolioAvgDiscount.toFixed(1)}% portfolio avg`}
                          />
                        </div>
                      </td>
                      <td className="px-4 py-3.5 text-right tabular-nums text-xs text-[#E2D9E5]">
                        {formatDate(acc.contract_end_date)}
                      </td>
                      <td className="px-4 py-3.5">
                        <StatusBadge
                          label={acc.observed_behaviour}
                          tone={behaviourTone(acc.observed_behaviour)}
                          compact
                        />
                      </td>
                      <td className="px-4 py-3.5">
                        <HistoryDotSparkline events={accEvents} />
                      </td>
                      <td className="px-5 py-3.5 text-right">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation()
                            navigateTo('memory', { accountId: acc.account_id })
                          }}
                          className="btn-seamless inline-flex items-center gap-1 px-3.5 py-1.5 text-[12.5px] font-medium text-[#FCF9FC]"
                        >
                          <span>Memory</span>
                          <ArrowUpRight className="h-3.5 w-3.5" strokeWidth={1.8} />
                        </button>
                      </td>
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Footer */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#FCF9FC]/8 px-5 py-3.5 text-xs text-[#E2D9E5]">
          <span className="tabular-nums">
            Showing {filtered.length === 0 ? 0 : (safePage - 1) * PAGE_SIZE + 1}–
            {Math.min(safePage * PAGE_SIZE, filtered.length)} of {filtered.length} accounts
          </span>

          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={safePage <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#0D0819]/48 shadow-[inset_0_1px_0_rgba(244,237,245,0.06)] text-[#E2D9E5] transition-colors hover:shadow-[inset_0_1px_0_rgba(244,237,245,0.16)] hover:text-[#FCF9FC] disabled:cursor-not-allowed disabled:opacity-35"
              aria-label="Previous page"
            >
              <ChevronLeft className="h-4 w-4" strokeWidth={1.6} />
            </button>
            <span className="tabular-nums px-2 text-[#FCF9FC]">
              Page {safePage} of {totalPages}
            </span>
            <button
              type="button"
              disabled={safePage >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#0D0819]/48 shadow-[inset_0_1px_0_rgba(244,237,245,0.06)] text-[#E2D9E5] transition-colors hover:shadow-[inset_0_1px_0_rgba(244,237,245,0.16)] hover:text-[#FCF9FC] disabled:cursor-not-allowed disabled:opacity-35"
              aria-label="Next page"
            >
              <ChevronRight className="h-4 w-4" strokeWidth={1.6} />
            </button>
          </div>
        </div>
      </BentoCard>
      <PageNextLink
        prev={{ page: 'overview', label: 'Overview' }}
        next={{ page: 'memory', label: 'Account Memory', hint: 'Evidence dossiers' }}
      />
    </div>
  )
}
