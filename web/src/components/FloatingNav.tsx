import React, { useEffect } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import {
  IconPulse as Activity,
  IconAccounts as Building2,
  IconProposals as FileCheck2,
  IconMemory as GitBranch,
  IconBento as LayoutGrid,
  IconResults as LineChart,
  IconApprovals as ShieldCheck,
  IconCelestial as Sparkles,
  IconClose as X,
  IconArrowUpRight as ArrowUpRight,
  IconChevronLeft as ChevronLeft,
  IconChevronRight as ChevronRight,
} from './Icons'
import { useApp } from '../context/AppContext'
import { DASHBOARD_PAGES, type AppPage } from '../types/contracts'

const PAGE_ICONS: Record<Exclude<AppPage, 'landing'>, React.ElementType> = {
  overview: LayoutGrid,
  accounts: Building2,
  memory: GitBranch,
  proposals: FileCheck2,
  approvals: ShieldCheck,
  results: LineChart,
}

export const FloatingNav: React.FC = () => {
  const {
    activePage,
    navigateTo,
    navOverlayOpen,
    setNavOverlayOpen,
    introCompleted,
    approvals,
  } = useApp()

  const pendingCount = approvals.filter((a) => a.status === 'pending').length
  const currentIdx = DASHBOARD_PAGES.findIndex((p) => p.id === activePage)
  const currentMeta = currentIdx >= 0 ? DASHBOARD_PAGES[currentIdx] : null

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && navOverlayOpen) {
        setNavOverlayOpen(false)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [navOverlayOpen, setNavOverlayOpen])

  const handleStep = (dir: -1 | 1) => {
    if (activePage === 'landing') {
      navigateTo('overview')
      return
    }
    const nextIdx = (currentIdx + dir + DASHBOARD_PAGES.length) % DASHBOARD_PAGES.length
    navigateTo(DASHBOARD_PAGES[nextIdx].id)
  }

  // Subtle entrance delay on landing so nav reveals in Step 4
  const visible = activePage !== 'landing' || introCompleted

  // Hierarchical Bento spans across desktop 3-col grid
  const bentoSpanClass = (id: Exclude<AppPage, 'landing'>) => {
    switch (id) {
      case 'overview':
        return 'md:col-span-2'
      case 'memory':
        return 'md:col-span-2'
      default:
        return 'md:col-span-1'
    }
  }

  // Whispered, multidimensional chromatic wash per destination (strictly inside palette)
  const bentoToneStyle = (
    id: Exclude<AppPage, 'landing'>,
    isActive: boolean
  ): React.CSSProperties => {
    if (isActive) {
      return {
        background:
          'radial-gradient(120% 95% at 0% 0%, rgba(244, 237, 245, 0.08) 0%, transparent 56%), radial-gradient(95% 85% at 100% 100%, rgba(39, 2, 5, 0.58) 0%, transparent 64%), linear-gradient(145deg, rgba(32, 18, 52, 0.42) 0%, rgba(16, 9, 28, 0.48) 100%)',
      }
    }
    switch (id) {
      case 'overview':
        return {
          background:
            'radial-gradient(110% 90% at 8% 0%, rgba(112, 43, 124, 0.24) 0%, transparent 60%), linear-gradient(155deg, rgba(26, 16, 42, 0.34) 0%, rgba(13, 8, 25, 0.44) 100%)',
        }
      case 'accounts':
        return {
          background:
            'radial-gradient(110% 90% at 12% 0%, rgba(112, 43, 124, 0.2) 0%, transparent 62%), linear-gradient(155deg, rgba(24, 16, 40, 0.34) 0%, rgba(13, 8, 25, 0.44) 100%)',
        }
      case 'memory':
        return {
          background:
            'radial-gradient(115% 90% at 6% 0%, rgba(39, 2, 5, 0.54) 0%, transparent 58%), radial-gradient(95% 80% at 92% 100%, rgba(75, 19, 91, 0.28) 0%, transparent 62%), linear-gradient(150deg, rgba(28, 16, 44, 0.34) 0%, rgba(13, 8, 25, 0.44) 100%)',
        }
      case 'proposals':
        return {
          background:
            'radial-gradient(110% 90% at 10% 0%, rgba(52, 11, 1, 0.44) 0%, transparent 60%), linear-gradient(155deg, rgba(26, 14, 34, 0.34) 0%, rgba(13, 8, 25, 0.44) 100%)',
        }
      case 'approvals':
        return {
          background:
            'radial-gradient(110% 90% at 12% 0%, rgba(52, 11, 1, 0.32) 0%, transparent 60%), linear-gradient(155deg, rgba(24, 12, 28, 0.34) 0%, rgba(13, 8, 25, 0.44) 100%)',
        }
      case 'results':
        return {
          background:
            'radial-gradient(110% 90% at 10% 0%, rgba(75, 19, 91, 0.28) 0%, transparent 58%), radial-gradient(95% 80% at 92% 100%, rgba(39, 2, 5, 0.48) 0%, transparent 62%), linear-gradient(155deg, rgba(26, 15, 40, 0.34) 0%, rgba(13, 8, 25, 0.44) 100%)',
        }
    }
  }

  const handleCardPointerMove = (e: React.MouseEvent<HTMLButtonElement>) => {
    const el = e.currentTarget
    const rect = el.getBoundingClientRect()
    el.style.setProperty('--mx', `${e.clientX - rect.left}px`)
    el.style.setProperty('--my', `${e.clientY - rect.top}px`)
  }

  return (
    <>
      {/* Bottom-centre floating navigation pill */}
      <AnimatePresence>
        {visible && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 16 }}
            transition={{ duration: 0.48, ease: [0.22, 1, 0.36, 1] }}
            className="fixed bottom-5 left-1/2 z-[60] -translate-x-1/2 sm:bottom-6"
          >
            {activePage === 'landing' ? (
              <button
                type="button"
                onClick={() => setNavOverlayOpen(true)}
                className="btn-primary-action group px-6 py-3 text-sm"
                aria-haspopup="dialog"
                aria-expanded={navOverlayOpen}
              >
                <LayoutGrid
                  className="h-4 w-4 text-[#FCF9FC] transition-transform duration-300 group-hover:rotate-12"
                  strokeWidth={1.8}
                />
                <span>Explore Enigroma</span>
                <ArrowUpRight
                  className="h-3.5 w-3.5 text-[#E2D9E5] transition-transform duration-300 group-hover:translate-x-0.5 group-hover:-translate-y-0.5"
                  strokeWidth={1.8}
                />
              </button>
            ) : (
              <div className="glass-pill flex items-center gap-1 px-2.5 py-2">
                {activePage !== 'overview' && (
                  <>
                    <button
                      type="button"
                      onClick={() => navigateTo('overview')}
                      className="rounded-full px-3 py-1.5 text-[12px] font-medium text-[#FCF9FC] transition-colors hover:bg-[#FCF9FC]/[0.12]"
                      aria-label="Go to Overview"
                      title="Go to Overview (O)"
                    >
                      Overview
                    </button>
                    <span className="h-4 w-px bg-[#FCF9FC]/16" aria-hidden="true" />
                  </>
                )}

                <button
                  type="button"
                  onClick={() => handleStep(-1)}
                  className="flex h-8 w-8 items-center justify-center rounded-full text-[#E2D9E5] transition-all duration-300 hover:bg-[#FCF9FC]/[0.1] hover:text-[#FCF9FC]"
                  aria-label={`Previous: ${DASHBOARD_PAGES[(currentIdx - 1 + DASHBOARD_PAGES.length) % DASHBOARD_PAGES.length].title}`}
                  title={`← ${DASHBOARD_PAGES[(currentIdx - 1 + DASHBOARD_PAGES.length) % DASHBOARD_PAGES.length].title} (Left arrow)`}
                >
                  <ChevronLeft className="h-4 w-4" />
                </button>

                <button
                  type="button"
                  onClick={() => setNavOverlayOpen(!navOverlayOpen)}
                  className="group flex flex-col items-center rounded-full px-4 py-1 text-[13.5px] text-[#FCF9FC] transition-colors duration-300 hover:bg-[#FCF9FC]/[0.07]"
                  aria-haspopup="dialog"
                  aria-expanded={navOverlayOpen}
                  aria-label="Open all pages grid"
                  title="Open all pages (Cmd/Ctrl + K)"
                >
                  <span className="flex items-center gap-2.5">
                    <LayoutGrid
                      className={`h-3.5 w-3.5 text-[#D4C3C7] transition-transform duration-500 ${
                        navOverlayOpen ? 'rotate-45' : 'group-hover:scale-105'
                      }`}
                    />
                    <span className="whitespace-nowrap font-medium tracking-wide">
                      {currentMeta?.title}
                    </span>
                    <span className="hidden text-[11px] italic text-[#C2B5CA] sm:inline">
                      ⌘K
                    </span>
                    {pendingCount > 0 && (
                      <span
                        className="h-1.5 w-1.5 rounded-full bg-[#FCF9FC] shadow-[0_0_8px_rgba(248,242,249,0.6)]"
                        title={`${pendingCount} pending manager approval${pendingCount > 1 ? 's' : ''}`}
                      />
                    )}
                  </span>

                  {/* Seamless 6-page position progress dots */}
                  <span className="mt-1 flex items-center gap-1.5" aria-hidden="true">
                    {DASHBOARD_PAGES.map((p) => {
                      const active = p.id === activePage
                      return (
                        <span
                          key={p.id}
                          className={`block h-[2.5px] rounded-full transition-all duration-500 ${
                            active
                              ? 'w-4 bg-[#FCF9FC]/90'
                              : 'w-1.5 bg-[#E2D9E5]/38'
                          }`}
                        />
                      )
                    })}
                  </span>
                </button>

                <button
                  type="button"
                  onClick={() => handleStep(1)}
                  className="flex h-8 w-8 items-center justify-center rounded-full text-[#E2D9E5] transition-all duration-300 hover:bg-[#FCF9FC]/[0.1] hover:text-[#FCF9FC]"
                  aria-label={`Next: ${DASHBOARD_PAGES[(currentIdx + 1) % DASHBOARD_PAGES.length].title}`}
                  title={`${DASHBOARD_PAGES[(currentIdx + 1) % DASHBOARD_PAGES.length].title} → (Right arrow)`}
                >
                  <ChevronRight className="h-4 w-4" />
                </button>
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Bento Grid Navigation Overlay */}
      <AnimatePresence>
        {navOverlayOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.38, ease: [0.16, 1, 0.3, 1] }}
            className="fixed inset-0 z-[70] flex items-center justify-center p-4 sm:p-6"
            role="dialog"
            aria-modal="true"
            aria-label="Enigroma page navigation"
          >
            {/* Blurred atmospheric backdrop */}
            <div
              className="absolute inset-0 bg-[#0D0819]/78 backdrop-blur-2xl"
              onClick={() => setNavOverlayOpen(false)}
            />

            <motion.div
              initial={{ opacity: 0, scale: 0.96, y: 14 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.97, y: 10 }}
              transition={{ duration: 0.46, ease: [0.16, 1, 0.3, 1] }}
              className="nav-dialog-shell z-10 max-h-[90vh] w-full max-w-4xl overflow-y-auto rounded-[30px] p-5 sm:p-6"
            >
              {/* Overlay Header */}
              <div className="mb-4 flex items-start justify-between gap-4">
                <div>
                  <button
                    type="button"
                    onClick={() => navigateTo('landing')}
                    className="font-brand text-2xl tracking-wider text-[#FCF9FC] transition-colors hover:text-[#D4C3C7]"
                  >
                    Enigroma
                  </button>
                  <p className="mt-0.5 text-xs italic text-[#E2D9E5]">
                    Select a destination or swipe horizontally between views.
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => setNavOverlayOpen(false)}
                  className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#FCF9FC]/[0.06] text-[#E2D9E5] transition-colors hover:bg-[#FCF9FC]/[0.12] hover:text-[#FCF9FC]"
                  aria-label="Close navigation menu"
                >
                  <X className="h-4 w-4" strokeWidth={1.6} />
                </button>
              </div>

              {/* Hierarchical 6-Card Bento Grid */}
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-3">
                {DASHBOARD_PAGES.map((page, idx) => {
                  const Icon = PAGE_ICONS[page.id]
                  const isActive = activePage === page.id
                  const isFeatured = page.id === 'memory' || page.id === 'overview'
                  return (
                    <motion.button
                      key={page.id}
                      type="button"
                      initial={{ opacity: 0, y: 10, scale: 0.985 }}
                      animate={{ opacity: 1, y: 0, scale: 1 }}
                      transition={{
                        duration: 0.46,
                        delay: idx * 0.05,
                        ease: [0.16, 1, 0.3, 1],
                      }}
                      onClick={() => navigateTo(page.id)}
                      onMouseMove={handleCardPointerMove}
                      style={bentoToneStyle(page.id, isActive)}
                      className={`bento-nav-card group flex flex-col justify-between rounded-[22px] p-4 text-left ${bentoSpanClass(
                        page.id
                      )} ${isActive ? 'shadow-[0_18px_44px_rgba(52,11,1,0.22)]' : ''}`}
                    >
                      <div className="flex w-full items-start justify-between gap-3">
                        <div
                          className={`flex h-9 w-9 items-center justify-center rounded-xl border transition-colors ${
                            isActive
                              ? 'border-transparent bg-[#270205]/65 shadow-[inset_0_1px_0_rgba(244,237,245,0.08)] text-[#D4C3C7]'
                              : 'border-transparent bg-[#FCF9FC]/[0.05] shadow-[inset_0_1px_0_rgba(244,237,245,0.06)] text-[#E2D9E5] group-hover:border-[#340B01]/45 group-hover:text-[#D4C3C7]'
                          }`}
                        >
                          <Icon className="h-[17px] w-[17px]" strokeWidth={1.5} />
                        </div>

                        <div className="flex items-center gap-2">
                          {page.id === 'approvals' && pendingCount > 0 && (
                            <span className="rounded-full bg-[#270205]/80 px-2.5 py-0.5 text-[10px] text-[#D4C3C7]">
                              {pendingCount} pending
                            </span>
                          )}
                          <span className="tabular-nums text-[11px] tracking-widest text-[#C2B5CA]">
                            {page.index}
                          </span>
                        </div>
                      </div>

                      <div className="mt-3">
                        <div className="flex items-center justify-between gap-2">
                          <h3 className="text-[1.05rem] font-normal tracking-wide text-[#FCF9FC]">
                            {page.title}
                          </h3>
                          {isActive ? (
                            <span className="text-[11px] italic tracking-wider text-[#D4C3C7]">
                              Active
                            </span>
                          ) : (
                            <ArrowUpRight
                              className="h-3.5 w-3.5 text-[#C2B5CA] transition-transform duration-300 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-[#D4C3C7]"
                              strokeWidth={1.5}
                            />
                          )}
                        </div>
                        <p className="text-[11px] italic text-[#E2D9E5]">
                          {page.subtitle}
                        </p>
                        <p className="mt-1.5 text-xs leading-relaxed text-[#E2D9E5]/90">
                          {page.description}
                        </p>
                      </div>
                    </motion.button>
                  )
                })}
              </div>

              {/* Seamless footer inside overlay */}
              <div className="soft-rule mt-5" />
              <div className="mt-3.5 flex flex-wrap items-center justify-between gap-3 text-xs text-[#C2B5CA]">
                <div className="flex items-center gap-2">
                  <Activity className="h-3.5 w-3.5 text-[#BFA8AE]" strokeWidth={1.5} />
                  <span>All data displayed is synthetic demonstration data.</span>
                </div>
                <div className="flex items-center gap-4">
                  <span className="hidden sm:inline">
                    Esc to close · Arrow keys or swipe to navigate
                  </span>
                  <button
                    type="button"
                    onClick={() => navigateTo('landing')}
                    className="inline-flex items-center gap-1.5 text-[#E2D9E5] transition-colors hover:text-[#D4C3C7]"
                  >
                    <Sparkles className="h-3.5 w-3.5" strokeWidth={1.5} />
                    <span>Return to Landing</span>
                  </button>
                </div>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  )
}
