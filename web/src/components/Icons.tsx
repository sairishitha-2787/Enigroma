import React from 'react'

export interface IconProps extends React.SVGProps<SVGSVGElement> {
  size?: number | string
  strokeWidth?: number | string
}

const base = (size?: number | string, _strokeWidth?: number | string) => ({
  width: size ?? 18,
  height: size ?? 18,
  viewBox: '0 0 24 24',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 1.4,
  strokeLinecap: 'round' as const,
  strokeLinejoin: 'round' as const,
})

/** Refined four-tile Bento navigation mark */
export const IconBento: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <rect x="3.5" y="3.5" width="7.5" height="7.5" rx="2.2" />
    <rect x="13" y="3.5" width="7.5" height="4.8" rx="2" />
    <rect x="13" y="10.5" width="7.5" height="10" rx="2.2" />
    <rect x="3.5" y="13.2" width="7.5" height="7.3" rx="2.2" />
  </svg>
)

/** Crisp minimal four-point celestial star */
export const IconCelestial: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M12 3.5L13.7 10.3L20.5 12L13.7 13.7L12 20.5L10.3 13.7L3.5 12L10.3 10.3L12 3.5Z" />
  </svg>
)

/** Clean account ledger card */
export const IconAccounts: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <rect x="3.5" y="4" width="17" height="16" rx="3" />
    <line x1="7.5" y1="9.5" x2="16.5" y2="9.5" />
    <line x1="7.5" y1="14" x2="13" y2="14" />
  </svg>
)

/** Minimal memory thread (3 clean nodes connected on a subtle line) */
export const IconMemory: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <line x1="7.5" y1="6.5" x2="7.5" y2="17.5" opacity="0.55" />
    <circle cx="7.5" cy="5.5" r="2" />
    <circle cx="7.5" cy="12" r="2" fill="currentColor" fillOpacity="0.28" />
    <circle cx="7.5" cy="18.5" r="2" />
    <line x1="12" y1="5.5" x2="18.5" y2="5.5" opacity="0.5" />
    <line x1="12" y1="12" x2="16.5" y2="12" />
    <line x1="12" y1="18.5" x2="18.5" y2="18.5" opacity="0.5" />
  </svg>
)

/** Minimal folded folio — Proposals */
export const IconProposals: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M7 3.5H14.2L19 8.3V18C19 19.38 17.88 20.5 16.5 20.5H7.5C6.12 20.5 5 19.38 5 18V6C5 4.62 6.12 3.5 7.5 3.5Z" />
    <path d="M14 3.8V8.5H18.7" />
    <line x1="8.8" y1="13" x2="15.2" y2="13" />
    <line x1="8.8" y1="16.5" x2="12.6" y2="16.5" />
  </svg>
)

/** Clean shield with crisp check — Approvals & Audit */
export const IconApprovals: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M12 3.2L19 6.2V11.6C19 15.8 16 19 12 20.6C8 19 5 15.8 5 11.6V6.2L12 3.2Z" />
    <path d="M9.1 12.1L11.2 14.2L15.1 9.9" />
  </svg>
)

/** Smooth ascending wave line — Results */
export const IconResults: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M4 17.5C7 17.5 9.2 14.2 12 11.2C14.8 8.2 17 6.8 20 6" />
    <circle cx="5" cy="17.3" r="1.4" fill="currentColor" stroke="none" />
    <circle cx="12" cy="11.2" r="1.4" fill="currentColor" stroke="none" />
    <circle cx="19.5" cy="6.1" r="1.8" />
  </svg>
)

/** Minimal memory archive strata */
export const IconArchive: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <ellipse cx="12" cy="6.5" rx="7" ry="2.4" />
    <path d="M5 6.5V12C5 13.3 8.1 14.4 12 14.4C15.9 14.4 19 13.3 19 12V6.5" />
    <path d="M5 12V17.5C5 18.8 8.1 19.9 12 19.9C15.9 19.9 19 18.8 19 17.5V12" />
  </svg>
)

/** Clean clock */
export const IconChrono: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <circle cx="12" cy="12" r="8.2" />
    <path d="M12 7.6V12L15 13.6" />
  </svg>
)

/** Crisp minimal pulse line */
export const IconPulse: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M3.5 12.2H7.2L9.6 6.8L13.6 17.2L16.3 12.2H20.5" />
  </svg>
)

/** Minimal orbital history */
export const IconHistory: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M4.8 12A7.2 7.2 0 1 0 7.1 6.5L4.4 8.8" />
    <path d="M4.4 5.2V8.8H8" />
    <path d="M12 8.2V12L14.6 13.6" />
  </svg>
)

/** Sleek compass */
export const IconCompass: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <circle cx="12" cy="12" r="8.2" />
    <path d="M15.4 8.6L13.3 13.3L8.6 15.4L10.7 10.7L15.4 8.6Z" />
  </svg>
)

/** Soft minimal alert ring — cleaner at small sizes than a spiky diamond */
export const IconDiamondAlert: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <circle cx="12" cy="12" r="8.2" />
    <line x1="12" y1="8.3" x2="12" y2="12.6" />
    <circle cx="12" cy="15.8" r="0.85" fill="currentColor" stroke="none" />
  </svg>
)

/** Minimal interlocking trade rings */
export const IconTrade: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <circle cx="9.3" cy="12" r="4.8" />
    <circle cx="14.7" cy="12" r="4.8" />
  </svg>
)

/** Minimal poised pillar — Hold */
export const IconHold: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M6 6.5H18" />
    <line x1="12" y1="6.5" x2="12" y2="18.2" />
    <path d="M8 18.2H16" />
  </svg>
)

export const IconCheckCircle: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <circle cx="12" cy="12" r="8.2" />
    <path d="M8.8 12.1L11 14.3L15.4 9.7" />
  </svg>
)

export const IconCloseCircle: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <circle cx="12" cy="12" r="8.2" />
    <path d="M9.4 9.4L14.6 14.6M14.6 9.4L9.4 14.6" />
  </svg>
)

export const IconInfo: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <circle cx="12" cy="12" r="8.2" />
    <line x1="12" y1="11.2" x2="12" y2="15.8" />
    <circle cx="12" cy="8.2" r="0.85" fill="currentColor" stroke="none" />
  </svg>
)

export const IconCalendar: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <rect x="4" y="5.5" width="16" height="14.5" rx="2.6" />
    <line x1="4" y1="10" x2="20" y2="10" />
    <line x1="8.5" y1="3.6" x2="8.5" y2="7.2" />
    <line x1="15.5" y1="3.6" x2="15.5" y2="7.2" />
  </svg>
)

export const IconLedger: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <rect x="4" y="4.5" width="16" height="15" rx="2.6" />
    <line x1="4" y1="9.5" x2="20" y2="9.5" />
    <line x1="9.5" y1="9.5" x2="9.5" y2="19.5" />
    <line x1="4" y1="14.5" x2="20" y2="14.5" />
  </svg>
)

export const IconMessage: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M5 6.5C5 5.4 5.9 4.5 7 4.5H17C18.1 4.5 19 5.4 19 6.5V14C19 15.1 18.1 16 17 16H10L6 19.2V16H7C5.9 16 5 15.1 5 14V6.5Z" />
    <line x1="8.5" y1="9" x2="15.5" y2="9" />
    <line x1="8.5" y1="12.2" x2="12.8" y2="12.2" />
  </svg>
)

export const IconTrendUp: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M4.5 16.5L9.8 11.2L13.3 14.5L19.5 7.8" />
    <path d="M15 7.8H19.5V12.2" />
  </svg>
)

export const IconArrowRight: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <line x1="5" y1="12" x2="19" y2="12" />
    <path d="M13.8 6.8L19 12L13.8 17.2" />
  </svg>
)

export const IconArrowUpRight: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <line x1="7" y1="17" x2="17" y2="7" />
    <path d="M9.5 7H17V14.5" />
  </svg>
)

export const IconChevronLeft: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M14.5 6.5L9 12L14.5 17.5" />
  </svg>
)

export const IconChevronRight: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M9.5 6.5L15 12L9.5 17.5" />
  </svg>
)

export const IconChevronUp: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M6.5 14.5L12 9L17.5 14.5" />
  </svg>
)

export const IconChevronDown: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M6.5 9.5L12 15L17.5 9.5" />
  </svg>
)

export const IconClose: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M6.5 6.5L17.5 17.5M17.5 6.5L6.5 17.5" />
  </svg>
)

export const IconCheck: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M5.5 12.6L9.8 16.8L18.8 7.5" />
  </svg>
)

export const IconRefresh: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M19 12A7 7 0 1 1 16.8 6.9L19.2 9.1" />
    <path d="M19.2 5V9.1H15.1" />
  </svg>
)

export const IconSearch: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <circle cx="10.8" cy="10.8" r="6" />
    <line x1="15.3" y1="15.3" x2="19.8" y2="19.8" />
  </svg>
)

export const IconReplay: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M5 12A7 7 0 1 0 7.2 6.9L4.8 9.1" />
    <path d="M4.8 5V9.1H8.9" />
  </svg>
)

export const IconSortNeutral: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M8.5 9.5L12 6L15.5 9.5" />
    <path d="M8.5 14.5L12 18L15.5 14.5" />
  </svg>
)

export const IconSortAsc: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M8.5 14L12 9.8L15.5 14" />
  </svg>
)

export const IconSortDesc: React.FC<IconProps> = ({ size, ...props }) => (
  <svg {...base(size)} {...props}>
    <path d="M8.5 10L12 14.2L15.5 10" />
  </svg>
)
