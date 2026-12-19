import React, { useEffect, useState } from 'react'

interface RetrievalStagesProps {
  /** Whether an explicit re-index hairline sweep is currently running */
  isRefreshing?: boolean
  eventCount: number
  citedCount: number
  accountId: string
}

/**
 * Calm provenance strip with humanised status copy during explicit refresh.
 * Data renders immediately with zero fake theatrical stalls on load.
 */
export const RetrievalStages: React.FC<RetrievalStagesProps> = ({
  isRefreshing = false,
  eventCount,
  citedCount,
  accountId,
}) => {
  const [refreshMsg, setRefreshMsg] = useState('Reviewing negotiation history…')

  useEffect(() => {
    if (!isRefreshing) {
      setRefreshMsg('Reviewing negotiation history…')
      return
    }
    const t = window.setTimeout(() => {
      setRefreshMsg('Finding relevant account memories…')
    }, 420)
    return () => window.clearTimeout(t)
  }, [isRefreshing])

  return (
    <div className="relative overflow-hidden pb-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#C2B5CA]">
        <span className="tabular-nums">
          {eventCount} retained {eventCount === 1 ? 'event' : 'events'} · {citedCount} cited in Wave 3
        </span>
        <span className="italic text-[#E2D9E5]/85">
          {isRefreshing ? refreshMsg : 'Ranked by relevance'}
        </span>
      </div>

      {isRefreshing && (
        <div className="absolute bottom-0 left-0 right-0 h-px overflow-hidden">
          <div className="hairline-progress-bar h-full w-1/2 bg-gradient-to-r from-transparent via-[#D4C3C7]/75 to-transparent" />
        </div>
      )}
    </div>
  )
}
