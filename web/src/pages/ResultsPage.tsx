import React, { useMemo, useState } from 'react'
import {
  ResponsiveContainer,
  ComposedChart,
  Line,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
  Label,
} from 'recharts'
import {
  IconDiamondAlert as AlertCircle,
  IconInfo as Info,
  IconTrendUp as TrendingUp,
} from '../components/Icons'
import {
  BASELINE_METRICS,
  MEMORY_PLACEHOLDER_METRICS,
  formatCurrency,
} from '../data/store'
import { BentoCard } from '../components/BentoCard'
import { BulletMeter } from '../components/EditorialViz'
import { PageNextLink } from '../components/PageNextLink'

type ChartLens = 'realization' | 'exception' | 'collected'

interface WaveTooltipProps {
  active?: boolean
  payload?: Array<{
    name?: string
    value?: number | [number, number]
    dataKey?: string
    color?: string
  }>
  label?: string
  lens: ChartLens
}

const formatMetricVal = (v: number, lens: ChartLens) => {
  if (lens === 'collected') return formatCurrency(v)
  return `${v.toFixed(1)}%`
}

const WaveTooltip: React.FC<WaveTooltipProps> = ({ active, payload, label, lens }) => {
  if (!active || !payload?.length) return null
  const series = payload.filter(
    (entry) => entry.dataKey === 'Baseline' || entry.dataKey === 'Memory Agent (Mock)'
  )
  return (
    <div className="rounded-2xl bg-[#0D0819]/95 px-4 py-3 text-xs shadow-[0_20px_50px_rgba(0,0,0,0.6),inset_0_1px_0_rgba(244,237,245,0.14)] backdrop-blur-xl">
      <div className="text-[12.5px] font-medium text-[#FCF9FC]">{label}</div>
      <div className="mt-2 space-y-1.5">
        {series.map((entry) => (
          <div key={entry.dataKey} className="flex items-center justify-between gap-5">
            <span className="flex items-center gap-2 text-[#E2D9E5]">
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{
                  backgroundColor: entry.dataKey === 'Baseline' ? '#0D0819' : '#340B01',
                  border:
                    entry.dataKey === 'Baseline'
                      ? '1.8px solid #BDAABD'
                      : '1.8px solid #FCF9FC',
                }}
              />
              {entry.dataKey}
            </span>
            <span className="tabular-nums font-medium text-[#FCF9FC]">
              {formatMetricVal(Number(entry.value), lens)}
            </span>
          </div>
        ))}
      </div>
      {series.length === 2 && (
        <div className="mt-2 border-t border-[#FCF9FC]/10 pt-1.5 flex items-center justify-between gap-4 text-[11px] italic text-[#D4C3C7]">
          <span>Spread</span>
          <span className="tabular-nums not-italic">
            {(() => {
              const d = Number(series[1].value) - Number(series[0].value)
              if (lens === 'collected') {
                return `${d >= 0 ? '+' : ''}${formatCurrency(d, true)}`
              }
              return `${d >= 0 ? '+' : ''}${d.toFixed(1)} pts`
            })()}
          </span>
        </div>
      )}
      <PageNextLink
        prev={{ page: 'approvals', label: 'Approvals & Audit' }}
        next={{ page: 'overview', label: 'Overview', hint: 'Portfolio summary' }}
      />
    </div>
  )
}

interface EndpointLabelProps {
  x?: number
  y?: number
  index?: number
  value?: number
  lens: ChartLens
  series: 'baseline' | 'mock'
  offsetY?: number
}

const EndpointLabel: React.FC<EndpointLabelProps> = ({
  x = 0,
  y = 0,
  index = 0,
  value = 0,
  lens,
  series,
  offsetY = 0,
}) => {
  if (index !== 2) return null
  const text = lens === 'collected' ? formatCurrency(value, true) : `${value.toFixed(1)}%`
  const prefix = series === 'mock' ? 'Mock ' : 'Base '
  return (
    <g transform={`translate(${x + 12}, ${y + offsetY})`}>
      <text
        fill={series === 'mock' ? '#FCF9FC' : '#E2D9E5'}
        fontSize={12}
        fontFamily="Lora, Georgia, serif"
        dominantBaseline="central"
      >
        <tspan fontStyle="italic" opacity={0.78}>
          {prefix}
        </tspan>
        <tspan fontWeight={series === 'mock' ? 600 : 400}>{text}</tspan>
      </text>
    </g>
  )
}

export const ResultsPage: React.FC = () => {
  const [showPlaceholder, setShowPlaceholder] = useState(true)
  const [lens, setLens] = useState<ChartLens>('realization')

  const chartData = useMemo(() => {
    return [0, 1, 2].map((i) => {
      const b = BASELINE_METRICS.waves[i]
      const m = MEMORY_PLACEHOLDER_METRICS.waves[i]
      if (lens === 'exception') {
        const bv = Number((b.exception_rate * 100).toFixed(1))
        const mv = Number((m.exception_rate * 100).toFixed(1))
        return {
          wave: `Wave ${b.wave}`,
          Baseline: bv,
          'Memory Agent (Mock)': mv,
          spread: [Math.min(bv, mv), Math.max(bv, mv)],
        }
      }
      if (lens === 'collected') {
        const bv = Math.round(b.increase_collected)
        const mv = Math.round(m.increase_collected)
        return {
          wave: `Wave ${b.wave}`,
          Baseline: bv,
          'Memory Agent (Mock)': mv,
          spread: [Math.min(bv, mv), Math.max(bv, mv)],
        }
      }
      const bv = Number((b.realization_rate * 100).toFixed(1))
      const mv = Number((m.realization_rate * 100).toFixed(1))
      return {
        wave: `Wave ${b.wave}`,
        Baseline: bv,
        'Memory Agent (Mock)': mv,
        spread: [Math.min(bv, mv), Math.max(bv, mv)],
      }
    })
  }, [lens])

  const b3 = BASELINE_METRICS.waves[2]
  const m3 = MEMORY_PLACEHOLDER_METRICS.waves[2]
  const deltaPts = (m3.realization_rate - b3.realization_rate) * 100
  const excDeltaPts = (m3.exception_rate - b3.exception_rate) * 100
  const tradeDeltaPts = (m3.trade_rate - b3.trade_rate) * 100
  const revDelta = m3.revenue_retained - b3.revenue_retained
  const totalBaseLost = BASELINE_METRICS.waves.reduce((acc, w) => acc + w.accounts_lost, 0)

  const lensCopy: Record<ChartLens, { headline: string; sub: string; domain: [number, number]; refValue: number; refLabel: string }> = {
    realization: {
      headline: 'Wave 3 realization diverges sharply once prior outcomes inform negotiation',
      sub: 'Share of the intended 8.0% price increase collected in each annual wave.',
      domain: [65, 102],
      refValue: 100,
      refLabel: '100% of intended 8.0% increase',
    },
    exception: {
      headline: 'Blanket exceptions climb under baseline policy but drop to zero in mock W3',
      sub: 'Percentage of pushbacks answered with a 3.0 pt price concession instead of a hold or trade.',
      domain: [0, 75],
      refValue: 0,
      refLabel: 'Zero blanket exceptions',
    },
    collected: {
      headline: 'Incremental revenue collected from the 8.0% increase across all three waves',
      sub: 'Actual dollars captured vs Wave 3 intended uplift ceiling.',
      domain: [700000, 1320000],
      refValue: Math.round(b3.increase_intended),
      refLabel: `W3 target ${formatCurrency(b3.increase_intended, true)}`,
    },
  }

  const activeLens = lensCopy[lens]

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-4xl font-normal tracking-tight text-[#FCF9FC] sm:text-[2.65rem]">
            Results
          </h1>
          <p className="mt-1.5 max-w-2xl text-sm italic text-[#E2D9E5] sm:text-base">
            Progression across Wave 1, Wave 2, and Wave 3 (seed {BASELINE_METRICS.seed}, 8.0% announced increase).
          </p>
        </div>

        <label className="inline-flex cursor-pointer items-center gap-2.5 self-start rounded-full bg-[#FCF9FC]/[0.055] px-4 py-2 text-xs text-[#FCF9FC] shadow-[inset_0_1px_0_rgba(244,237,245,0.08)]">
          <input
            type="checkbox"
            checked={showPlaceholder}
            onChange={(e) => setShowPlaceholder(e.target.checked)}
            className="accent-[#340B01]"
          />
          <span>Show Wave 3 mock placeholder line</span>
        </label>
      </div>

      {/* Single concise honesty banner */}
      <div className="flex items-center gap-3 rounded-2xl bg-[#270205]/38 px-4 py-2.5 text-xs text-[#E2D9E5] shadow-[inset_0_1px_0_rgba(244,237,245,0.06)]">
        <AlertCircle className="h-4 w-4 shrink-0 text-[#D4C3C7]" strokeWidth={1.6} />
        <span>
          <strong className="text-[#FCF9FC]">Baseline</strong> is synthetic simulator output.{' '}
          <strong className="text-[#FCF9FC]">Memory Agent (Mock)</strong> is placeholder data from{' '}
          <code className="text-[#D4C3C7]">data/mock/metrics.json</code>, not an evaluation result.
        </span>
      </div>

      {/* Open-canvas editorial scoreboard */}
      <div className="flex flex-wrap items-end justify-between gap-8 py-3">
        <div className="flex flex-wrap items-baseline gap-x-10 gap-y-4">
          <div>
            <div className="text-xs italic text-[#E2D9E5]">Exception rate · W3 baseline</div>
            <div className="mt-0.5 tabular-nums text-4xl font-normal text-[#FCF9FC]">
              {(b3.exception_rate * 100).toFixed(1)}%
            </div>
            {showPlaceholder && (
              <div className="mt-0.5 text-xs italic text-[#D4C3C7]">
                Mock placeholder: {(m3.exception_rate * 100).toFixed(1)}%
              </div>
            )}
          </div>

          <div>
            <div className="text-xs italic text-[#E2D9E5]">Accounts lost</div>
            <div className="mt-0.5 flex items-baseline gap-2">
              <span className="tabular-nums text-4xl font-normal text-[#FCF9FC]">
                {totalBaseLost}
              </span>
              <span className="text-xs italic text-[#C2B5CA]">
                in W1–2 ({b3.accounts_lost} in W3)
              </span>
            </div>
          </div>

          <div>
            <div className="flex items-center gap-2 text-xs italic text-[#E2D9E5]">
              <span>Delta vs baseline</span>
              <TrendingUp className="h-3.5 w-3.5 text-[#D4C3C7]" />
            </div>
            <div className="mt-0.5 tabular-nums text-4xl font-normal text-[#D4C3C7]">
              {showPlaceholder ? `+${deltaPts.toFixed(1)} pts` : 'Pending'}
            </div>
          </div>
        </div>

        <span className="font-annotation text-[#C2B5CA]/85">seed {BASELINE_METRICS.seed}</span>
      </div>

      <div className="soft-rule" />

      {/* Main Bento Grid: Dominant Trajectory Chart + Experiment Summary */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* DOMINANT COMPONENT: Divergence Slope / Area Trajectory Chart */}
        <BentoCard dominant dataTour="results-chart" className="lg:col-span-8">
          <div className="mb-4 flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
            <div className="max-w-xl">
              <h2 className="text-[1.35rem] font-normal leading-snug tracking-tight text-[#FCF9FC]">
                {activeLens.headline}
              </h2>
              <p className="mt-1 text-xs italic text-[#E2D9E5]">{activeLens.sub}</p>
            </div>

            {/* Seamless underline metric lens switcher */}
            <div
              data-tour="results-lenses"
              className="flex shrink-0 items-center gap-4 border-b border-[#FCF9FC]/[0.08] text-xs"
              data-swipe-ignore="true"
            >
              {(
                [
                  { id: 'realization', label: 'Realization' },
                  { id: 'exception', label: 'Exceptions' },
                  { id: 'collected', label: 'Collected $' },
                ] as const
              ).map(({ id, label }) => (
                <button
                  key={id}
                  type="button"
                  onClick={() => setLens(id)}
                  className={`pb-2 transition-colors ${
                    lens === id
                      ? 'border-b border-[#D4C3C7] font-medium text-[#FCF9FC]'
                      : 'text-[#C2B5CA] hover:text-[#FCF9FC]'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          <div className="mb-3 flex flex-wrap items-center gap-5 text-[11.5px] text-[#E2D9E5]">
            <span className="flex items-center gap-2">
              <span className="h-2.5 w-2.5 rounded-full border-[1.8px] border-[#BDAABD] bg-[#0D0819]" />
              Baseline (simulator)
            </span>
            {showPlaceholder && (
              <>
                <span className="flex items-center gap-2">
                  <span className="h-2.5 w-2.5 rounded-full border-[1.8px] border-[#FCF9FC] bg-[#340B01]" />
                  Memory Agent (mock)
                </span>
                <span className="flex items-center gap-2 italic text-[#C2B5CA]">
                  <span className="h-2.5 w-4 rounded-sm bg-gradient-to-r from-[#702B7C]/25 to-[#D4C3C7]/25" />
                  Shaded divergence gap
                </span>
              </>
            )}
          </div>

          <div className="h-[310px] w-full sm:h-[350px]" data-swipe-ignore="true">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart
                data={chartData}
                margin={{ top: 18, right: 86, left: 6, bottom: 10 }}
              >
                <defs>
                  <linearGradient id="enigromaSpreadFill" x1="0" y1="0" x2="1" y2="0">
                    <stop offset="0%" stopColor="#702B7C" stopOpacity={0.04} />
                    <stop offset="50%" stopColor="#702B7C" stopOpacity={0.14} />
                    <stop offset="100%" stopColor="#D4C3C7" stopOpacity={0.22} />
                  </linearGradient>
                </defs>
                <CartesianGrid
                  stroke="rgba(244, 237, 245, 0.055)"
                  strokeDasharray="2 6"
                  vertical={false}
                />
                <XAxis
                  dataKey="wave"
                  tick={{ fill: '#FCF9FC', fontSize: 12, fontFamily: 'Lora, Georgia, serif' }}
                  axisLine={{ stroke: 'rgba(244, 237, 245, 0.12)' }}
                  tickLine={false}
                  padding={{ left: 16, right: 10 }}
                />
                <YAxis
                  domain={activeLens.domain}
                  tickFormatter={(v) =>
                    lens === 'collected' ? `$${Math.round(v / 1000)}k` : `${v}%`
                  }
                  tick={{ fill: '#C5B8CD', fontSize: 12, fontFamily: 'Lora, Georgia, serif' }}
                  axisLine={false}
                  tickLine={false}
                  width={56}
                />
                <ReferenceLine
                  y={activeLens.refValue}
                  stroke="rgba(212, 195, 199, 0.34)"
                  strokeDasharray="3 5"
                >
                  <Label
                    value={activeLens.refLabel}
                    position="insideTopLeft"
                    fill="#E2D9E5"
                    fontSize={11.5}
                    fontFamily="Lora, Georgia, serif"
                    fontStyle="italic"
                  />
                </ReferenceLine>
                <Tooltip
                  content={<WaveTooltip lens={lens} />}
                  cursor={{ stroke: 'rgba(244, 237, 245, 0.14)', strokeDasharray: '3 4' }}
                />

                {showPlaceholder && (
                  <Area
                    type="monotone"
                    dataKey="spread"
                    fill="url(#enigromaSpreadFill)"
                    stroke="none"
                    isAnimationActive={true}
                    animationDuration={850}
                  />
                )}

                <Line
                  type="monotone"
                  dataKey="Baseline"
                  stroke="#BDAABD"
                  strokeWidth={2.25}
                  dot={{ r: 5, fill: '#0D0819', stroke: '#BDAABD', strokeWidth: 2 }}
                  activeDot={{ r: 7, fill: '#BDAABD', stroke: '#0D0819', strokeWidth: 2 }}
                  label={
                    <EndpointLabel
                      lens={lens}
                      series="baseline"
                      offsetY={lens === 'exception' ? -2 : 4}
                    />
                  }
                  animationDuration={750}
                />
                {showPlaceholder && (
                  <Line
                    type="monotone"
                    dataKey="Memory Agent (Mock)"
                    stroke="#D4C3C7"
                    strokeWidth={2.4}
                    strokeDasharray="5 5"
                    dot={{ r: 5.5, fill: '#340B01', stroke: '#FCF9FC', strokeWidth: 1.75 }}
                    activeDot={{ r: 7.5, fill: '#340B01', stroke: '#FCF9FC', strokeWidth: 2 }}
                    label={
                      <EndpointLabel
                        lens={lens}
                        series="mock"
                        offsetY={lens === 'exception' ? -4 : -2}
                      />
                    }
                    animationDuration={900}
                  />
                )}
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </BentoCard>

        {/* Supporting Experiment Summary */}
        <BentoCard className="flex flex-col justify-between lg:col-span-4">
          <div>
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-medium text-[#FCF9FC]">Experiment Summary</h2>
              <Info className="h-4 w-4 text-[#D4C3C7]" strokeWidth={1.5} />
            </div>
            <p className="mt-3 text-sm leading-relaxed text-[#E2D9E5]">
              Waves 1–2 hold the full 8.0% increase on roughly one in four pushbacks and concede
              3.0 points on the rest, building the memory record for Wave 3.
            </p>
            <p className="mt-3 text-sm italic leading-relaxed text-[#C2B5CA]">
              Wave 3 baseline concedes 3.0 points across all pushbacks on the 55 active accounts.
            </p>
          </div>

          <dl className="mt-6 space-y-2.5 border-t border-[#FCF9FC]/8 pt-4 text-xs">
            <div className="flex justify-between">
              <dt className="text-[#C2B5CA]">W3 Intended increase</dt>
              <dd className="tabular-nums text-[#FCF9FC]">
                {formatCurrency(b3.increase_intended)}
              </dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-[#C2B5CA]">Baseline collected</dt>
              <dd className="tabular-nums text-[#E2D9E5]">
                {formatCurrency(b3.increase_collected)}
              </dd>
            </div>
            {showPlaceholder && (
              <>
                <div className="flex justify-between">
                  <dt className="text-[#C2B5CA]">Mock placeholder collected</dt>
                  <dd className="tabular-nums text-[#D4C3C7]">
                    {formatCurrency(m3.increase_collected)}
                  </dd>
                </div>
                <div className="soft-rule my-1" />
                <div className="flex justify-between">
                  <dt className="italic text-[#E2D9E5]">Realization gap (mock)</dt>
                  <dd className="tabular-nums font-medium text-[#FCF9FC]">
                    +{formatCurrency(m3.increase_collected - b3.increase_collected)}
                  </dd>
                </div>
              </>
            )}
          </dl>
        </BentoCard>
      </div>

      {/* Tufte-Grade Wave-by-Wave Metrics Ledger */}
      <BentoCard className="overflow-hidden p-0 sm:p-0">
        <div className="flex flex-wrap items-baseline justify-between gap-2 p-5 pb-3">
          <div>
            <h2 className="text-lg font-medium text-[#FCF9FC]">Wave-by-Wave Metrics Ledger</h2>
            <p className="mt-0.5 text-xs italic text-[#C2B5CA]">
              Exact figures from data/mock/metrics.json (seed {BASELINE_METRICS.seed}) · inline bullet bars scaled 0–100%
            </p>
          </div>
          <span className="font-annotation text-xs text-[#C2B5CA]/85">
            right-aligned tabular ledger
          </span>
        </div>
        <div className="overflow-x-auto" data-swipe-ignore="true">
          <table className="w-full min-w-[780px] border-collapse text-left text-[13px]">
            <thead>
              <tr className="border-b border-[#FCF9FC]/20 text-[12px] italic tracking-wide text-[#E2D9E5]">
                <th className="px-5 py-3 font-normal">Run</th>
                <th className="px-4 py-3 font-normal">Wave</th>
                <th className="px-4 py-3 text-right font-normal">Accounts</th>
                <th className="w-[155px] px-4 py-3 text-right font-normal">Realization</th>
                <th className="w-[135px] px-4 py-3 text-right font-normal">Exception</th>
                <th className="w-[125px] px-4 py-3 text-right font-normal">Trade</th>
                <th className="px-4 py-3 text-right font-normal">Lost</th>
                <th className="px-5 py-3 text-right font-normal">Revenue Retained</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#FCF9FC]/[0.05]">
              {BASELINE_METRICS.waves.map((w) => (
                <tr
                  key={`base-${w.wave}`}
                  className="group transition-colors hover:bg-[#FCF9FC]/[0.03]"
                >
                  <td className="relative px-5 py-3.5 text-[#FCF9FC]">
                    <span
                      className="absolute bottom-2 left-0 top-2 w-[2px] rounded-full bg-[#E2D9E5]/60 opacity-0 transition-opacity group-hover:opacity-100"
                      aria-hidden="true"
                    />
                    Baseline <span className="italic text-[#C2B5CA]">(simulator)</span>
                  </td>
                  <td className="px-4 py-3.5 tabular-nums text-[#E2D9E5]">Wave {w.wave}</td>
                  <td className="px-4 py-3.5 text-right tabular-nums text-[#E2D9E5]">
                    {w.accounts}
                  </td>
                  <td className="px-4 py-3.5 text-right">
                    <div className="flex items-center justify-end gap-2.5">
                      <BulletMeter
                        value={w.realization_rate * 100}
                        max={100}
                        targetTick={85}
                        color="rgba(189, 170, 189, 0.58)"
                        className="w-16"
                        title={`Realization: ${(w.realization_rate * 100).toFixed(1)}% (85% reference tick)`}
                      />
                      <span className="w-11 tabular-nums font-medium text-[#FCF9FC]">
                        {(w.realization_rate * 100).toFixed(1)}%
                      </span>
                    </div>
                  </td>
                  <td className="px-4 py-3.5 text-right">
                    <div className="flex items-center justify-end gap-2.5">
                      <BulletMeter
                        value={w.exception_rate * 100}
                        max={100}
                        color="rgba(123, 52, 56, 0.72)"
                        className="w-12"
                      />
                      <span className="w-11 tabular-nums text-[#E2D9E5]">
                        {(w.exception_rate * 100).toFixed(1)}%
                      </span>
                    </div>
                  </td>
                  <td className="px-4 py-3.5 text-right">
                    <div className="flex items-center justify-end gap-2.5">
                      <BulletMeter
                        value={w.trade_rate * 100}
                        max={100}
                        color="rgba(112, 43, 124, 0.72)"
                        className="w-10"
                      />
                      <span className="w-10 tabular-nums text-[#E2D9E5]">
                        {(w.trade_rate * 100).toFixed(1)}%
                      </span>
                    </div>
                  </td>
                  <td className="px-4 py-3.5 text-right tabular-nums text-[#E2D9E5]">
                    {w.accounts_lost}
                  </td>
                  <td className="px-5 py-3.5 text-right tabular-nums text-[#FCF9FC]">
                    {formatCurrency(w.revenue_retained)}
                  </td>
                </tr>
              ))}
              {showPlaceholder && (
                <>
                  <tr className="group bg-[#270205]/[0.16] transition-colors hover:bg-[#270205]/[0.24]">
                    <td className="relative px-5 py-3.5 text-[#FCF9FC]">
                      <span
                        className="absolute bottom-2 left-0 top-2 w-[2px] rounded-full bg-[#D4C3C7]"
                        aria-hidden="true"
                      />
                      Memory Agent <span className="italic text-[#D4C3C7]/85">(mock)</span>
                    </td>
                    <td className="px-4 py-3.5 tabular-nums text-[#D4C3C7]">Wave 3</td>
                    <td className="px-4 py-3.5 text-right tabular-nums text-[#FCF9FC]">
                      {m3.accounts}
                    </td>
                    <td className="px-4 py-3.5 text-right">
                      <div className="flex items-center justify-end gap-2.5">
                        <BulletMeter
                          value={m3.realization_rate * 100}
                          max={100}
                          targetTick={85}
                          overTargetColor="rgba(244, 237, 245, 0.85)"
                          className="w-16"
                          title={`Realization: ${(m3.realization_rate * 100).toFixed(1)}%`}
                        />
                        <span className="w-11 tabular-nums font-medium text-[#FCF9FC]">
                          {(m3.realization_rate * 100).toFixed(1)}%
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3.5 text-right">
                      <div className="flex items-center justify-end gap-2.5">
                        <BulletMeter
                          value={m3.exception_rate * 100}
                          max={100}
                          color="rgba(123, 52, 56, 0.72)"
                          className="w-12"
                        />
                        <span className="w-11 tabular-nums text-[#FCF9FC]">
                          {(m3.exception_rate * 100).toFixed(1)}%
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3.5 text-right">
                      <div className="flex items-center justify-end gap-2.5">
                        <BulletMeter
                          value={m3.trade_rate * 100}
                          max={100}
                          color="rgba(163, 131, 172, 0.82)"
                          className="w-10"
                        />
                        <span className="w-10 tabular-nums text-[#FCF9FC]">
                          {(m3.trade_rate * 100).toFixed(1)}%
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3.5 text-right tabular-nums text-[#FCF9FC]">
                      {m3.accounts_lost}
                    </td>
                    <td className="px-5 py-3.5 text-right tabular-nums text-[#FCF9FC]">
                      {formatCurrency(m3.revenue_retained)}
                    </td>
                  </tr>
                  <tr className="border-t border-[#FCF9FC]/14 text-[11px] italic text-[#D4C3C7]">
                    <td colSpan={3} className="px-5 py-2.5 text-[#C2B5CA]">
                      Wave 3 delta (mock vs simulator baseline)
                    </td>
                    <td className="px-4 py-2.5 text-right tabular-nums not-italic">
                      +{deltaPts.toFixed(1)} pts
                    </td>
                    <td className="px-4 py-2.5 text-right tabular-nums not-italic">
                      {excDeltaPts.toFixed(1)} pts
                    </td>
                    <td className="px-4 py-2.5 text-right tabular-nums not-italic">
                      +{tradeDeltaPts.toFixed(1)} pts
                    </td>
                    <td className="px-4 py-2.5 text-right tabular-nums not-italic text-[#C2B5CA]">
                      {m3.accounts_lost - b3.accounts_lost}
                    </td>
                    <td className="px-5 py-2.5 text-right tabular-nums not-italic">
                      {revDelta >= 0 ? '+' : ''}
                      {formatCurrency(revDelta)}
                    </td>
                  </tr>
                </>
              )}
            </tbody>
          </table>
        </div>
      </BentoCard>
      <PageNextLink
        prev={{ page: 'approvals', label: 'Approvals & Audit' }}
        next={{ page: 'overview', label: 'Overview', hint: 'Portfolio summary' }}
      />
    </div>
  )
}
