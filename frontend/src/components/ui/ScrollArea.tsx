import { forwardRef, type HTMLAttributes, type ReactNode } from 'react'
import { cn } from '@/lib/utils'

interface ScrollAreaProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode
}

/** A styled scrollable region with a thin themed scrollbar. */
export const ScrollArea = forwardRef<HTMLDivElement, ScrollAreaProps>(function ScrollArea(
  { className, children, ...props },
  ref,
) {
  return (
    <div ref={ref} className={cn('scrollbar-thin overflow-y-auto', className)} {...props}>
      {children}
    </div>
  )
})
