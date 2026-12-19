import React, { useRef } from 'react'

interface BentoCardProps {
  children: React.ReactNode
  className?: string
  dominant?: boolean
  onClick?: () => void
  id?: string
  dataTour?: string
}

export const BentoCard: React.FC<BentoCardProps> = ({
  children,
  className = '',
  dominant = false,
  onClick,
  id,
  dataTour,
}) => {
  const cardRef = useRef<HTMLDivElement | null>(null)
  const baseClass = dominant ? 'bento-panel-dominant' : 'bento-panel'
  const interactive = onClick ? 'cursor-pointer hover:-translate-y-[2px]' : ''

  const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    const el = cardRef.current
    if (!el) return
    const rect = el.getBoundingClientRect()
    el.style.setProperty('--mx', `${e.clientX - rect.left}px`)
    el.style.setProperty('--my', `${e.clientY - rect.top}px`)
  }

  return (
    <div
      ref={cardRef}
      id={id}
      data-tour={dataTour}
      onClick={onClick}
      onMouseMove={handleMouseMove}
      className={`${baseClass} bento-spotlight rounded-[26px] p-5 sm:p-6 ${interactive} ${className}`}
    >
      {children}
    </div>
  )
}
