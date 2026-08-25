import type { HTMLAttributes, ReactNode } from 'react'
import { cva, type VariantProps } from 'class-variance-authority'
import { cn } from '@/lib/utils'

const badgeVariants = cva(
  'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-2xs font-medium uppercase tracking-wide',
  {
    variants: {
      tone: {
        neutral: 'border-line-bright bg-panel text-text-secondary',
        cyan: 'border-cyan-dim bg-cyan-glow text-cyan',
        emerald: 'border-emerald-dim bg-emerald-glow text-emerald',
        violet: 'border-violet-dim bg-violet-glow text-violet',
        amber: 'border-amber-dim bg-amber-glow text-amber',
        red: 'border-red-dim bg-red-glow text-red',
      },
    },
    defaultVariants: {
      tone: 'neutral',
    },
  },
)

interface BadgeProps extends HTMLAttributes<HTMLSpanElement>, VariantProps<typeof badgeVariants> {
  children: ReactNode
}

export function Badge({ className, tone, children, ...props }: BadgeProps) {
  return (
    <span className={cn(badgeVariants({ tone }), className)} {...props}>
      {children}
    </span>
  )
}
