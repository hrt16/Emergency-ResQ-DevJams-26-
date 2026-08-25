import type { ReactNode } from 'react'
import { cn } from '@/lib/utils'

interface StatusPillProps {
  label: string
  connected: boolean
  icon?: ReactNode
  detail?: string
}

/**
 * Connection status indicator used in the header and panel headers.
 * A pulsing dot for "connected" reinforces that the console is live.
 */
export function StatusPill({ label, connected, icon, detail }: StatusPillProps) {
  return (
    <div
      className={cn(
        'flex items-center gap-2 rounded-md border px-2.5 py-1 font-mono text-2xs',
        connected ? 'border-emerald-dim bg-emerald-glow text-emerald' : 'border-red-dim bg-red-glow text-red',
      )}
      title={detail}
    >
      {icon}
      <span
        className={cn(
          'h-1.5 w-1.5 shrink-0 rounded-full',
          connected ? 'animate-pulse-dot bg-emerald' : 'bg-red',
        )}
      />
      <span className="font-sans font-medium tracking-wide text-text-primary">{label}</span>
      <span className="uppercase">{connected ? 'Connected' : 'Disconnected'}</span>
    </div>
  )
}
