import React, { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import {
  IconAccounts,
  IconApprovals,
  IconArrowRight,
  IconBento,
  IconChevronLeft,
  IconChevronRight,
  IconClose,
  IconCompass,
  IconDiamondAlert,
  IconLedger,
  IconMemory,
  IconProposals,
  IconResults,
} from './Icons'
import { useApp } from '../context/AppContext'
import type { AppPage } from '../types/contracts'

type Placement = 'bottom' | 'top' | 'right' | 'left'

interface TourStep {
  id: string
  selector: string
  title: string
  pageLabel: string
  page: AppPage
  accountId?: string
  preferred: Placement
  pad?: number
  radius?: number
  maxHeightPct?: number
  description: string
  tryThis: string
  Icon: React.ElementType
}

const TOUR_STEPS: TourStep[] = [
  {
    id: 'landing-welcome',
    selector: '[data-tour="landing-explore"]',
    title: 'Welcome to Enigroma',
    pageLabel: 'Start here',
    page: 'landing',
    preferred: 'top',
    pad: 10,
    radius: 9999,
    description:
      'Take a quick guided tour through each feature — from the portfolio gap chart to account memory timelines and approvals — or skip anytime.',
    tryThis: 'Click Next to step into Overview, or Skip tour to keep reading.',
    Icon: IconCompass,
  },
  {
    id: 'top-nav',
    selector: '[data-tour="top-nav"]',
    title: 'Page navigation',
    pageLabel: 'Overview · Nav',
    page: 'overview',
    preferred: 'bottom',
    pad: 10,
    radius: 9999,
    description:
      'Use this sticky top bar to jump straight between all six sections from anywhere in the app.',
    tryThis: 'Try pressing O anytime for Overview, or ⌘K for the page grid.',
    Icon: IconCompass,
  },
  {
    id: 'greeting-action',
    selector: '[data-tour="greeting-action"]',
    title: 'Quick review jump',
    pageLabel: 'Overview',
    page: 'overview',
    preferred: 'bottom',
    pad: 8,
    radius: 12,
    description:
      'Your daily greeting highlights items waiting on human approval so you know immediately where to start.',
    tryThis: 'Click this link whenever proposals are waiting to jump straight to sign-off.',
    Icon: IconArrowRight,
  },
  {
    id: 'overview-chart',
    selector: '[data-tour="overview-chart"]',
    title: 'Wave 3 gap chart',
    pageLabel: 'Overview',
    page: 'overview',
    preferred: 'right',
    pad: 6,
    radius: 26,
    maxHeightPct: 0.68,
    description:
      'Shows the spread between the synthetic simulator baseline (hollow dot) and saved Wave 3 memory-agent run (filled dot) for each metric.',
    tryThis: 'Hover any row to inspect dollar context and metric notes.',
    Icon: IconBento,
  },
  {
    id: 'overview-review-btn',
    selector: '[data-tour="overview-review-btn"]',
    title: 'Pending approval action',
    pageLabel: 'Overview',
    page: 'overview',
    preferred: 'left',
    pad: 8,
    radius: 9999,
    description:
      'Exceptions over 2.0 concession points pause until a manager approves or rejects them. This primary button takes you straight to the queue.',
    tryThis: 'Click to open the pending queue in Approvals & Audit.',
    Icon: IconDiamondAlert,
  },
  {
    id: 'accounts-segments',
    selector: '[data-tour="accounts-segments"]',
    title: 'Segment quick-filters',
    pageLabel: 'Accounts',
    page: 'accounts',
    preferred: 'bottom',
    pad: 10,
    radius: 12,
    description:
      'Slice the 60-account ledger instantly between SMB, Mid-market, and Enterprise. The spend-mix bar below updates live with your filter.',
    tryThis: 'Click Enterprise · 13 to isolate your largest accounts.',
    Icon: IconAccounts,
  },
  {
    id: 'memory-controls',
    selector: '[data-tour="memory-controls"]',
    title: 'Dossier switcher & Copy brief',
    pageLabel: 'Memory',
    page: 'memory',
    accountId: 'A003',
    preferred: 'bottom',
    pad: 8,
    radius: 9999,
    description:
      'Step through adjacent accounts with ← / →, pick any customer from the dropdown, or copy a one-line dossier summary to your clipboard.',
    tryThis: 'Click Copy brief to share an account snapshot in one click.',
    Icon: IconMemory,
  },
  {
    id: 'memory-gauge',
    selector: '[data-tour="memory-gauge"]',
    title: 'Price sensitivity gauge',
    pageLabel: 'Memory',
    page: 'memory',
    accountId: 'A003',
    preferred: 'left',
    pad: 12,
    radius: 18,
    description:
      'Plots each account’s price sensitivity from 0 (resilient) to 100 (sensitive), inferred strictly from public Wave 1–2 negotiation events.',
    tryThis: 'Compare Calder Works against a Quiet Renewal account to see the shift.',
    Icon: IconApprovals,
  },
  {
    id: 'proposals-filters',
    selector: '[data-tour="proposals-filters"]',
    title: 'Decision filter tabs',
    pageLabel: 'Proposals',
    page: 'proposals',
    preferred: 'bottom',
    pad: 10,
    radius: 14,
    description:
      'Filter Wave 3 recommendations by Hold, Trade, or Exception (from the saved evaluation). Each card includes cited memories and Approve/Reject actions.',
    tryThis: 'Click Exception to isolate proposals needing closer review.',
    Icon: IconProposals,
  },
  {
    id: 'approvals-export',
    selector: '[data-tour="approvals-export"]',
    title: 'Audit trail CSV export',
    pageLabel: 'Approvals',
    page: 'approvals',
    preferred: 'left',
    pad: 8,
    radius: 9999,
    description:
      'Every proposed, approved, rejected, and executed price change is logged below. Export the full audit trail to CSV whenever you need a record.',
    tryThis: 'Click Export audit CSV to download enigroma-audit-log.csv.',
    Icon: IconLedger,
  },
  {
    id: 'results-lenses',
    selector: '[data-tour="results-lenses"]',
    title: 'Three-wave metric lenses',
    pageLabel: 'Results',
    page: 'results',
    preferred: 'bottom',
    pad: 10,
    radius: 12,
    description:
      'Switch the chart between Realization %, Exceptions %, and Collected $ across Waves 1–3, comparing the baseline with the saved memory-agent run.',
    tryThis: 'Toggle between all three tabs to compare the full Wave 3 spread.',
    Icon: IconResults,
  },
]

const STORAGE_KEY = 'enigroma_tour_seen_v2'
const CARD_W = 344
const GAP = 20
const SAFE_TOP = 72
const SAFE_BOTTOM = 94
const EDGE = 44

export function markTourSeen() {
  try {
    window.localStorage.setItem(STORAGE_KEY, '1')
  } catch {
    // Ignore storage restrictions
  }
}

export function hasSeenTour(): boolean {
  try {
    return window.localStorage.getItem(STORAGE_KEY) === '1'
  } catch {
    return false
  }
}

interface SpotlightRect {
  left: number
  top: number
  width: number
  height: number
  radius: number
}

interface PopoverPos {
  left: number
  top: number
  width: number
  side: Placement | 'center'
}

function clamp(val: number, min: number, max: number) {
  return Math.max(min, Math.min(max, val))
}

function computePopoverPosition(
  spot: SpotlightRect | null,
  preferred: Placement,
  vw: number,
  vh: number,
  cardH: number
): PopoverPos {
  const edge = vw < 520 ? 24 : EDGE
  const width = Math.min(CARD_W, vw - edge * 2)
  if (!spot) {
    return {
      left: Math.round((vw - width) / 2),
      top: Math.round((vh - cardH) / 2),
      width,
      side: 'center',
    }
  }

  const spaces: Record<Placement, number> = {
    right: vw - (spot.left + spot.width) - GAP - edge,
    left: spot.left - GAP - edge,
    bottom: vh - SAFE_BOTTOM - (spot.top + spot.height) - GAP,
    top: spot.top - SAFE_TOP - GAP,
  }

  const fits: Record<Placement, boolean> = {
    right: spaces.right >= width,
    left: spaces.left >= width,
    bottom: spaces.bottom >= cardH,
    top: spaces.top >= cardH,
  }

  let side: Placement = preferred
  if (!fits[side]) {
    const order: Placement[] = ['bottom', 'top', 'right', 'left']
    const match = order.find((s) => fits[s])
    if (match) {
      side = match
    } else {
      side = order.reduce((best, s) => {
        const score = s === 'right' || s === 'left' ? spaces[s] / width : spaces[s] / cardH
        const bestScore =
          best === 'right' || best === 'left' ? spaces[best] / width : spaces[best] / cardH
        return score > bestScore ? s : best
      }, preferred)
    }
  }

  let left = 0
  let top = 0
  if (side === 'right') {
    left = spot.left + spot.width + GAP
    top = spot.top + spot.height / 2 - cardH / 2
  } else if (side === 'left') {
    left = spot.left - width - GAP
    top = spot.top + spot.height / 2 - cardH / 2
  } else if (side === 'bottom') {
    left = spot.left + spot.width / 2 - width / 2
    top = spot.top + spot.height + GAP
  } else {
    left = spot.left + spot.width / 2 - width / 2
    top = spot.top - cardH - GAP
  }

  left = clamp(left, edge, Math.max(edge, vw - width - edge))
  top = clamp(top, SAFE_TOP, Math.max(SAFE_TOP, vh - cardH - SAFE_BOTTOM))

  return {
    left: Math.round(left),
    top: Math.round(top),
    width,
    side,
  }
}

/**
 * Feature-anchored interactive tutorial: smoothly flies from one exact control
 * to the next with a tight cutout spotlight, pearl anchor beacon, and tethered
 * smoked-glass guide card explaining each real control.
 */
export const FeatureTour: React.FC = () => {
  const { tourOpen, setTourOpen, navigateTo, setNavOverlayOpen } = useApp()
  const [stepIdx, setStepIdx] = useState(0)
  const [direction, setDirection] = useState<1 | -1>(1)
  const [spotlight, setSpotlight] = useState<SpotlightRect | null>(null)
  const [cardHeight, setCardHeight] = useState(250)
  const [viewport, setViewport] = useState({ vw: 1280, vh: 800 })
  const cardRef = useRef<HTMLDivElement | null>(null)

  const step = TOUR_STEPS[stepIdx]
  const isFirst = stepIdx === 0
  const isLast = stepIdx === TOUR_STEPS.length - 1
  const progress = ((stepIdx + 1) / TOUR_STEPS.length) * 100

  const closeTour = useCallback(() => {
    markTourSeen()
    setTourOpen(false)
    setSpotlight(null)
  }, [setTourOpen])

  const goToStep = useCallback(
    (nextIdx: number) => {
      const clamped = Math.max(0, Math.min(TOUR_STEPS.length - 1, nextIdx))
      setDirection(clamped >= stepIdx ? 1 : -1)
      setStepIdx(clamped)
      const target = TOUR_STEPS[clamped]
      navigateTo(target.page, target.accountId ? { accountId: target.accountId } : undefined)
    },
    [stepIdx, navigateTo]
  )

  useEffect(() => {
    if (!tourOpen) return
    markTourSeen()
    setNavOverlayOpen(false)
    setDirection(1)
    setStepIdx(0)
    navigateTo(TOUR_STEPS[0].page)
  }, [tourOpen, navigateTo, setNavOverlayOpen])

  useLayoutEffect(() => {
    if (!tourOpen || !cardRef.current) return
    const h = cardRef.current.getBoundingClientRect().height
    if (h > 40) setCardHeight(h)
  }, [tourOpen, stepIdx])

  useEffect(() => {
    if (!tourOpen) return

    let active = true
    let retryTimer: number | null = null
    let attempts = 0
    let scrolledOnce = false
    let resizeObs: ResizeObserver | null = null
    let trackedEl: Element | null = null

    const updateRect = () => {
      if (!active) return
      const vw = window.innerWidth
      const vh = window.innerHeight
      setViewport({ vw, vh })

      const el = document.querySelector(step.selector)
      if (!el) {
        if (attempts < 20) {
          attempts += 1
          retryTimer = window.setTimeout(updateRect, 55)
        } else {
          setSpotlight(null)
        }
        return
      }

      const rawBefore = el.getBoundingClientRect()
      if (rawBefore.width === 0 || rawBefore.height === 0) {
        setSpotlight(null)
        return
      }

      if (!scrolledOnce) {
        scrolledOnce = true
        const isStickyNav = step.selector === '[data-tour="top-nav"]'
        if (isStickyNav) {
          window.scrollTo({ top: 0, behavior: 'smooth' })
        } else {
          const safeTop = SAFE_TOP + 24
          const safeBottom = vh - SAFE_BOTTOM - 24
          if (rawBefore.top < safeTop || rawBefore.bottom > safeBottom) {
            const centerOffset = Math.max(
              safeTop,
              (vh - Math.min(rawBefore.height, vh * 0.52)) / 2
            )
            const targetScroll = Math.max(0, window.scrollY + rawBefore.top - centerOffset)
            window.scrollTo({ top: targetScroll, behavior: 'smooth' })
            retryTimer = window.setTimeout(updateRect, 380)
          }
        }
      }

      if (trackedEl !== el) {
        resizeObs?.disconnect()
        trackedEl = el
        if (typeof ResizeObserver !== 'undefined') {
          resizeObs = new ResizeObserver(updateRect)
          resizeObs.observe(el)
        }
      }

      const r = el.getBoundingClientRect()
      const pad = step.pad ?? 6
      const maxH = vh * (step.maxHeightPct ?? 0.72)
      const top = Math.max(8, r.top - pad)
      const rawBottom = r.bottom + pad
      const clampedHeight = Math.max(28, Math.min(rawBottom - top, maxH, vh - top - 14))
      const left = Math.max(8, r.left - pad)
      const width = Math.max(36, Math.min(r.width + pad * 2, vw - left - 8))

      setSpotlight({
        left: Math.round(left),
        top: Math.round(top),
        width: Math.round(width),
        height: Math.round(clampedHeight),
        radius: step.radius ?? 18,
      })
    }

    retryTimer = window.setTimeout(updateRect, 110)
    const settleTimer = window.setTimeout(updateRect, 520)

    window.addEventListener('resize', updateRect, { passive: true })
    window.addEventListener('scroll', updateRect, { passive: true })

    return () => {
      active = false
      if (retryTimer !== null) window.clearTimeout(retryTimer)
      window.clearTimeout(settleTimer)
      resizeObs?.disconnect()
      window.removeEventListener('resize', updateRect)
      window.removeEventListener('scroll', updateRect)
    }
  }, [tourOpen, step])

  useEffect(() => {
    if (!tourOpen) return
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null
      if (
        target &&
        (target.tagName === 'INPUT' ||
          target.tagName === 'TEXTAREA' ||
          target.tagName === 'SELECT' ||
          target.isContentEditable)
      ) {
        return
      }
      if (e.key === 'Escape') {
        e.preventDefault()
        closeTour()
      } else if (e.key === 'ArrowRight') {
        e.preventDefault()
        if (isLast) closeTour()
        else goToStep(stepIdx + 1)
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault()
        if (!isFirst) goToStep(stepIdx - 1)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [tourOpen, stepIdx, isFirst, isLast, closeTour, goToStep])

  const pos = computePopoverPosition(
    spotlight,
    step.preferred,
    viewport.vw,
    viewport.vh,
    cardHeight
  )
  const StepIcon = step.Icon

  // Compute tethered pearl diamond pointer on the popover edge facing the feature
  const tetherStyle = (): React.CSSProperties | null => {
    if (!spotlight || pos.side === 'center') return null
    const spotCx = spotlight.left + spotlight.width / 2
    const spotCy = spotlight.top + spotlight.height / 2
    if (pos.side === 'right') {
      return { left: -6, top: clamp(spotCy - pos.top - 6, 20, cardHeight - 32) }
    }
    if (pos.side === 'left') {
      return { right: -6, top: clamp(spotCy - pos.top - 6, 20, cardHeight - 32) }
    }
    if (pos.side === 'bottom') {
      return { top: -6, left: clamp(spotCx - pos.left - 6, 24, pos.width - 36) }
    }
    return { bottom: -6, left: clamp(spotCx - pos.left - 6, 24, pos.width - 36) }
  }

  // Compute glowing beacon dot anchored directly on the feature edge facing the popover
  const anchorBeacon = (): { x: number; y: number } | null => {
    if (!spotlight || pos.side === 'center') return null
    if (pos.side === 'right') {
      return { x: spotlight.left + spotlight.width, y: spotlight.top + spotlight.height / 2 }
    }
    if (pos.side === 'left') {
      return { x: spotlight.left, y: spotlight.top + spotlight.height / 2 }
    }
    if (pos.side === 'bottom') {
      return { x: spotlight.left + spotlight.width / 2, y: spotlight.top + spotlight.height }
    }
    return { x: spotlight.left + spotlight.width / 2, y: spotlight.top }
  }

  const tether = tetherStyle()
  const beacon = anchorBeacon()

  return (
    <AnimatePresence>
      {tourOpen && (
        <>
          <div
            className="fixed inset-0 z-[74]"
            onClick={closeTour}
            aria-hidden="true"
          />

          {/* Tightly fitted animated cutout spotlight around the exact live control */}
          {spotlight ? (
            <motion.div
              key="tour-spotlight"
              initial={{
                opacity: 0,
                left: spotlight.left,
                top: spotlight.top,
                width: spotlight.width,
                height: spotlight.height,
                borderRadius: spotlight.radius,
              }}
              animate={{
                opacity: 1,
                left: spotlight.left,
                top: spotlight.top,
                width: spotlight.width,
                height: spotlight.height,
                borderRadius: spotlight.radius,
              }}
              exit={{ opacity: 0 }}
              transition={{ type: 'spring', stiffness: 250, damping: 30, mass: 0.85 }}
              className="pointer-events-none fixed z-[75]"
              style={{
                boxShadow:
                  '0 0 0 9999px rgba(6, 3, 12, 0.72), 0 0 0 1.5px rgba(244, 234, 248, 0.62), 0 0 32px rgba(112, 43, 124, 0.52)',
              }}
              aria-hidden="true"
            />
          ) : (
            <motion.div
              key="tour-fallback-dim"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.25 }}
              className="pointer-events-none fixed inset-0 z-[75] bg-[#06030C]/72"
              aria-hidden="true"
            />
          )}

          {/* Small pearl anchor beacon pinned directly onto the edge of the feature */}
          {beacon && (
            <motion.span
              key="tour-beacon"
              initial={{ opacity: 0, scale: 0.4, left: beacon.x, top: beacon.y }}
              animate={{ opacity: 1, scale: 1, left: beacon.x, top: beacon.y }}
              exit={{ opacity: 0, scale: 0.4 }}
              transition={{ type: 'spring', stiffness: 260, damping: 28 }}
              className="pointer-events-none fixed z-[78] h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full border border-[#FCF9FC] bg-[#6B2E78] shadow-[0_0_14px_rgba(248,242,249,0.75)]"
              aria-hidden="true"
            />
          )}

          {/* Tethered feature-guide popover */}
          <motion.aside
            key="tour-popover"
            role="dialog"
            aria-modal="true"
            aria-label={`Feature guide: ${step.title}`}
            initial={{ opacity: 0, scale: 0.96, left: pos.left, top: pos.top }}
            animate={{ opacity: 1, scale: 1, left: pos.left, top: pos.top }}
            exit={{ opacity: 0, scale: 0.96 }}
            transition={{ type: 'spring', stiffness: 260, damping: 30, mass: 0.85 }}
            className="fixed z-[80]"
            style={{ width: pos.width }}
            data-swipe-ignore="true"
          >
            <div ref={cardRef} className="nav-dialog-shell rounded-[22px]">
              {/* Exact same iridescent butterfly perched delicately on the top-left corner */}
              <div
                className="pointer-events-none absolute -left-8 -top-7 z-20 w-[72px] -rotate-[16deg] select-none"
                style={{ perspective: '420px', filter: 'drop-shadow(0 6px 18px rgba(112, 43, 124, 0.45))' }}
                aria-hidden="true"
              >
                <div className="relative aspect-[671/391] w-full" style={{ transformStyle: 'preserve-3d' }}>
                  <img
                    src="/assets/butterfly.png"
                    alt=""
                    draggable={false}
                    className="wing-half-left wing-rest-left pointer-events-none absolute inset-0 h-full w-full object-contain"
                    style={{ mixBlendMode: 'screen', opacity: 0.94 }}
                  />
                  <img
                    src="/assets/butterfly.png"
                    alt=""
                    draggable={false}
                    className="wing-half-right wing-rest-right pointer-events-none absolute inset-0 h-full w-full object-contain"
                    style={{ mixBlendMode: 'screen', opacity: 0.94 }}
                  />
                </div>
              </div>

              {tether && (
                <span
                  className="pointer-events-none absolute z-10 h-3 w-3 rotate-45 bg-[#201434] shadow-[inset_0_0_0_1px_rgba(244,234,248,0.48)]"
                  style={tether}
                  aria-hidden="true"
                />
              )}

              <div className="overflow-hidden rounded-[22px]">
                <div className="relative h-[2px] w-full bg-[#FCF9FC]/[0.08]">
                  <motion.div
                    className="h-full origin-left rounded-full bg-gradient-to-r from-[#702B7C] via-[#D4C3C7] to-[#FCF9FC]"
                    initial={false}
                    animate={{ scaleX: progress / 100 }}
                    transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
                  />
                </div>

                <div className="p-4 sm:p-5">
                  <div className="flex items-center justify-between gap-3">
                    <span className="inline-flex items-center gap-2 text-xs italic text-[#C2B5CA]">
                      <span className="tabular-nums text-[#FCF9FC]">
                        {stepIdx + 1} / {TOUR_STEPS.length}
                      </span>
                      <span>·</span>
                      <span>{step.pageLabel}</span>
                    </span>

                    <button
                      type="button"
                      onClick={closeTour}
                      className="inline-flex items-center gap-1 rounded-full bg-[#FCF9FC]/[0.06] px-2.5 py-1 text-xs text-[#E2D9E5] shadow-[inset_0_0_0_1px_rgba(232,218,238,0.16)] transition-colors hover:bg-[#FCF9FC]/[0.14] hover:text-[#FCF9FC]"
                      aria-label="Skip feature tour"
                    >
                      <span>Skip tour</span>
                      <IconClose className="h-3.5 w-3.5" strokeWidth={1.7} />
                    </button>
                  </div>

                  <div className="mt-3">
                    <AnimatePresence mode="wait" initial={false}>
                      <motion.div
                        key={step.id}
                        initial={{ opacity: 0, x: direction * 14 }}
                        animate={{ opacity: 1, x: 0 }}
                        exit={{ opacity: 0, x: direction * -14 }}
                        transition={{ duration: 0.22, ease: [0.16, 1, 0.3, 1] }}
                      >
                        <div className="flex items-start gap-3">
                          <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#4B135B]/42 text-[#FCF9FC] shadow-[inset_0_0_0_1px_rgba(238,224,232,0.24),inset_0_1px_0_rgba(255,250,252,0.22)]">
                            <StepIcon className="h-4 w-4" strokeWidth={1.5} />
                          </span>
                          <div className="min-w-0">
                            <h3 className="text-[1.06rem] font-normal leading-snug text-[#FCF9FC]">
                              {step.title}
                            </h3>
                            <p className="mt-1.5 text-[13px] leading-relaxed text-[#E2D9E5]">
                              {step.description}
                            </p>
                          </div>
                        </div>

                        <p className="mt-3 border-t border-[#FCF9FC]/[0.08] pt-2 text-[11.5px] italic text-[#C2B5CA]">
                          {step.tryThis}
                        </p>
                      </motion.div>
                    </AnimatePresence>
                  </div>

                  <div className="mt-4 flex items-center justify-between gap-2">
                    <div className="flex items-center gap-1" role="tablist" aria-label="Guide steps">
                      {TOUR_STEPS.map((s, idx) => {
                        const active = idx === stepIdx
                        return (
                          <button
                            key={s.id}
                            type="button"
                            role="tab"
                            aria-selected={active}
                            aria-label={`Jump to ${s.title}`}
                            title={s.title}
                            onClick={() => goToStep(idx)}
                            className={`block h-[4.5px] rounded-full transition-all duration-300 ${
                              active
                                ? 'w-3.5 bg-[#FCF9FC]/92'
                                : idx < stepIdx
                                ? 'w-1.5 bg-[#D4C3C7]/60 hover:bg-[#FCF9FC]/80'
                                : 'w-1.5 bg-[#C2B5CA]/32 hover:bg-[#C2B5CA]/60'
                            }`}
                          />
                        )
                      })}
                    </div>

                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        disabled={isFirst}
                        onClick={() => goToStep(stepIdx - 1)}
                        className="btn-seamless inline-flex h-8 w-8 items-center justify-center disabled:cursor-not-allowed disabled:opacity-30"
                        aria-label="Previous step"
                        title="Back"
                      >
                        <IconChevronLeft className="h-4 w-4" />
                      </button>

                      <button
                        type="button"
                        onClick={() => (isLast ? closeTour() : goToStep(stepIdx + 1))}
                        className="btn-primary-action h-8 px-4 text-[12.5px]"
                      >
                        <span>{isLast ? 'Finish' : 'Next'}</span>
                        {!isLast && <IconChevronRight className="h-3.5 w-3.5" />}
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  )
}
