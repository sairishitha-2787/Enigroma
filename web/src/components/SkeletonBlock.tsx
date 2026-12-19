import React from 'react'

export const SkeletonBlock: React.FC<{ className?: string }> = ({ className = 'h-6 w-full' }) => {
  return <div className={`skeleton-surface rounded-lg ${className}`} aria-hidden="true" />
}
