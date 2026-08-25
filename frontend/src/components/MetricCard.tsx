import type { ReactNode } from 'react'
import { cn } from '@/lib/utils'

interface MetricCardProps {
  label: string
  value: string
  icon?: ReactNode
  tone?: 'cyan' | 'emerald' | 'violet' | 'neutral'
}

const toneText: Record<NonNullable<MetricCardProps['tone']>, string> = {
  cyan: 'text-cyan',
  emerald: 'text-emerald',
  violet: 'text-violet',
  neutral: 'text-text-primary',
}

/** Compact stat block used in the footer metrics ticker. */
export function MetricCard({ label, value, icon, tone = 'neutral' }: MetricCardProps) {
  return (
    <div className="flex items-center gap-2.5 px-4 py-2 first:pl-0 last:pr-0">
      {icon && <span className={cn('shrink-0', toneText[tone])}>{icon}</span>}
      <div className="flex flex-col leading-tight">
        <span className="font-mono text-2xs uppercase tracking-wider text-text-muted">{label}</span>
        <span className={cn('font-mono text-sm font-semibold', toneText[tone])}>{value}</span>
      </div>
    </div>
  )
}
