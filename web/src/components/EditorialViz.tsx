import React, { useState } from 'react'
import { motion } from 'framer-motion'
import type { EventType } from '../types/contracts'

export interface DumbbellRow {
  id: string
  metric: string
  sublabel: string
  baseline: number
  agent: number
  min: number
  max: number
  unit?: string
  higherIsBetter: boolean
  note: string
  dollarNote?: string
}

interface EditorialDumbbellChartProps {
  rows: DumbbellRow[]
}

/**
 * Financial Times / Tufte-inspired connected dumbbell gap chart.
 * Direct-labels every endpoint and delta on whisper-thin calibrated tracks
 * so comparisons read in under two seconds without hovering blindly.
 */
export const EditorialDumbbellChart: React.FC<EditorialDumbbellChartProps> = ({ rows }) => {
  const [hoveredId, setHoveredId] = useState<string | null>(null)

  const toPct = (val: number, min: number, max: number) =>
    Math.max(0, Math.min(100, ((val - min) / (max - min)) * 100))

  return (
    <div className="space-y-1" data-swipe-ignore="true">
      {rows.map((row, idx) => {
        const basePos = toPct(row.baseline, row.min, row.max)
        const agentPos = toPct(row.agent, row.min, row.max)
        const leftPos = Math.min(basePos, agentPos)
        const spanWidth = Math.abs(agentPos - basePos)
        const delta = row.agent - row.baseline
        const improved = row.higherIsBetter ? delta > 0 : delta < 0
        const isHovered = hoveredId === row.id
        const isDimmed = hoveredId !== null && !isHovered

        const tickValues = [
          row.min,
          Math.round((row.min + row.max) / 2),
          row.max,
        ]

        return (
          <div
            key={row.id}
            onMouseEnter={() => setHoveredId(row.id)}
            onMouseLeave={() => setHoveredId(null)}
            className={`group relative rounded-2xl px-3 py-3.5 transition-all duration-300 sm:px-4 ${
              isHovered
                ? 'bg-[#FCF9FC]/[0.038]'
                : isDimmed
                ? 'opacity-45'
                : 'opacity-100'
            }`}
          >
            {/* Left accent hairline on active hover */}
            <span
              className={`absolute bottom-3 left-0 top-3 w-[2px] rounded-full bg-[#D4C3C7] transition-opacity duration-300 ${
                isHovered ? 'opacity-70' : 'opacity-0'
              }`}
              aria-hidden="true"
            />

            <div className="grid grid-cols-1 items-center gap-3 sm:grid-cols-12 sm:gap-5">
              {/* Metric label & orientation hint */}
              <div className="sm:col-span-4">
                <div className="flex items-baseline justify-between gap-2 sm:block">
                  <span className="text-[15px] font-medium text-[#FCF9FC]">
                    {row.metric}
                  </span>
                  <span className="text-[12px] italic text-[#C2B5CA] sm:hidden">
                    {delta > 0 ? '+' : ''}
                    {delta.toFixed(1)} pts
                  </span>
                </div>
                <div className="mt-0.5 text-[12px] italic text-[#C2B5CA]">
                  {row.sublabel}
                </div>
              </div>

              {/* Calibrated track + connected dumbbell bridge */}
              <div className="sm:col-span-6">
                <div className="relative h-10 pt-4">
                  {/* Subtle calibrated tick lines */}
                  {tickValues.map((t) => {
                    const x = toPct(t, row.min, row.max)
                    return (
                      <div
                        key={t}
                        className="absolute top-2 bottom-2 flex flex-col items-center"
                        style={{ left: `${x}%`, transform: 'translateX(-50%)' }}
                        aria-hidden="true"
                      >
                        <div className="h-full w-px bg-[#FCF9FC]/[0.06]" />
                      </div>
                    )
                  })}

                  {/* Main whisper track */}
                  <div className="relative h-[1px] w-full bg-[#FCF9FC]/[0.14]">
                    {/* Animated gap bridge connecting baseline → mock agent */}
                    <motion.div
                      initial={{ scaleX: 0 }}
                      animate={{ scaleX: 1 }}
                      transition={{
                        duration: 0.72,
                        delay: 0.1 + idx * 0.08,
                        ease: [0.16, 1, 0.3, 1],
                      }}
                      className="absolute -top-[1.5px] h-[4px] origin-left rounded-full"
                      style={{
                        left: `${leftPos}%`,
                        width: `${Math.max(spanWidth, 0.6)}%`,
                        background:
                          agentPos >= basePos
                            ? improved
                              ? 'linear-gradient(90deg, rgba(112,43,124,0.55) 0%, rgba(212,195,199,0.88) 100%)'
                              : 'linear-gradient(90deg, rgba(112,43,124,0.45) 0%, rgba(124,110,132,0.55) 100%)'
                            : improved
                            ? 'linear-gradient(90deg, rgba(212,195,199,0.88) 0%, rgba(112,43,124,0.55) 100%)'
                            : 'linear-gradient(90deg, rgba(124,110,132,0.55) 0%, rgba(112,43,124,0.45) 100%)',
                      }}
                    />

                    {/* Baseline hollow dot — label ALWAYS below track so it never collides with mock dot */}
                    <motion.div
                      initial={{ opacity: 0, scale: 0.4 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ duration: 0.42, delay: 0.14 + idx * 0.08 }}
                      className="absolute -top-[6px] h-[13px] w-[13px] -translate-x-1/2 rounded-full border-[2px] border-[#E2D9E5] bg-[#0D0819]"
                      style={{ left: `${basePos}%` }}
                    >
                      <span className="absolute left-1/2 top-4 -translate-x-1/2 whitespace-nowrap tabular-nums text-[12px] font-medium text-[#E2D9E5]">
                        {row.baseline.toFixed(1)}%
                      </span>
                    </motion.div>

                    {/* Memory Agent (mock) filled warm-rim pearl dot — label ALWAYS above track */}
                    <motion.div
                      initial={{ opacity: 0, scale: 0.4 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ duration: 0.48, delay: 0.28 + idx * 0.08 }}
                      className="absolute -top-[7px] h-[15px] w-[15px] -translate-x-1/2 rounded-full border-[2px] border-[#FCF9FC] bg-[#340B01] shadow-[0_0_12px_rgba(244,237,245,0.28)]"
                      style={{ left: `${agentPos}%` }}
                    >
                      <span className="absolute -top-[21px] left-1/2 -translate-x-1/2 whitespace-nowrap tabular-nums text-[12px] font-semibold text-[#FCF9FC]">
                        {row.agent.toFixed(1)}%
                      </span>
                    </motion.div>
                  </div>
                </div>

                {/* Quiet axis scale labels (only on bottom row to reduce clutter) */}
                {idx === rows.length - 1 && (
                  <div className="mt-1.5 flex justify-between text-[11.5px] tabular-nums text-[#C2B5CA]">
                    <span>{row.min}%</span>
                    <span>{Math.round((row.min + row.max) / 2)}%</span>
                    <span>{row.max}%</span>
                  </div>
                )}
              </div>

              {/* Direct delta readout */}
              <div className="hidden text-right sm:col-span-2 sm:block">
                <div
                  className={`tabular-nums text-[16px] font-medium ${
                    improved ? 'text-[#FCF9FC]' : 'text-[#E2D9E5]'
                  }`}
                >
                  {delta > 0 ? '+' : ''}
                  {delta.toFixed(1)}
                  <span className="ml-0.5 text-[12px] font-normal italic text-[#C2B5CA]">
                    pts
                  </span>
                </div>
                <div className="mt-0.5 text-[11.5px] italic text-[#C2B5CA]">
                  {improved ? (row.higherIsBetter ? 'gain' : 'reduction') : 'shift'}
                </div>
              </div>
            </div>

            {/* Subtle editorial note revealed smoothly on hover */}
            <div
              className={`grid transition-all duration-300 ${
                isHovered ? 'grid-rows-[1fr] opacity-100' : 'grid-rows-[0fr] opacity-0'
              }`}
            >
              <div className="overflow-hidden">
                <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-[#FCF9FC]/[0.06] pt-2 text-[11.5px] italic text-[#E2D9E5]">
                  <span>{row.note}</span>
                  {row.dollarNote && (
                    <span className="tabular-nums not-italic text-[#D4C3C7]">
                      {row.dollarNote}
                    </span>
                  )}
                </div>
              </div>
            </div>

            {/* Tapered divider rule between rows */}
            {idx < rows.length - 1 && (
              <div className="soft-rule pointer-events-none absolute bottom-0 left-3 right-3 opacity-70" />
            )}
          </div>
        )
      })}
    </div>
  )
}

/**
 * Tiny Tufte bullet-bar meter rendered inside table cells.
 * Optional targetTick draws a delicate vertical reference threshold.
 */
interface BulletMeterProps {
  value: number
  max: number
  targetTick?: number
  color?: string
  overTargetColor?: string
  height?: number
  className?: string
  title?: string
}

export const BulletMeter: React.FC<BulletMeterProps> = ({
  value,
  max,
  targetTick,
  color = 'rgba(180, 165, 185, 0.55)',
  overTargetColor = 'rgba(212, 195, 199, 0.85)',
  height = 4,
  className = '',
  title,
}) => {
  const pct = Math.max(0, Math.min(100, (value / max) * 100))
  const tickPct = targetTick !== undefined ? Math.max(0, Math.min(100, (targetTick / max) * 100)) : null
  const isOver = targetTick !== undefined && value > targetTick

  return (
    <div
      title={title}
      className={`relative w-full overflow-visible rounded-full bg-[#FCF9FC]/[0.08] ${className}`}
      style={{ height }}
    >
      <div
        className="h-full rounded-full transition-all duration-500"
        style={{
          width: `${pct}%`,
          backgroundColor: isOver ? overTargetColor : color,
        }}
      />
      {tickPct !== null && (
        <span
          className="pointer-events-none absolute -top-[3px] w-[1.5px] rounded-full bg-[#FCF9FC]/65"
          style={{ left: `${tickPct}%`, height: height + 6 }}
          aria-hidden="true"
        />
      )}
    </div>
  )
}

const EVENT_DOT_STYLE: Record<EventType, { color: string; label: string }> = {
  increase_accepted: { color: '#D4C3C7', label: 'Accepted' },
  increase_held: { color: '#702B7C', label: 'Held' },
  trade_agreed: { color: '#A383AC', label: 'Trade agreed' },
  pushback: { color: '#8C6268', label: 'Pushback' },
  exception_granted: { color: '#5A1B14', label: 'Exception granted' },
  account_lost: { color: '#7B3438', label: 'Account lost' },
}

/**
 * Compact chronological sequence of dots showing an account's real W1–W2 memory trail
 * right inside a table row. Pure data-ink encoding — hover reveals event details.
 */
interface HistoryDotSparklineProps {
  events: Array<{
    event_id: string
    wave: number
    event_type: EventType
    final_increase_pct: number | null
  }>
}

export const HistoryDotSparkline: React.FC<HistoryDotSparklineProps> = ({ events }) => {
  if (events.length === 0) {
    return <span className="text-[11px] italic text-[#C2B5CA]">—</span>
  }
  const ordered = [...events].slice(-7)
  return (
    <div className="inline-flex items-center gap-[5px]" aria-label={`${events.length} historical events`}>
      {ordered.map((ev, i) => {
        const meta = EVENT_DOT_STYLE[ev.event_type]
        return (
          <React.Fragment key={ev.event_id}>
            {i > 0 && ordered[i - 1].wave !== ev.wave && (
              <span className="mx-[1px] h-2.5 w-px bg-[#FCF9FC]/18" aria-hidden="true" />
            )}
            <span
              title={`W${ev.wave} · ${meta.label}${ev.final_increase_pct !== null ? ` (${ev.final_increase_pct.toFixed(1)}%)` : ''}`}
              className="h-[7px] w-[7px] rounded-full transition-transform duration-200 hover:scale-150"
              style={{
                backgroundColor: meta.color,
                boxShadow:
                  ev.event_type === 'exception_granted'
                    ? '0 0 0 1px rgba(212,195,199,0.5)'
                    : undefined,
              }}
            />
          </React.Fragment>
        )
      })}
    </div>
  )
}

/**
 * Tiny calibrated gauge scale (0–100) with subtle tick marks and a luminous needle dot.
 */
interface CalibratedGaugeProps {
  score: number
  label: string
}

export const CalibratedGauge: React.FC<CalibratedGaugeProps> = ({ score, label }) => {
  const clamped = Math.max(0, Math.min(100, score))
  return (
    <div className="space-y-1.5">
      <div className="relative h-5 flex items-center">
        {/* Track segments */}
        <div className="h-[3px] w-full rounded-full bg-gradient-to-r from-[#702B7C]/55 via-[#58223D]/60 to-[#340B01]/85" />
        {/* Quarter ticks */}
        {[0, 25, 50, 75, 100].map((t) => (
          <span
            key={t}
            className="pointer-events-none absolute top-1/2 h-2.5 w-px -translate-y-1/2 bg-[#FCF9FC]/22"
            style={{ left: `${t}%` }}
            aria-hidden="true"
          />
        ))}
        {/* Position pearl needle */}
        <motion.span
          initial={{ left: '0%' }}
          animate={{ left: `${clamped}%` }}
          transition={{ duration: 0.72, ease: [0.16, 1, 0.3, 1] }}
          className="absolute top-1/2 h-3.5 w-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-[2px] border-[#FCF9FC] bg-[#160D25] shadow-[0_0_12px_rgba(244,237,245,0.4)]"
          title={`${label}: ${clamped}/100`}
        />
      </div>
      <div className="flex justify-between text-[11.5px] tabular-nums text-[#C2B5CA]">
        <span>0 · resilient</span>
        <span>50</span>
        <span>100 · sensitive</span>
      </div>
    </div>
  )
}
