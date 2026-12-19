import React from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import {
  IconCheckCircle as CheckCircle2,
  IconInfo as Info,
  IconClose as X,
  IconDiamondAlert as AlertCircle,
} from './Icons'
import { useApp } from '../context/AppContext'

export const ToastContainer: React.FC = () => {
  const { toasts, dismissToast } = useApp()

  return (
    <div
      className="pointer-events-none fixed bottom-24 left-1/2 z-[90] flex w-[calc(100%-2rem)] max-w-sm -translate-x-1/2 flex-col gap-2 sm:bottom-6 sm:left-auto sm:right-6 sm:translate-x-0"
      aria-live="polite"
    >
      <AnimatePresence>
        {toasts.map((toast) => {
          const Icon =
            toast.tone === 'warm'
              ? AlertCircle
              : toast.tone === 'accent'
              ? CheckCircle2
              : Info
          return (
            <motion.div
              key={toast.id}
              initial={{ opacity: 0, y: -10, scale: 0.96 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -8, scale: 0.96 }}
              transition={{ duration: 0.24 }}
              className="pointer-events-auto flex max-w-sm items-center gap-3 rounded-xl border border-[#FCF9FC]/16 bg-[#130D22]/92 px-4 py-3 text-sm text-[#FCF9FC] shadow-2xl backdrop-blur-xl"
            >
              <Icon
                className={`h-4 w-4 shrink-0 ${
                  toast.tone === 'warm' ? 'text-[#BFA8AE]' : 'text-[#D4C3C7]'
                }`}
                strokeWidth={1.6}
              />
              <span className="leading-snug">{toast.message}</span>
              <button
                type="button"
                onClick={() => dismissToast(toast.id)}
                className="ml-auto rounded p-0.5 text-[#C2B5CA] transition-colors hover:text-[#FCF9FC]"
                aria-label="Dismiss notification"
              >
                <X className="h-3.5 w-3.5" strokeWidth={1.6} />
              </button>
            </motion.div>
          )
        })}
      </AnimatePresence>
    </div>
  )
}
