import React, { createContext, useCallback, useContext, useMemo, useState } from 'react'
import {
  ACCOUNTS,
  EVENTS,
  INITIAL_APPROVALS,
  INITIAL_AUDIT_LOG,
  INITIAL_DECISIONS,
  buildAccountSummaries,
  buildInitialConcessionLedger,
  nextAuditId,
  nextConcessionId,
} from '../data/store'
import type {
  AccountSummary,
  AppPage,
  ApprovalRecord,
  AuditLogEntry,
  ConcessionEntry,
  Decision,
  NegotiationEvent,
} from '../types/contracts'

export interface ToastItem {
  id: string
  message: string
  tone: 'accent' | 'warm' | 'neutral'
}

export type ProposalStatus = 'pending_approval' | 'approved' | 'rejected' | 'executed'

interface AppContextValue {
  activePage: AppPage
  navigateTo: (page: AppPage, options?: { accountId?: string; highlightEventId?: string | null }) => void
  selectedAccountId: string
  setSelectedAccountId: (id: string) => void
  highlightedEventId: string | null
  setHighlightedEventId: (id: string | null) => void

  accounts: AccountSummary[]
  events: NegotiationEvent[]
  decisions: Decision[]
  approvals: ApprovalRecord[]
  auditLog: AuditLogEntry[]
  concessionLedger: ConcessionEntry[]

  getProposalStatus: (accountId: string) => ProposalStatus
  approveDecision: (accountId: string, approver?: string, comment?: string) => void
  rejectDecision: (accountId: string, approver?: string, comment?: string) => void

  navOverlayOpen: boolean
  setNavOverlayOpen: (open: boolean) => void

  tourOpen: boolean
  setTourOpen: (open: boolean) => void

  introCompleted: boolean
  setIntroCompleted: (done: boolean) => void
  replayIntroTrigger: number
  replayIntro: () => void

  toasts: ToastItem[]
  dismissToast: (id: string) => void
  pushToast: (message: string, tone?: ToastItem['tone']) => void
}

const AppContext = createContext<AppContextValue | null>(null)

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [activePage, setActivePage] = useState<AppPage>('landing')
  const [selectedAccountId, setSelectedAccountId] = useState<string>('A002')
  const [highlightedEventId, setHighlightedEventId] = useState<string | null>(null)

  const [decisions] = useState<Decision[]>(() => INITIAL_DECISIONS)
  const [approvals, setApprovals] = useState<ApprovalRecord[]>(() => INITIAL_APPROVALS)
  const [auditLog, setAuditLog] = useState<AuditLogEntry[]>(() => INITIAL_AUDIT_LOG)
  const [concessionLedger, setConcessionLedger] = useState<ConcessionEntry[]>(() =>
    buildInitialConcessionLedger(EVENTS, INITIAL_APPROVALS)
  )

  // Track status overrides for holds/trades without pending approvals
  const [localDecisionStatus, setLocalDecisionStatus] = useState<Record<string, ProposalStatus>>({})
  const [navOverlayOpen, setNavOverlayOpen] = useState(false)
  const [tourOpen, setTourOpen] = useState(false)
  const [introCompleted, setIntroCompleted] = useState(false)
  const [replayIntroTrigger, setReplayIntroTrigger] = useState(0)
  const [toasts, setToasts] = useState<ToastItem[]>([])

  const accounts = useMemo(
    () => buildAccountSummaries(ACCOUNTS, EVENTS, decisions),
    [decisions]
  )

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id))
  }, [])

  const pushToast = useCallback((message: string, tone: ToastItem['tone'] = 'accent') => {
    const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`
    setToasts((prev) => [...prev.slice(-3), { id, message, tone }])
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id))
    }, 3600)
  }, [])

  const navigateTo = useCallback(
    (page: AppPage, options?: { accountId?: string; highlightEventId?: string | null }) => {
      if (options?.accountId) {
        setSelectedAccountId(options.accountId)
      }
      if (options && 'highlightEventId' in options) {
        setHighlightedEventId(options.highlightEventId ?? null)
      } else if (page !== 'memory') {
        setHighlightedEventId(null)
      }
      setNavOverlayOpen(false)
      setActivePage(page)
      window.scrollTo({ top: 0, behavior: 'instant' as ScrollBehavior })
    },
    []
  )

  const replayIntro = useCallback(() => {
    setIntroCompleted(false)
    setReplayIntroTrigger((n) => n + 1)
    setActivePage('landing')
    window.scrollTo({ top: 0, behavior: 'instant' as ScrollBehavior })
  }, [])

  const getProposalStatus = useCallback(
    (accountId: string): ProposalStatus => {
      if (localDecisionStatus[accountId]) return localDecisionStatus[accountId]
      const apr = approvals.find((a) => a.account_id === accountId)
      if (apr) {
        if (apr.status === 'pending') return 'pending_approval'
        if (apr.status === 'approved') return 'approved'
        return 'rejected'
      }
      const decision = decisions.find((d) => d.account_id === accountId)
      if (decision?.needs_approval) return 'pending_approval'
      return 'executed'
    },
    [approvals, decisions, localDecisionStatus]
  )

  const approveDecision = useCallback(
    (accountId: string, approver = 'Manager (Demo)', comment = 'Approved via Enigroma governance console') => {
      const decision = decisions.find((d) => d.account_id === accountId)
      if (!decision) return
      const nowIso = new Date().toISOString()
      const ref = `W3-${accountId}`
      const existingApr = approvals.find((a) => a.account_id === accountId)
      const approvalId = existingApr?.approval_id ?? `APR-${ref}`

      if (existingApr) {
        setApprovals((prev) =>
          prev.map((a) =>
            a.approval_id === approvalId
              ? { ...a, status: 'approved', approver, decided_at: nowIso, comment }
              : a
          )
        )
      } else if (decision.exception_pct > 2.0) {
        setApprovals((prev) => [
          {
            approval_id: approvalId,
            decision_ref: ref,
            account_id: accountId,
            wave: 3,
            decision,
            status: 'approved',
            requested_at: nowIso,
            approver,
            decided_at: nowIso,
            comment,
          },
          ...prev,
        ])
      }

      setLocalDecisionStatus((prev) => ({ ...prev, [accountId]: 'approved' }))

      setAuditLog((prev) => {
        const entry1: AuditLogEntry = {
          entry_id: nextAuditId(prev),
          timestamp: nowIso,
          actor: 'manager',
          action: 'approved',
          account_id: accountId,
          wave: 3,
          decision_ref: ref,
          increase_pct: decision.increase_pct_offered,
          exception_pct: decision.exception_pct,
          approval_id: decision.exception_pct > 0 ? approvalId : null,
          note: comment,
        }
        const entry2: AuditLogEntry = {
          entry_id: nextAuditId([...prev, entry1]),
          timestamp: nowIso,
          actor: 'system',
          action: 'executed',
          account_id: accountId,
          wave: 3,
          decision_ref: ref,
          increase_pct: decision.increase_pct_offered,
          exception_pct: decision.exception_pct,
          approval_id: decision.exception_pct > 0 ? approvalId : null,
          note: 'Executed following approval record',
        }
        return [entry2, entry1, ...prev]
      })

      if (decision.exception_pct > 0 || decision.trade_offer !== 'none') {
        setConcessionLedger((prev) => {
          if (prev.some((c) => c.decision_ref === ref)) return prev
          const newEntry: ConcessionEntry = {
            concession_id: nextConcessionId(prev),
            decision_ref: ref,
            account_id: accountId,
            wave: 3,
            kind: decision.action === 'trade' ? 'trade' : 'exception',
            size_pct: decision.exception_pct,
            trade_offer: decision.trade_offer,
            increase_pct_offered: decision.increase_pct_offered,
            reason: decision.rationale,
            granted_at: nowIso,
            expiry_date: decision.expiry_date ?? '2027-07-15',
            approval_id: decision.exception_pct > 0 ? approvalId : null,
            outcome: 'open',
            outcome_at: null,
            note: 'Approved in session (synthetic demo state)',
          }
          return [newEntry, ...prev]
        })
      }

      pushToast(`Proposal for ${accountId} approved and logged to audit trail.`, 'accent')
    },
    [approvals, decisions, pushToast]
  )

  const rejectDecision = useCallback(
    (accountId: string, approver = 'Manager (Demo)', comment = 'Rejected — review alternative trade-off') => {
      const decision = decisions.find((d) => d.account_id === accountId)
      if (!decision) return
      const nowIso = new Date().toISOString()
      const ref = `W3-${accountId}`
      const existingApr = approvals.find((a) => a.account_id === accountId)
      const approvalId = existingApr?.approval_id ?? `APR-${ref}`

      if (existingApr) {
        setApprovals((prev) =>
          prev.map((a) =>
            a.approval_id === approvalId
              ? { ...a, status: 'rejected', approver, decided_at: nowIso, comment }
              : a
          )
        )
      } else if (decision.exception_pct > 2.0) {
        setApprovals((prev) => [
          {
            approval_id: approvalId,
            decision_ref: ref,
            account_id: accountId,
            wave: 3,
            decision,
            status: 'rejected',
            requested_at: nowIso,
            approver,
            decided_at: nowIso,
            comment,
          },
          ...prev,
        ])
      }

      setLocalDecisionStatus((prev) => ({ ...prev, [accountId]: 'rejected' }))

      setAuditLog((prev) => {
        const entry: AuditLogEntry = {
          entry_id: nextAuditId(prev),
          timestamp: nowIso,
          actor: 'manager',
          action: 'rejected',
          account_id: accountId,
          wave: 3,
          decision_ref: ref,
          increase_pct: decision.increase_pct_offered,
          exception_pct: decision.exception_pct,
          approval_id: decision.exception_pct > 0 ? approvalId : null,
          note: comment,
        }
        return [entry, ...prev]
      })

      pushToast(`Proposal for ${accountId} rejected and recorded in audit log.`, 'warm')
    },
    [approvals, decisions, pushToast]
  )

  const value: AppContextValue = {
    activePage,
    navigateTo,
    selectedAccountId,
    setSelectedAccountId,
    highlightedEventId,
    setHighlightedEventId,
    accounts,
    events: EVENTS,
    decisions,
    approvals,
    auditLog,
    concessionLedger,
    getProposalStatus,
    approveDecision,
    rejectDecision,
    navOverlayOpen,
    setNavOverlayOpen,
    tourOpen,
    setTourOpen,
    introCompleted,
    setIntroCompleted,
    replayIntroTrigger,
    replayIntro,
    toasts,
    dismissToast,
    pushToast,
  }

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>
}

export function useApp() {
  const ctx = useContext(AppContext)
  if (!ctx) throw new Error('useApp must be used inside AppProvider')
  return ctx
}
