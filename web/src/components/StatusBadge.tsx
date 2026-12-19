import React from 'react'

interface StatusBadgeProps {
  label: string
  tone?: 'hold' | 'trade' | 'exception' | 'approved' | 'pending' | 'rejected' | 'muted' | 'lost'
  compact?: boolean
}

/**
 * Quiet editorial status indicator: replaces noisy SaaS icon-pill soup
 * with a whisper-thin colored dot and calm sentence-case serif typography.
 */
export const StatusBadge: React.FC<StatusBadgeProps> = ({
  label,
  tone = 'muted',
  compact = false,
}) => {
  const styles: Record<
    NonNullable<StatusBadgeProps['tone']>,
    { dot: string; text: string; bg: string; ring?: string }
  > = {
    hold: {
      dot: '#A383AC',
      text: 'text-[#EAE0EC]',
      bg: 'bg-[#4B135B]/20',
    },
    trade: {
      dot: '#C5B1CB',
      text: 'text-[#E7DCE9]',
      bg: 'bg-[#702B7C]/16',
    },
    exception: {
      dot: '#D4C3C7',
      text: 'text-[#E3D5D8]',
      bg: 'bg-[#270205]/52',
      ring: '0 0 0 1px rgba(212, 195, 199, 0.28)',
    },
    approved: {
      dot: '#E6DCE8',
      text: 'text-[#F0E8F1]',
      bg: 'bg-[#4B135B]/26',
    },
    pending: {
      dot: '#D4C3C7',
      text: 'text-[#E3D5D8]',
      bg: 'bg-[#340B01]/52',
    },
    rejected: {
      dot: '#9E5A5E',
      text: 'text-[#DFCDD0]',
      bg: 'bg-[#270205]/58',
    },
    lost: {
      dot: '#8E494D',
      text: 'text-[#D6C1C4]',
      bg: 'bg-[#270205]/45',
    },
    muted: {
      dot: '#C2B5CA',
      text: 'text-[#E2D9E5]',
      bg: 'bg-[#FCF9FC]/[0.04]',
    },
  }

  const { dot, text, bg, ring } = styles[tone]
  const display =
    label === label.toUpperCase() && label.length > 2
      ? label.charAt(0) + label.slice(1).toLowerCase()
      : label

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full whitespace-nowrap ${bg} ${text} ${
        compact ? 'px-2.5 py-[3px] text-[11px]' : 'px-3 py-1 text-xs'
      } font-normal italic tracking-[0.01em]`}
    >
      <span
        className="h-[5.5px] w-[5.5px] shrink-0 rounded-full"
        style={{ backgroundColor: dot, boxShadow: ring }}
        aria-hidden="true"
      />
      <span>{display}</span>
    </span>
  )
}
