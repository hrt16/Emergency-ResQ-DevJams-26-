import type { ReactNode } from 'react'
import { cn } from '@/lib/utils'

interface StatTileProps {
  label: string
  value: ReactNode
  icon?: ReactNode
  alert?: boolean
  muted?: boolean
}

/** A single parsed-value tile used in the Arduino and Mobile data cards. */
export function StatTile({ label, value, icon, alert, muted }: StatTileProps) {
  return (
    <div
      className={cn(
        'flex items-center gap-2 rounded-md border px-2.5 py-2 transition-colors',
        alert ? 'border-red-dim bg-red-glow' : 'border-line bg-panel',
      )}
    >
      {icon && (
        <span className={cn('shrink-0', alert ? 'text-red' : muted ? 'text-text-muted' : 'text-cyan')}>
          {icon}
        </span>
      )}
      <div className="flex min-w-0 flex-1 flex-col leading-tight">
        <span className="truncate font-mono text-2xs uppercase tracking-wide text-text-muted">
          {label}
        </span>
        <span
          className={cn(
            'truncate font-mono text-sm font-semibold',
            alert ? 'text-red' : muted ? 'text-text-muted' : 'text-text-primary',
          )}
        >
          {value}
        </span>
      </div>
    </div>
  )
}
