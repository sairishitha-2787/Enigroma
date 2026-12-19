import React, { useMemo, useState } from 'react'
import {
  IconCheck as Check,
  IconChrono as Clock,
  IconLedger as FileSpreadsheet,
  IconHistory as History,
  IconApprovals as ShieldCheck,
  IconClose as X,
} from '../components/Icons'
import { useApp } from '../context/AppContext'
import { APPROVAL_LIMIT_PTS, formatDate, formatTimestamp, humanizeRationale } from '../data/store'
import { BentoCard } from '../components/BentoCard'
import { StatusBadge } from '../components/StatusBadge'
import { BulletMeter } from '../components/EditorialViz'
import { PageNextLink } from '../components/PageNextLink'

type AuditTab = 'queue' | 'audit' | 'ledger'

export const ApprovalsAuditPage: React.FC = () => {
  const {
    approvals,
    auditLog,
    concessionLedger,
    approveDecision,
    rejectDecision,
    navigateTo,
  } = useApp()

  const [tab, setTab] = useState<AuditTab>('queue')
  const [auditSearch, setAuditSearch] = useState('')
  const [approverName, setApproverName] = useState('Snehitha (Demo Manager)')

  const pendingApprovals = useMemo(
    () => approvals.filter((a) => a.status === 'pending'),
    [approvals]
  )

  const filteredAudit = useMemo(() => {
    const q = auditSearch.trim().toLowerCase()
    if (!q) return auditLog.slice(0, 60)
    return auditLog.filter(
      (e) =>
        e.account_id.toLowerCase().includes(q) ||
        e.action.toLowerCase().includes(q) ||
        e.entry_id.toLowerCase().includes(q) ||
        (e.approval_id ?? '').toLowerCase().includes(q)
    )
  }, [auditLog, auditSearch])

  const executedExceptions = useMemo(
    () => auditLog.filter((e) => e.action === 'executed' && e.exception_pct > 0),
    [auditLog]
  )

  const unapprovedViolations = useMemo(
    () => executedExceptions.filter((e) => !e.approval_id).length,
    [executedExceptions]
  )

  const exportAuditCsv = () => {
    const header = 'entry_id,timestamp,actor,action,account_id,wave,increase_pct,exception_pct,approval_id,note'
    const rows = auditLog.map((e) =>
      [
        e.entry_id,
        e.timestamp,
        e.actor,
        e.action,
        e.account_id,
        e.wave,
        e.increase_pct,
        e.exception_pct,
        e.approval_id ?? '',
        `"${(e.note ?? '').replace(/"/g, '""')}"`,
      ].join(',')
    )
    const blob = new Blob([[header, ...rows].join('\n')], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'enigroma-audit-log.csv'
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-4xl font-normal tracking-tight text-[#FCF9FC] sm:text-[2.65rem]">
            Approvals & Audit
          </h1>
          <p className="mt-1.5 max-w-xl text-sm italic text-[#E2D9E5] sm:text-base">
            Exceptions above {APPROVAL_LIMIT_PTS.toFixed(1)} pts await approval. Every change is logged.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <label className="text-xs text-[#C2B5CA]" htmlFor="approver-name">
            Approver:
          </label>
          <input
            id="approver-name"
            type="text"
            value={approverName}
            onChange={(e) => setApproverName(e.target.value)}
            className="w-56 rounded-full bg-[#0D0819]/62 shadow-[inset_0_1px_0_rgba(244,237,245,0.06)] px-3.5 py-2 text-xs text-[#FCF9FC] focus:border-[#340B01]/65 focus:outline-none sm:w-60"
          />
        </div>
      </div>

      {/* Open-canvas governance summary strip */}
      <div className="flex flex-wrap items-end justify-between gap-6 py-2">
        <div className="flex flex-wrap items-baseline gap-x-10 gap-y-3">
          <div>
            <div className="text-xs italic text-[#E2D9E5]">Awaiting review</div>
            <div className="mt-0.5 tabular-nums text-4xl font-normal text-[#D4C3C7]">
              {pendingApprovals.length}
            </div>
          </div>
          <div>
            <div className="text-xs italic text-[#E2D9E5]">Audit entries logged</div>
            <div className="mt-0.5 tabular-nums text-3xl font-normal text-[#FCF9FC]">
              {auditLog.length}
            </div>
          </div>
          <div>
            <div className="text-xs italic text-[#E2D9E5]">Control integrity</div>
            <div className="mt-0.5 tabular-nums text-3xl font-normal text-[#FCF9FC]">
              {unapprovedViolations === 0 ? '100%' : `${unapprovedViolations} flagged`}
            </div>
          </div>
        </div>

        <button
          type="button"
          data-tour="approvals-export"
          onClick={exportAuditCsv}
          className="btn-seamless px-4 py-2 text-xs text-[#E2D9E5] hover:text-[#FCF9FC]"
        >
          Export audit CSV
        </button>
      </div>

      <div className="soft-rule" />

      {/* Section Switcher */}
      <div className="flex flex-wrap gap-2" data-swipe-ignore="true">
        {(
          [
            { id: 'queue', label: `A. Approval Queue (${approvals.length})`, Icon: ShieldCheck },
            { id: 'audit', label: `B. Audit Log (${auditLog.length})`, Icon: History },
            {
              id: 'ledger',
              label: `C. Concession Ledger (${concessionLedger.length})`,
              Icon: FileSpreadsheet,
            },
          ] as const
        ).map(({ id, label, Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            className={`inline-flex items-center gap-2 rounded-full border px-4 py-2 text-xs tracking-wide transition-colors ${
              tab === id
                ? 'border-[#340B01]/65 bg-[#4B135B]/70 text-[#FCF9FC]'
                : 'border-[#FCF9FC]/11 bg-[#130D22]/50 text-[#E2D9E5] hover:text-[#FCF9FC]'
            }`}
          >
            <Icon className="h-3.5 w-3.5 text-[#D4C3C7]" strokeWidth={1.5} />
            <span>{label}</span>
          </button>
        ))}
      </div>

      {/* DOMINANT COMPONENT: Selected Governance Table */}
      {tab === 'queue' && (
        <BentoCard dominant dataTour="approvals-queue" className="overflow-hidden p-0 sm:p-0">
          <div className="flex flex-wrap items-baseline justify-between gap-2 p-5 pb-3">
            <div>
              <h2 className="text-xl font-medium text-[#FCF9FC]">A. Approval Queue</h2>
              <p className="mt-1 text-xs italic text-[#E2D9E5]">
                Exceptions exceeding {APPROVAL_LIMIT_PTS.toFixed(1)} concession points · tick marks the {APPROVAL_LIMIT_PTS.toFixed(1)} pt governance gate
              </p>
            </div>
            <span className="font-annotation text-xs text-[#C2B5CA]/85">0–5.0 pt scale</span>
          </div>
          <div className="overflow-x-auto" data-swipe-ignore="true">
            <table className="w-full min-w-[840px] border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[#FCF9FC]/18 text-[11px] italic tracking-wide text-[#E2D9E5]">
                  <th className="px-5 py-3.5 font-normal">Account</th>
                  <th className="px-4 py-3.5 font-normal">Requested Offer</th>
                  <th className="w-[150px] px-4 py-3.5 text-right font-normal">Concession Gate</th>
                  <th className="px-4 py-3.5 font-normal">Reason</th>
                  <th className="px-4 py-3.5 text-right font-normal">Requested</th>
                  <th className="px-4 py-3.5 font-normal">Status</th>
                  <th className="px-5 py-3.5 text-right font-normal">Decision</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#FCF9FC]/[0.045]">
                {approvals.map((apr) => (
                  <tr
                    key={apr.approval_id}
                    className={`group transition-colors hover:bg-[#FCF9FC]/[0.04] ${
                      apr.status === 'pending' ? 'bg-[#FCF9FC]/[0.025]' : ''
                    }`}
                  >
                    <td className="relative px-5 py-4">
                      <span
                        className={`absolute bottom-2.5 left-0 top-2.5 w-[2.5px] rounded-full transition-opacity ${
                          apr.status === 'pending'
                            ? 'bg-[#FCF9FC]/85 opacity-100'
                            : 'bg-[#D4C3C7] opacity-0 group-hover:opacity-75'
                        }`}
                        aria-hidden="true"
                      />
                      <button
                        type="button"
                        onClick={() => navigateTo('memory', { accountId: apr.account_id })}
                        className="font-medium text-[#FCF9FC] hover:text-[#D4C3C7]"
                      >
                        {apr.account_id}
                      </button>
                      <div className="text-[11px] text-[#C2B5CA]">{apr.approval_id}</div>
                    </td>
                    <td className="px-4 py-4 text-[#E2D9E5]">
                      <div className="tabular-nums text-[#FCF9FC]">
                        {apr.decision.increase_pct_offered.toFixed(1)}% offered
                      </div>
                      <div className="text-[11px] italic text-[#C2B5CA]">
                        Sunset {formatDate(apr.decision.expiry_date)}
                      </div>
                    </td>
                    <td className="px-4 py-4 text-right">
                      <div className="tabular-nums text-sm font-medium text-[#D4C3C7]">
                        {apr.decision.exception_pct.toFixed(1)} pts
                      </div>
                      <div className="mt-1.5 ml-auto w-24">
                        <BulletMeter
                          value={apr.decision.exception_pct}
                          max={5}
                          targetTick={APPROVAL_LIMIT_PTS}
                          color="rgba(112, 43, 124, 0.72)"
                          overTargetColor="rgba(212, 195, 199, 0.85)"
                          height={4}
                          title={`${apr.decision.exception_pct.toFixed(1)} pts vs ${APPROVAL_LIMIT_PTS.toFixed(1)} pt approval gate`}
                        />
                      </div>
                    </td>
                    <td className="max-w-xs px-4 py-4 text-[13.5px] leading-relaxed text-[#E2D9E5]">
                      {humanizeRationale(apr.decision.rationale)}
                    </td>
                    <td className="px-4 py-4 text-right tabular-nums text-xs text-[#E2D9E5]">
                      {formatTimestamp(apr.requested_at)}
                    </td>
                    <td className="px-4 py-4">
                      <StatusBadge label={apr.status} tone={apr.status} compact />
                      {apr.approver && (
                        <div className="mt-1 text-[10px] italic text-[#C2B5CA]">
                          {apr.approver}
                        </div>
                      )}
                    </td>
                    <td className="px-5 py-4 text-right">
                      {apr.status === 'pending' ? (
                        <div className="inline-flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() =>
                              approveDecision(
                                apr.account_id,
                                approverName || 'Manager (Demo)',
                                'Approved in governance queue'
                              )
                            }
                            className="btn-primary-action px-4 py-1.5 text-[12.5px]"
                          >
                            <Check className="h-3.5 w-3.5 text-[#FCF9FC]" strokeWidth={2} />
                            Approve
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              rejectDecision(
                                apr.account_id,
                                approverName || 'Manager (Demo)',
                                'Rejected in governance queue'
                              )
                            }
                            className="btn-danger-action px-3.5 py-1.5 text-[12.5px]"
                          >
                            <X className="h-3.5 w-3.5" strokeWidth={1.8} />
                            Reject
                          </button>
                        </div>
                      ) : (
                        <span className="text-[12.5px] italic text-[#C2B5CA]">Resolved</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </BentoCard>
      )}

      {tab === 'audit' && (
        <BentoCard dominant className="overflow-hidden p-0 sm:p-0">
          <div className="flex flex-col justify-between gap-3 p-5 pb-3 sm:flex-row sm:items-center">
            <div>
              <h2 className="text-xl font-medium text-[#FCF9FC]">B. Audit Log</h2>
              <p className="mt-1 text-xs italic text-[#E2D9E5]">
                Inline price slope transitions from announced rate to proposed/final · pearl dot = human action
              </p>
            </div>
            <input
              type="text"
              value={auditSearch}
              onChange={(e) => setAuditSearch(e.target.value)}
              placeholder="Filter by account, action, ID..."
              className="rounded-full bg-[#0D0819]/58 px-3.5 py-2 text-xs text-[#FCF9FC] placeholder-[#C2B5CA] shadow-[inset_0_1px_0_rgba(244,237,245,0.06)] focus:border-[#340B01]/65 focus:outline-none"
            />
          </div>
          <div className="max-h-[540px] overflow-auto" data-swipe-ignore="true">
            <table className="w-full min-w-[840px] border-collapse text-left text-sm">
              <thead className="sticky top-0 z-10 bg-[#120B20]/95 backdrop-blur-md">
                <tr className="border-b border-[#FCF9FC]/18 text-[11px] italic tracking-wide text-[#E2D9E5]">
                  <th className="px-5 py-3 font-normal">Timestamp</th>
                  <th className="px-4 py-3 font-normal">Account</th>
                  <th className="px-4 py-3 font-normal">Action & Actor</th>
                  <th className="px-4 py-3 font-normal">Price Transition</th>
                  <th className="px-4 py-3 font-normal">Approval Ref</th>
                  <th className="px-5 py-3 text-right font-normal">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#FCF9FC]/[0.045]">
                {filteredAudit.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-5 py-14 text-center">
                      <p className="text-sm text-[#FCF9FC]">Nothing matches that search yet</p>
                      <p className="mt-1 text-xs italic text-[#E2D9E5]">
                        Try another account ID, action, or entry number.
                      </p>
                      <button
                        type="button"
                        onClick={() => setAuditSearch('')}
                        className="mt-3 rounded-full bg-[#FCF9FC]/[0.08] px-4 py-1.5 text-xs text-[#FCF9FC] hover:bg-[#FCF9FC]/[0.14]"
                      >
                        Clear search
                      </button>
                    </td>
                  </tr>
                ) : filteredAudit.map((entry) => {
                  const prevAnnounced = entry.increase_pct + entry.exception_pct
                  const actorDot =
                    entry.actor === 'manager'
                      ? '#FCF9FC'
                      : entry.actor === 'memory_agent'
                      ? '#A383AC'
                      : entry.actor === 'baseline_policy'
                      ? '#C2B5CA'
                      : '#584B62'
                  return (
                    <tr key={entry.entry_id} className="group transition-colors hover:bg-[#FCF9FC]/[0.03]">
                      <td className="relative px-5 py-3 tabular-nums text-xs text-[#E2D9E5]">
                        <span
                          className="absolute bottom-2 left-0 top-2 w-[2px] rounded-full bg-[#E2D9E5]/65 opacity-0 transition-opacity group-hover:opacity-100"
                          aria-hidden="true"
                        />
                        <div>{formatTimestamp(entry.timestamp)}</div>
                        <div className="text-[10px] text-[#C2B5CA]">{entry.entry_id}</div>
                      </td>
                      <td className="px-4 py-3 font-medium text-[#FCF9FC]">
                        {entry.account_id}
                      </td>
                      <td className="px-4 py-3 text-xs">
                        <div className="flex items-center gap-2 capitalize text-[#FCF9FC]">
                          <span
                            className="h-2 w-2 shrink-0 rounded-full"
                            style={{ backgroundColor: actorDot }}
                            aria-hidden="true"
                          />
                          {entry.action.replace('_', ' ')}
                        </div>
                        <div className="mt-0.5 pl-4 text-[10px] italic text-[#C2B5CA]">
                          {entry.actor === 'manager'
                            ? 'Human manager'
                            : entry.actor === 'memory_agent'
                            ? 'AI recommendation'
                            : entry.actor === 'baseline_policy'
                            ? 'Baseline policy'
                            : 'System'}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-xs">
                        <div className="inline-flex items-center gap-2 tabular-nums">
                          <span className="text-[#C2B5CA]">{prevAnnounced.toFixed(1)}%</span>
                          <span className="flex items-center gap-1" aria-hidden="true">
                            <span className="h-[1.5px] w-7 bg-gradient-to-r from-[#C2B5CA]/60 to-[#D4C3C7]/85" />
                            <span className="text-[10px] text-[#E2D9E5]">›</span>
                          </span>
                          <span className="font-medium text-[#FCF9FC]">
                            {entry.increase_pct.toFixed(1)}%
                          </span>
                          {entry.exception_pct > 0 ? (
                            <span className="text-[10.5px] italic text-[#D4C3C7]">
                              (-{entry.exception_pct.toFixed(1)} pts)
                            </span>
                          ) : (
                            <span className="text-[10.5px] italic text-[#C2B5CA]">held</span>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-xs text-[#E2D9E5]">
                        {entry.approval_id ? (
                          <span className="tabular-nums text-[#FCF9FC]">{entry.approval_id}</span>
                        ) : (
                          <span className="italic text-[#C2B5CA]">Within limit</span>
                        )}
                      </td>
                      <td className="px-5 py-3 text-right">
                        <StatusBadge
                          label={entry.action.replace('_', ' ')}
                          tone={
                            entry.action === 'executed' || entry.action === 'approved'
                              ? 'approved'
                              : entry.action === 'rejected'
                              ? 'rejected'
                              : entry.action === 'approval_requested'
                              ? 'pending'
                              : 'muted'
                          }
                          compact
                        />
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </BentoCard>
      )}

      {tab === 'ledger' && (
        <BentoCard dominant className="overflow-hidden p-0 sm:p-0">
          <div className="flex flex-wrap items-baseline justify-between gap-2 p-5 pb-3">
            <div>
              <h2 className="text-xl font-medium text-[#FCF9FC]">C. Concession Ledger</h2>
              <p className="mt-1 text-xs italic text-[#E2D9E5]">
                Sunset-tracked exceptions and trade agreements across Waves 1–3 · lifespan bar shows elapsed term
              </p>
            </div>
            <span className="font-annotation text-xs text-[#C2B5CA]/85">holds excluded</span>
          </div>
          <div className="max-h-[540px] overflow-auto" data-swipe-ignore="true">
            <table className="w-full min-w-[820px] border-collapse text-left text-sm">
              <thead className="sticky top-0 z-10 bg-[#120B20]/95 backdrop-blur-md">
                <tr className="border-b border-[#FCF9FC]/18 text-[11px] italic tracking-wide text-[#E2D9E5]">
                  <th className="px-5 py-3 font-normal">Account</th>
                  <th className="px-4 py-3 font-normal">Concession Granted</th>
                  <th className="px-4 py-3 text-right font-normal">Value</th>
                  <th className="w-[210px] px-4 py-3 font-normal">Sunset Lifespan</th>
                  <th className="px-5 py-3 text-right font-normal">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#FCF9FC]/[0.045]">
                {concessionLedger.map((entry) => {
                  const startMs = new Date(entry.granted_at).getTime()
                  const endMs = new Date(entry.expiry_date).getTime()
                  const nowMs = Date.now()
                  const totalSpan = Math.max(1, endMs - startMs)
                  const elapsedPct = Math.max(0, Math.min(100, ((nowMs - startMs) / totalSpan) * 100))
                  const isExpired = nowMs >= endMs
                  return (
                    <tr key={entry.concession_id} className="group transition-colors hover:bg-[#FCF9FC]/[0.03]">
                      <td className="relative px-5 py-3.5">
                        <span
                          className="absolute bottom-2 left-0 top-2 w-[2px] rounded-full bg-[#E2D9E5]/60 opacity-0 transition-opacity group-hover:opacity-100"
                          aria-hidden="true"
                        />
                        <button
                          type="button"
                          onClick={() => navigateTo('memory', { accountId: entry.account_id })}
                          className="font-medium text-[#FCF9FC] hover:text-[#D4C3C7]"
                        >
                          {entry.account_id}
                        </button>
                        <div className="text-[10px] text-[#C2B5CA]">{entry.concession_id}</div>
                      </td>
                      <td className="px-4 py-3.5 text-xs text-[#E2D9E5]">
                        <div className="capitalize text-[#FCF9FC]">
                          {entry.kind === 'trade'
                            ? `Trade: ${entry.trade_offer}`
                            : `Exception (Wave ${entry.wave})`}
                        </div>
                        <div className="mt-0.5 line-clamp-1 italic text-[#C2B5CA]">
                          {entry.reason}
                        </div>
                      </td>
                      <td className="px-4 py-3.5 text-right tabular-nums text-xs text-[#D4C3C7]">
                        {entry.size_pct > 0
                          ? `${entry.size_pct.toFixed(1)} pts`
                          : '0.0 pts (trade)'}
                      </td>
                      <td className="px-4 py-3.5">
                        <div className="flex justify-between text-[10.5px] tabular-nums text-[#C2B5CA]">
                          <span>{formatDate(entry.granted_at)}</span>
                          <span className={isExpired ? 'italic text-[#D4C3C7]' : ''}>
                            {formatDate(entry.expiry_date)}
                          </span>
                        </div>
                        <div className="mt-1.5 h-[3px] w-full overflow-hidden rounded-full bg-[#FCF9FC]/[0.08]">
                          <div
                            className="h-full rounded-full transition-all duration-500"
                            style={{
                              width: `${elapsedPct}%`,
                              backgroundColor: isExpired
                                ? 'rgba(212, 195, 199, 0.45)'
                                : 'rgba(112, 43, 124, 0.85)',
                            }}
                          />
                        </div>
                      </td>
                      <td className="px-5 py-3.5 text-right">
                        <StatusBadge
                          label={entry.outcome}
                          tone={
                            entry.outcome === 'open'
                              ? 'pending'
                              : entry.outcome === 'accepted'
                              ? 'approved'
                              : 'muted'
                          }
                          compact
                        />
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </BentoCard>
      )}
      <PageNextLink
        prev={{ page: 'proposals', label: 'Proposals' }}
        next={{ page: 'results', label: 'Results', hint: '3-wave impact' }}
      />
    </div>
  )
}
