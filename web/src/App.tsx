import React, { useEffect, useRef } from 'react'
import { AnimatePresence, motion, MotionConfig } from 'framer-motion'
import { IconCelestial, IconCompass } from './components/Icons'
import { AppProvider, useApp } from './context/AppContext'
import { DASHBOARD_PAGES } from './types/contracts'
import { NebulaBackdrop } from './components/NebulaBackdrop'
import { FloatingNav } from './components/FloatingNav'
import { FeatureTour, hasSeenTour } from './components/FeatureTour'
import { ToastContainer } from './components/ToastContainer'
import { LandingPage } from './pages/LandingPage'
import { OverviewPage } from './pages/OverviewPage'
import { AccountsPage } from './pages/AccountsPage'
import { AccountMemoryPage } from './pages/AccountMemoryPage'
import { ProposalsPage } from './pages/ProposalsPage'
import { ApprovalsAuditPage } from './pages/ApprovalsAuditPage'
import { ResultsPage } from './pages/ResultsPage'

function AppShell() {
  const {
    activePage,
    navigateTo,
    navOverlayOpen,
    setNavOverlayOpen,
    tourOpen,
    setTourOpen,
    introCompleted,
    approvals,
  } = useApp()
  const touchStartRef = useRef<{ x: number; y: number; ignore: boolean } | null>(null)
  const autoLaunchedTourRef = useRef(false)
  const pendingCount = approvals.filter((a) => a.status === 'pending').length

  // Automatically start the guided tour by default ONCE as soon as a first-time visitor enters:
  // on Landing it opens right after the intro finishes (anchored to Explore Enigroma, no page yank!),
  // or immediately if they jump straight into a dashboard page. Manual replay stays available via Tour.
  useEffect(() => {
    if (autoLaunchedTourRef.current || tourOpen || hasSeenTour()) return
    const readyOnLanding = activePage === 'landing' && introCompleted
    const readyOnDashboard = activePage !== 'landing'
    if (!readyOnLanding && !readyOnDashboard) return

    const delay = readyOnLanding ? 520 : 380
    const timer = window.setTimeout(() => {
      if (!autoLaunchedTourRef.current && !hasSeenTour()) {
        autoLaunchedTourRef.current = true
        setTourOpen(true)
      }
    }, delay)
    return () => window.clearTimeout(timer)
  }, [activePage, introCompleted, tourOpen, setTourOpen])

  // Cmd/Ctrl+K toggles the Bento page navigator; Left/Right arrows step pages; O jumps to Overview
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setTourOpen(false)
        setNavOverlayOpen(!navOverlayOpen)
        return
      }
      if (navOverlayOpen || tourOpen) return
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
      if (e.key.toLowerCase() === 'o' && !e.metaKey && !e.ctrlKey && !e.altKey) {
        navigateTo('overview')
        return
      }
      if (activePage === 'landing') return
      const idx = DASHBOARD_PAGES.findIndex((p) => p.id === activePage)
      if (idx === -1) return
      if (e.key === 'ArrowRight') {
        const next = DASHBOARD_PAGES[(idx + 1) % DASHBOARD_PAGES.length]
        navigateTo(next.id)
      } else if (e.key === 'ArrowLeft') {
        const prev = DASHBOARD_PAGES[(idx - 1 + DASHBOARD_PAGES.length) % DASHBOARD_PAGES.length]
        navigateTo(prev.id)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [activePage, navOverlayOpen, tourOpen, navigateTo, setNavOverlayOpen, setTourOpen])

  // Horizontal swipe gestures (prevent accidental triggers inside tables, charts, inputs, buttons)
  const onTouchStart = (e: React.TouchEvent) => {
    if (activePage === 'landing' || navOverlayOpen) return
    const target = e.target as HTMLElement | null
    const ignore = Boolean(
      target?.closest('[data-swipe-ignore="true"], table, input, select, textarea, button, a')
    )
    touchStartRef.current = {
      x: e.touches[0].clientX,
      y: e.touches[0].clientY,
      ignore,
    }
  }

  const onTouchEnd = (e: React.TouchEvent) => {
    if (!touchStartRef.current || touchStartRef.current.ignore) return
    if (activePage === 'landing' || navOverlayOpen) return
    const dx = e.changedTouches[0].clientX - touchStartRef.current.x
    const dy = e.changedTouches[0].clientY - touchStartRef.current.y
    touchStartRef.current = null
    if (Math.abs(dx) < 75 || Math.abs(dx) < Math.abs(dy) * 1.4) return
    const idx = DASHBOARD_PAGES.findIndex((p) => p.id === activePage)
    if (idx === -1) return
    if (dx < 0) {
      navigateTo(DASHBOARD_PAGES[(idx + 1) % DASHBOARD_PAGES.length].id)
    } else {
      navigateTo(DASHBOARD_PAGES[(idx - 1 + DASHBOARD_PAGES.length) % DASHBOARD_PAGES.length].id)
    }
  }

  const renderDashboardPage = () => {
    switch (activePage) {
      case 'overview':
        return <OverviewPage />
      case 'accounts':
        return <AccountsPage />
      case 'memory':
        return <AccountMemoryPage />
      case 'proposals':
        return <ProposalsPage />
      case 'approvals':
        return <ApprovalsAuditPage />
      case 'results':
        return <ResultsPage />
      default:
        return <OverviewPage />
    }
  }

  return (
    <div
      className="relative min-h-screen w-full overflow-x-clip bg-[#0D0819] text-[#FCF9FC]"
      onTouchStart={onTouchStart}
      onTouchEnd={onTouchEnd}
    >
      {activePage === 'landing' ? (
        <LandingPage />
      ) : (
        <>
          {/* Dashboard pages: subtle nebula atmosphere ONLY — NO butterfly */}
          <NebulaBackdrop variant="dashboard" />

          {/* Sticky frosted top navigation bar — keeps Overview & all sections reachable at any scroll position */}
          <header className="sticky top-0 z-30 border-b border-[#FCF9FC]/[0.07] bg-[#0D0819]/78 backdrop-blur-xl">
            <div className="mx-auto flex max-w-[1380px] items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
              <button
                type="button"
                onClick={() => navigateTo('overview')}
                className="group flex shrink-0 items-baseline gap-3 text-left"
                title="Go to Overview (O)"
              >
                <span className="font-brand text-2xl tracking-wider text-[#FCF9FC] transition-colors group-hover:text-[#D4C3C7]">
                  Enigroma
                </span>
                <span className="hidden text-xs italic text-[#C2B5CA] xl:inline">
                  Negotiation Intelligence with Memory
                </span>
              </button>

              <nav
                aria-label="Dashboard sections"
                data-tour="top-nav"
                className="hidden items-center gap-6 lg:flex"
              >
                {DASHBOARD_PAGES.map((p) => {
                  const active = activePage === p.id
                  const shortLabel =
                    p.id === 'memory'
                      ? 'Memory'
                      : p.id === 'approvals'
                      ? 'Approvals'
                      : p.title
                  return (
                    <button
                      key={p.id}
                      type="button"
                      onClick={() => navigateTo(p.id)}
                      className={`relative pb-1 text-[13.5px] transition-colors ${
                        active
                          ? 'font-medium text-[#FCF9FC]'
                          : 'text-[#C2B5CA] hover:text-[#FCF9FC]'
                      }`}
                    >
                      <span className="inline-flex items-center gap-1.5">
                        <span>{shortLabel}</span>
                        {p.id === 'approvals' && pendingCount > 0 && (
                          <span
                            className="h-1.5 w-1.5 rounded-full bg-[#FCF9FC] shadow-[0_0_8px_rgba(248,242,249,0.65)]"
                            title={`${pendingCount} waiting for approval`}
                          />
                        )}
                      </span>
                      {active && (
                        <span
                          className="absolute bottom-0 left-0 right-0 h-[1.5px] rounded-full bg-[#D4C3C7]"
                          aria-hidden="true"
                        />
                      )}
                    </button>
                  )
                })}
              </nav>

              <div className="flex shrink-0 items-center gap-2">
                {activePage !== 'overview' && (
                  <button
                    type="button"
                    onClick={() => navigateTo('overview')}
                    className="btn-primary-action px-3.5 py-1.5 text-xs lg:hidden"
                    title="Go to Overview (O)"
                  >
                    Overview
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => setTourOpen(!tourOpen)}
                  className={`inline-flex shrink-0 items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs shadow-[inset_0_1px_0_rgba(248,242,249,0.1)] transition-colors ${
                    tourOpen
                      ? 'bg-[#4B135B]/55 text-[#FCF9FC] shadow-[inset_0_0_0_1px_rgba(238,224,232,0.38)]'
                      : 'bg-[#FCF9FC]/[0.06] text-[#E2D9E5] hover:bg-[#FCF9FC]/[0.12] hover:text-[#FCF9FC]'
                  }`}
                  title="Start guided feature tour"
                  aria-expanded={tourOpen}
                >
                  <IconCompass className="h-3.5 w-3.5 text-[#D4C3C7]" strokeWidth={1.35} />
                  <span>Tour</span>
                </button>
                <button
                  type="button"
                  onClick={() => navigateTo('landing')}
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-[#FCF9FC]/[0.06] px-3.5 py-1.5 text-xs text-[#E2D9E5] shadow-[inset_0_1px_0_rgba(248,242,249,0.1)] transition-colors hover:bg-[#FCF9FC]/[0.12] hover:text-[#FCF9FC]"
                >
                  <IconCelestial className="h-3.5 w-3.5 text-[#D4C3C7]" strokeWidth={1.25} />
                  <span className="hidden sm:inline">Landing</span>
                </button>
              </div>
            </div>
          </header>

          {/* Main Dashboard Bento Content */}
          <main className="relative z-10 mx-auto max-w-[1380px] px-4 pb-28 pt-6 sm:px-6 sm:pt-8 lg:px-8">
            <AnimatePresence mode="wait">
              <motion.div
                key={activePage}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                transition={{ duration: 0.42, ease: [0.16, 1, 0.3, 1] }}
              >
                {renderDashboardPage()}
              </motion.div>
            </AnimatePresence>
          </main>
        </>
      )}

      {/* Delicate archival grain texture across entire app (pointer-events-none) */}
      <div className="paper-grain pointer-events-none fixed inset-0 z-[1]" aria-hidden="true" />

      {/* Floating Bottom-Centre Navigation & Bento Overlay */}
      <FloatingNav />

      {/* Seamless Guided Feature Tour Popup */}
      <FeatureTour />

      {/* Quiet Toast Feedback */}
      <ToastContainer />
    </div>
  )
}

export function App() {
  return (
    <MotionConfig reducedMotion="user">
      <AppProvider>
        <AppShell />
      </AppProvider>
    </MotionConfig>
  )
}

export default App
