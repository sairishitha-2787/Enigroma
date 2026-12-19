import React from 'react'
import { IconArrowUpRight } from './Icons'
import { useApp } from '../context/AppContext'
import type { AppPage } from '../types/contracts'

interface PageNextLinkProps {
  prev?: { page: Exclude<AppPage, 'landing'>; label: string }
  next?: { page: Exclude<AppPage, 'landing'>; label: string; hint?: string }
}

/**
 * Calm editorial footer guiding users naturally through Enigroma's workflow
 * so navigation never requires guessing what to explore next.
 */
export const PageNextLink: React.FC<PageNextLinkProps> = ({ prev, next }) => {
  const { activePage, navigateTo } = useApp()
  const showOverviewCenter =
    activePage !== 'overview' &&
    prev?.page !== 'overview' &&
    next?.page !== 'overview'

  return (
    <div className="pt-4">
      <div className="soft-rule mb-5" />
      <div className="flex flex-wrap items-center justify-between gap-4 text-[13px]">
        {prev ? (
          <button
            type="button"
            onClick={() => navigateTo(prev.page)}
            className="text-[#C2B5CA] transition-colors hover:text-[#FCF9FC]"
          >
            ← {prev.label}
          </button>
        ) : (
          <span />
        )}

        {showOverviewCenter && (
          <button
            type="button"
            onClick={() => navigateTo('overview')}
            className="text-xs italic text-[#C2B5CA] underline decoration-[#C2B5CA]/40 underline-offset-4 transition-colors hover:text-[#FCF9FC] hover:decoration-[#FCF9FC]/70"
          >
            Back to Overview
          </button>
        )}

        {next && (
          <button
            type="button"
            onClick={() => navigateTo(next.page)}
            className="btn-seamless group inline-flex items-center gap-2 px-5 py-2.5 text-[13.5px] text-[#FCF9FC]"
          >
            <span className="italic text-[#E2D9E5]">Next:</span>
            <span className="font-medium">{next.label}</span>
            {next.hint && (
              <span className="hidden text-xs italic text-[#C2B5CA] sm:inline">
                ({next.hint})
              </span>
            )}
            <IconArrowUpRight
              className="h-4 w-4 text-[#FCF9FC] transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5"
              strokeWidth={1.7}
            />
          </button>
        )}
      </div>
    </div>
  )
}
