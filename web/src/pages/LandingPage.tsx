import React, { useEffect, useState } from 'react'
import { AnimatePresence, motion, useReducedMotion, useScroll, useSpring } from 'framer-motion'
import {
  IconArrowRight as ArrowRight,
  IconCompass as Compass,
  IconArchive as Database,
  IconMemory as GitBranch,
  IconHistory as History,
  IconResults as LineChart,
  IconReplay as RotateCcw,
  IconApprovals as ShieldCheck,
  IconCelestial as Sparkles,
} from '../components/Icons'
import { NebulaBackdrop } from '../components/NebulaBackdrop'
import { ButterflyScene, type IntroPhase } from '../components/ButterflyScene'
import { useApp } from '../context/AppContext'
import { BASELINE_METRICS, MEMORY_PLACEHOLDER_METRICS } from '../data/store'

const WORKFLOW_STEPS = [
  {
    index: '01',
    title: 'Memory retrieval',
    detail:
      'Recalls how each account responded to prior increases, refusals, and trades.',
    Icon: Database,
  },
  {
    index: '02',
    title: 'Historical context',
    detail:
      'Gathers pushbacks, timing, and exception expiries into one clear record.',
    Icon: History,
  },
  {
    index: '03',
    title: 'Decision reasoning',
    detail:
      'Weighs past patterns against policy limits and cites exact events.',
    Icon: GitBranch,
  },
  {
    index: '04',
    title: 'Recommendation',
    detail:
      'Proposes a Hold, Trade, or bounded Exception — routed for approval above 2.0 pts.',
    Icon: ShieldCheck,
  },
]

const MEMORY_NODES = [
  {
    id: 'w1',
    label: 'Wave 1 · Jan 2025',
    title: 'Refusal held at 8.0%',
    meta: 'Account A003 · Threatened to leave',
    outcome: 'Accepted after 1 day',
  },
  {
    id: 'w2',
    label: 'Wave 2 · Jan 2026',
    title: 'Legacy 3.0 pt exception',
    meta: 'Baseline policy · Sunset 2027-01-15',
    outcome: 'Accepted at 5.0% in 1 day',
  },
  {
    id: 'w3',
    label: 'Wave 3 · Proposal',
    title: 'Recommended: Hold 8.0%',
    meta: 'Cites W1 refusal & acceptance',
    outcome: 'No approval needed · 0.0 pt concession',
  },
]

export const LandingPage: React.FC = () => {
  const { navigateTo, introCompleted, setIntroCompleted, replayIntroTrigger, replayIntro, setTourOpen } = useApp()
  const reduceMotion = useReducedMotion()
  const { scrollYProgress } = useScroll()
  const storyProgress = useSpring(scrollYProgress, {
    stiffness: 90,
    damping: 26,
    restDelta: 0.001,
  })
  const [phase, setPhase] = useState<IntroPhase>(
    reduceMotion || introCompleted ? 'revealed' : 'nebula'
  )

  const introCompletedRef = React.useRef(introCompleted)
  useEffect(() => {
    introCompletedRef.current = introCompleted
  }, [introCompleted])

  useEffect(() => {
    if (reduceMotion) {
      setPhase('revealed')
      setIntroCompleted(true)
      return
    }
    // Returning to Landing after intro already finished (without clicking Replay): stay revealed
    if (introCompletedRef.current && replayIntroTrigger === 0) {
      setPhase('revealed')
      return
    }

    // Sequence:
    // 1. Subtle nebula bloom expands outward (0.0s - 1.4s)
    // 2. "A negotiation should never begin from zero" fades in and lingers (1.4s - 3.6s)
    // 3. Butterfly glides gracefully in using biomechanical flight (3.6s - 6.35s)
    // 4. Hero & landing content reveal smoothly (6.35s+)
    setPhase('nebula')
    const t1 = window.setTimeout(() => setPhase('tagline'), 1400)
    const t2 = window.setTimeout(() => setPhase('arriving'), 3600)
    const t3 = window.setTimeout(() => {
      setPhase('revealed')
      setIntroCompleted(true)
    }, 6350)

    return () => {
      window.clearTimeout(t1)
      window.clearTimeout(t2)
      window.clearTimeout(t3)
    }
    // Intentionally exclude introCompleted so Replay never loops when setIntroCompleted(true) fires at 6.35s
  }, [reduceMotion, replayIntroTrigger, setIntroCompleted])

  const skipIntro = () => {
    setPhase('revealed')
    setIntroCompleted(true)
  }

  const isRevealed = phase === 'revealed'
  const showTagline = phase === 'tagline'

  const baseW3 = BASELINE_METRICS.waves[2]
  const mockW3 = MEMORY_PLACEHOLDER_METRICS.waves[2]

  return (
    <div className="relative min-h-screen w-full overflow-x-clip bg-[#0D0819] text-[#FCF9FC]">
      {/* Nocturnal Not Tonight (#0D0819) backdrop with uploaded cosmic nebula blooming subtly */}
      <NebulaBackdrop variant="landing" nebulaStage={phase} />

      {/* LANDING PAGE ONLY: transparent photographic butterfly driven by biomechanical flight engine */}
      <ButterflyScene phase={phase} />

      {/* Step 2: "A negotiation should never begin from zero" centered after the subtle nebula bloom */}
      <AnimatePresence>
        {showTagline && (
          <motion.div
            key="becoming-tagline"
            initial={{ opacity: 0, y: 10, scale: 0.985 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -8, scale: 1.01 }}
            transition={{ duration: 0.85, ease: [0.22, 1, 0.36, 1] }}
            className="pointer-events-none fixed inset-0 z-20 flex items-center justify-center px-6 text-center"
          >
            <div>
              <p
                className="text-2xl italic tracking-[0.04em] text-[#FCF9FC]/95 sm:text-3xl lg:text-[2.5rem]"
                style={{ textShadow: '0 4px 36px rgba(13, 8, 25, 0.9)' }}
              >
                A negotiation should never begin from zero
              </p>
              <div className="hairline-cosmic mx-auto mt-5 w-28 opacity-75" />
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Minimal top strip (fades in at Step 4) */}
      <AnimatePresence>
        {isRevealed ? (
          <motion.header
            key="landing-header"
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
            className="fixed left-0 right-0 top-0 z-30 flex items-center justify-between bg-gradient-to-b from-[#0D0819]/88 via-[#0D0819]/52 to-transparent px-6 py-4 backdrop-blur-md sm:px-10 lg:px-16"
          >
            <span className="font-brand text-xl tracking-wider text-[#FCF9FC]/95">
              Enigroma
            </span>
            <div className="flex items-center gap-2.5 sm:gap-3">
              <button
                type="button"
                onClick={replayIntro}
                className="hidden items-center gap-1.5 rounded-full bg-[#FCF9FC]/[0.04] px-3.5 py-1.5 text-xs text-[#E2D9E5] transition-colors hover:bg-[#FCF9FC]/[0.09] hover:text-[#FCF9FC] sm:inline-flex"
              >
                <RotateCcw className="h-3 w-3" strokeWidth={1.5} />
                <span>Replay</span>
              </button>
              <button
                type="button"
                onClick={() => setTourOpen(true)}
                className="hidden items-center gap-1.5 rounded-full bg-[#FCF9FC]/[0.06] px-3.5 py-1.5 text-xs text-[#E2D9E5] shadow-[inset_0_1px_0_rgba(248,242,249,0.1)] transition-colors hover:bg-[#FCF9FC]/[0.12] hover:text-[#FCF9FC] sm:inline-flex"
                title="Take a guided tour of Enigroma"
              >
                <Compass className="h-3.5 w-3.5 text-[#D4C3C7]" strokeWidth={1.4} />
                <span>Tour</span>
              </button>
              <button
                type="button"
                onClick={() => navigateTo('overview')}
                className="btn-primary-action px-4 py-1.5 text-[12.5px]"
                title="Go to Overview (O)"
              >
                Overview
              </button>
            </div>
          </motion.header>
        ) : (
          <motion.div
            key="landing-skip-intro"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.4 }}
            className="fixed bottom-8 left-1/2 z-40 -translate-x-1/2"
          >
            <button
              type="button"
              onClick={skipIntro}
              className="flex items-center gap-2 rounded-full bg-[#0D0819]/55 shadow-[inset_0_1px_0_rgba(244,237,245,0.09)] px-5 py-2 text-xs tracking-[0.16em] uppercase text-[#E2D9E5] backdrop-blur-md transition-colors hover:shadow-[inset_0_1px_0_rgba(244,237,245,0.18)] hover:text-[#FCF9FC]"
            >
              <span>Skip intro</span>
              <ArrowRight className="h-3.5 w-3.5" strokeWidth={1.5} />
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Delicate vertical reading thread tracking progress through the story */}
      {isRevealed && !reduceMotion && (
        <div
          className="pointer-events-none fixed right-5 top-1/2 z-20 hidden h-36 w-px -translate-y-1/2 overflow-hidden rounded-full bg-[#FCF9FC]/[0.08] md:block lg:right-8"
          aria-hidden="true"
        >
          <motion.div
            style={{ scaleY: storyProgress, transformOrigin: 'top' }}
            className="h-full w-full bg-gradient-to-b from-[#702B7C] via-[#D4C3C7]/75 to-[#340B01]"
          />
        </div>
      )}

      {/* Main scrolling landing content (revealed smoothly after bloom settles) */}
      <motion.main
        initial={false}
        animate={{ opacity: isRevealed ? 1 : 0 }}
        transition={{ duration: 0.95, ease: [0.16, 1, 0.3, 1] }}
        className={`relative z-10 ${isRevealed ? 'pointer-events-auto' : 'pointer-events-none select-none'}`}
      >
        {/* SECTION 1 — HERO */}
        <section className="relative flex min-h-screen flex-col justify-center px-6 pb-28 pt-24 sm:px-10 lg:px-16">
          <div className="mx-auto w-full max-w-6xl">
            <div className="max-w-2xl">
              <motion.p
                initial={false}
                animate={isRevealed ? { opacity: 1, y: 0 } : { opacity: 0, y: 12 }}
                transition={{ duration: 0.7, delay: 0.1 }}
                className="mb-4 flex items-center gap-2.5 text-sm italic text-[#D4C3C7]/90"
              >
                <span className="inline-block h-px w-8 bg-[#270205]/70" />
                <span>Negotiation Intelligence with Memory</span>
              </motion.p>

              <motion.h1
                initial={false}
                animate={isRevealed ? { opacity: 1, y: 0 } : { opacity: 0, y: 18 }}
                transition={{ duration: 0.9, delay: 0.18, ease: [0.22, 1, 0.36, 1] }}
                className="font-brand text-6xl leading-[1.06] tracking-[0.04em] text-[#FCF9FC] sm:text-7xl lg:text-[6.25rem]"
                style={{ textShadow: '0 8px 42px rgba(75, 19, 91, 0.55)' }}
              >
                Enigroma
              </motion.h1>

              <motion.p
                initial={false}
                animate={isRevealed ? { opacity: 1, y: 0 } : { opacity: 0, y: 14 }}
                transition={{ duration: 0.8, delay: 0.34 }}
                className="mt-5 max-w-xl text-2xl italic leading-snug text-[#FCF9FC]/95 sm:text-[1.95rem]"
              >
                Every negotiation has a history. Make sure it matters.
              </motion.p>

              <motion.p
                initial={false}
                animate={isRevealed ? { opacity: 1, y: 0 } : { opacity: 0, y: 14 }}
                transition={{ duration: 0.8, delay: 0.44 }}
                className="mt-5 max-w-lg text-base leading-relaxed text-[#E2D9E5] sm:text-lg"
              >
                Every conversation leaves something behind — an expectation, a hesitation, a
                preference or a decision. Yet, when the next negotiation begins, much of that
                valuable context is often lost.
              </motion.p>

              <motion.div
                initial={false}
                animate={isRevealed ? { opacity: 1, y: 0 } : { opacity: 0, y: 14 }}
                transition={{ duration: 0.8, delay: 0.56 }}
                className="mt-9 flex flex-wrap items-center gap-4"
              >
                <button
                  type="button"
                  data-tour="landing-explore"
                  onClick={() => navigateTo('overview')}
                  className="btn-primary-action group px-7 py-3 text-[14.5px]"
                >
                  <span>Explore Enigroma</span>
                  <ArrowRight
                    className="h-4 w-4 text-[#FCF9FC] transition-transform duration-300 group-hover:translate-x-1"
                    strokeWidth={1.8}
                  />
                </button>

                <button
                  type="button"
                  onClick={() => navigateTo('memory', { accountId: 'A003' })}
                  className="btn-seamless inline-flex items-center gap-2 px-6 py-3 text-[14.5px] text-[#FCF9FC]"
                >
                  <Compass className="h-4 w-4 text-[#D4C3C7]" strokeWidth={1.6} />
                  <span>Inspect Account Memory</span>
                </button>
              </motion.div>

              <motion.p
                initial={false}
                animate={isRevealed ? { opacity: 1 } : { opacity: 0 }}
                transition={{ duration: 0.85, delay: 0.72 }}
                className="mt-10 text-xs italic text-[#C2B5CA]"
              >
                Synthetic dataset · 60 accounts · 3 pricing waves
              </motion.p>
            </div>
          </div>

          {/* Quiet narrative scroll invitation */}
          {isRevealed && (
            <motion.a
              href="#chapter-01"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 0.78, y: 0 }}
              transition={{ duration: 0.9, delay: 1.0, ease: [0.16, 1, 0.3, 1] }}
              className="mt-14 inline-flex w-fit items-center gap-2.5 text-xs italic tracking-[0.06em] text-[#E2D9E5] transition-opacity hover:opacity-100"
            >
              <span className="inline-block h-px w-6 bg-[#D4C3C7]/45" />
              <span>Scroll to follow the story</span>
            </motion.a>
          )}
        </section>

        {/* CHAPTER I — THE CONCEPT */}
        <section id="chapter-01" className="scroll-mt-20 px-6 py-28 sm:px-10 lg:px-16">
          <div className="mx-auto grid max-w-6xl grid-cols-1 items-start gap-10 lg:grid-cols-12">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.25 }}
              transition={{ duration: 0.75 }}
              className="lg:col-span-5"
            >
              <p className="text-xs italic text-[#E2D9E5]">
                The concept
              </p>
              <h2 className="mt-3 text-3xl font-normal leading-tight text-[#FCF9FC] sm:text-4xl">
                Memory turns repetitive concessions into{' '}
                <em className="editorial-underline italic text-[#D4C3C7]">informed restraint.</em>
              </h2>
              <p className="font-annotation mt-6 -rotate-1 text-xl text-[#D4C3C7]/72">
                every wave teaches the next
              </p>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 22 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.25 }}
              transition={{ duration: 0.8, delay: 0.1 }}
              className="space-y-6 lg:col-span-6 lg:col-start-7"
            >
              <div className="bento-panel rounded-[26px] p-6 sm:p-8">
                <p className="text-base leading-relaxed text-[#FCF9FC]/92 sm:text-lg">
                  <strong className="font-semibold text-[#FCF9FC]">Enigroma</strong> is a
                  negotiation intelligence platform that turns historical interactions into
                  actionable insights. By remembering past conversations, understanding customer
                  behaviour and analysing previous outcomes, it helps businesses make informed
                  decisions, develop smarter negotiation strategies and approach every interaction
                  with context.
                </p>
              </div>
              <div className="bento-panel rounded-[26px] p-6 sm:ml-10 sm:p-7">
                <p className="text-sm italic leading-relaxed text-[#E2D9E5] sm:text-base">
                  Because better negotiations aren&apos;t just about knowing what to offer.
                  They&apos;re about understanding what came before.
                </p>
              </div>
            </motion.div>
          </div>
        </section>

        {/* CHAPTER II — HOW ENIGROMA WORKS (print-editorial numbered index, no generic boxes) */}
        <section className="px-6 py-28 sm:px-10 lg:px-16">
          <div className="mx-auto max-w-5xl">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.25 }}
              transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
              className="mb-14 max-w-xl"
            >
              <p className="text-xs italic text-[#E2D9E5]">How it works</p>
              <h2 className="mt-2 text-3xl font-normal leading-tight text-[#FCF9FC] sm:text-4xl">
                Four quiet steps from past record to renewal stance.
              </h2>
            </motion.div>

            <div>
              {WORKFLOW_STEPS.map(({ index, title, detail, Icon }, i) => (
                <motion.div
                  key={index}
                  initial={{ opacity: 0, y: 18 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, amount: 0.2 }}
                  transition={{ duration: 0.72, delay: i * 0.06, ease: [0.16, 1, 0.3, 1] }}
                >
                  <div className="group grid grid-cols-1 items-baseline gap-4 py-7 md:grid-cols-12 md:gap-8">
                    <div className="flex items-center gap-3 md:col-span-2">
                      <span className="tabular-nums text-xs text-[#C2B5CA]">{index}</span>
                      <Icon className="h-4 w-4 text-[#D4C3C7]/75 transition-colors duration-300 group-hover:text-[#FCF9FC]" />
                    </div>
                    <h3 className="text-2xl font-normal text-[#FCF9FC] md:col-span-4">
                      {title}
                    </h3>
                    <p className="max-w-md text-sm leading-relaxed text-[#E2D9E5] sm:text-[15px] md:col-span-6">
                      {detail}
                    </p>
                  </div>
                  {i < WORKFLOW_STEPS.length - 1 && <div className="soft-rule" />}
                </motion.div>
              ))}
            </div>
          </div>
        </section>

        {/* SECTION 4 — MEMORY INTELLIGENCE */}
        <section className="px-6 py-24 sm:px-10 lg:px-16">
          <div className="mx-auto max-w-6xl">
            <div className="bento-panel-dominant rounded-[28px] p-7 sm:p-10 lg:p-12">
              <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:items-center">
                <div className="lg:col-span-4">
                  <p className="text-xs italic text-[#E2D9E5]">
                    Account A003 · traced across three waves
                  </p>
                  <h2 className="mt-3 text-3xl leading-tight text-[#FCF9FC]">
                    Traceable lines between past and present.
                  </h2>
                  <p className="mt-4 text-sm italic leading-relaxed text-[#E2D9E5] sm:text-base">
                    Every proposed action links back to the exact wave event that informed it.
                    Nothing is hidden behind opaque heuristics.
                  </p>
                  <button
                    type="button"
                    onClick={() => navigateTo('memory', { accountId: 'A003' })}
                    className="mt-6 inline-flex items-center gap-2 text-sm text-[#D4C3C7] transition-colors hover:text-[#FCF9FC]"
                  >
                    <span>Explore Account A003 timeline</span>
                    <ArrowRight className="h-4 w-4" strokeWidth={1.5} />
                  </button>
                  <p className="font-annotation mt-5 -rotate-1 text-lg text-[#E2D9E5]/70">
                    traced to the source
                  </p>
                </div>

                {/* Connected node chain */}
                <div className="relative lg:col-span-8">
                  <div
                    className="absolute bottom-8 left-[22px] top-8 hidden w-px bg-gradient-to-b from-[#702B7C]/80 via-[#270205]/65 to-[#340B01]/85 sm:block"
                    aria-hidden="true"
                  />
                  <div className="space-y-4">
                    {MEMORY_NODES.map((node, idx) => (
                      <motion.div
                        key={node.id}
                        initial={{ opacity: 0, x: 16 }}
                        whileInView={{ opacity: 1, x: 0 }}
                        viewport={{ once: true, amount: 0.25 }}
                        transition={{ duration: 0.65, delay: idx * 0.12 }}
                        className="relative flex items-start gap-4 sm:gap-6"
                      >
                        <div className="relative z-10 mt-1 hidden h-11 w-11 shrink-0 items-center justify-center rounded-full bg-[#130D22]/85 shadow-[inset_0_1px_0_rgba(244,237,245,0.12)] text-xs tabular-nums text-[#D4C3C7] sm:flex">
                          W{idx + 1}
                        </div>
                        <div
                          className={`w-full rounded-2xl border p-5 transition-colors ${
                            idx === 2
                              ? 'border-transparent bg-[#4B135B]/25 shadow-[inset_0_1px_0_rgba(244,237,245,0.1)]'
                              : 'border-[#FCF9FC]/11 bg-[#0D0819]/65'
                          }`}
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="text-xs italic text-[#C2B5CA]">
                              {node.label}
                            </span>
                            <span className="text-xs italic text-[#D4C3C7]">
                              {node.outcome}
                            </span>
                          </div>
                          <div className="mt-1.5 text-lg font-medium text-[#FCF9FC]">
                            {node.title}
                          </div>
                          <div className="mt-1 text-sm text-[#E2D9E5]">{node.meta}</div>
                        </div>
                      </motion.div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* CHAPTER IV — RESULTS */}
        <section className="px-6 py-28 sm:px-10 lg:px-16">
          <motion.div
            initial={{ opacity: 0, y: 26 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.22 }}
            transition={{ duration: 0.85, ease: [0.16, 1, 0.3, 1] }}
            className="mx-auto max-w-6xl"
          >
            <div className="grid grid-cols-1 items-center gap-8 lg:grid-cols-12">
              <div className="lg:col-span-5">
                <p className="text-xs italic text-[#E2D9E5]">
                  What changes in Wave 3
                </p>
                <h2 className="mt-3 text-3xl leading-tight text-[#FCF9FC] sm:text-4xl">
                  Comparing legacy concessions with memory-informed decisions.
                </h2>
                <p className="mt-4 text-sm leading-relaxed text-[#E2D9E5] sm:text-base">
                  Three synthetic annual waves at an 8.0% increase compare the simulator
                  baseline with an illustrative Wave 3 placeholder.
                </p>
                <button
                  type="button"
                  onClick={() => navigateTo('results')}
                  className="mt-6 inline-flex items-center gap-2 rounded-full bg-[#FCF9FC]/[0.06] shadow-[inset_0_1px_0_rgba(244,237,245,0.1)] px-5 py-2.5 text-sm text-[#FCF9FC] transition-colors hover:shadow-[inset_0_1px_0_rgba(244,237,245,0.18)] hover:bg-[#4B135B]/32"
                >
                  <LineChart className="h-4 w-4 text-[#D4C3C7]" strokeWidth={1.5} />
                  <span>Open Results Analysis</span>
                </button>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:col-span-7">
                <div className="bento-panel rounded-[26px] p-6">
                  <div className="text-xs italic text-[#C2B5CA]">
                    Baseline · Wave 3
                  </div>
                  <div className="mt-3 tabular-nums text-4xl text-[#FCF9FC]">
                    {(baseW3.realization_rate * 100).toFixed(1)}%
                  </div>
                  <div className="mt-1 text-sm italic text-[#E2D9E5]">
                    Realization rate (simulator output)
                  </div>
                  <div className="mt-5 h-2 w-full overflow-hidden rounded-full bg-[#0D0819]">
                    <div
                      className="h-full rounded-full bg-[#702B7C]"
                      style={{ width: `${baseW3.realization_rate * 100}%` }}
                    />
                  </div>
                  <div className="mt-3 text-xs text-[#C2B5CA]">
                    Exception rate: {(baseW3.exception_rate * 100).toFixed(1)}%
                  </div>
                </div>

                <div className="bento-panel rounded-2xl border-[#270205]/40 p-6">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs italic text-[#D4C3C7]">
                      Placeholder · Wave 3
                    </span>
                    <span className="rounded-full bg-[#270205]/55 shadow-[inset_0_1px_0_rgba(244,237,245,0.06)] px-2 py-0.5 text-[10px] text-[#D4C3C7]">
                      Mock
                    </span>
                  </div>
                  <div className="mt-3 tabular-nums text-4xl text-[#D4C3C7]">
                    {(mockW3.realization_rate * 100).toFixed(1)}%
                  </div>
                  <div className="mt-1 text-sm italic text-[#E2D9E5]">
                    Illustrative mock target only
                  </div>
                  <div className="mt-5 h-2 w-full overflow-hidden rounded-full bg-[#0D0819]">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-[#270205] to-[#340B01]"
                      style={{ width: `${mockW3.realization_rate * 100}%` }}
                    />
                  </div>
                  <div className="mt-3 text-xs text-[#C2B5CA]">
                    Trade rate: {(mockW3.trade_rate * 100).toFixed(1)}% · Not an eval result
                  </div>
                </div>
              </div>
            </div>
          </motion.div>
        </section>

        {/* EPILOGUE — ENTER ENIGROMA */}
        <section className="px-6 pb-36 pt-20 sm:px-10 lg:px-16">
          <motion.div
            initial={{ opacity: 0, y: 28, scale: 0.985 }}
            whileInView={{ opacity: 1, y: 0, scale: 1 }}
            viewport={{ once: true, amount: 0.25 }}
            transition={{ duration: 0.9, ease: [0.16, 1, 0.3, 1] }}
            className="mx-auto max-w-4xl text-center"
          >
            <div className="bento-panel-dominant rounded-[28px] px-8 py-14 sm:px-14 sm:py-20">
              <Sparkles
                className="mx-auto h-6 w-6 text-[#D4C3C7]"
                strokeWidth={1.4}
              />
              <h2 className="font-brand mt-5 text-4xl text-[#FCF9FC] sm:text-5xl">
                Enter Enigroma
              </h2>
              <p className="mx-auto mt-4 max-w-xl text-base italic leading-relaxed text-[#E2D9E5] sm:text-lg">
                <strong className="font-semibold not-italic text-[#FCF9FC]">Enigroma</strong> —
                Where every conversation becomes a foundation for the next.
              </p>
              <div className="mt-9 flex flex-wrap items-center justify-center gap-4">
                <button
                  type="button"
                  onClick={() => navigateTo('overview')}
                  className="group inline-flex items-center gap-2.5 rounded-full bg-[#FCF9FC]/[0.09] shadow-[inset_0_1px_0_rgba(244,237,245,0.14)] px-8 py-3 text-sm font-medium tracking-wide text-[#FCF9FC] transition-all duration-300 hover:shadow-[inset_0_1px_0_rgba(244,237,245,0.2)] hover:bg-[#FCF9FC]/16"
                >
                  <span>Open Overview Dashboard</span>
                  <ArrowRight
                    className="h-4 w-4 text-[#D4C3C7] transition-transform duration-300 group-hover:translate-x-1"
                    strokeWidth={1.5}
                  />
                </button>
              </div>
              <p className="mt-8 text-xs text-[#C2B5CA]">
                All accounts, events, decisions, and metrics shown are synthetic demonstration data.
              </p>
            </div>
          </motion.div>
        </section>
      </motion.main>
    </div>
  )
}
