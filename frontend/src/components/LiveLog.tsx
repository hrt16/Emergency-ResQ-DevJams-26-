import { useEffect, useRef, type ReactNode } from 'react'
import { ScrollArea } from '@/components/ui/ScrollArea'
import { Radio } from 'lucide-react'

interface LiveLogProps<T extends { id: string }> {
  items: T[]
  renderItem: (item: T, index: number) => ReactNode
  emptyLabel: string
  maxHeight?: string
}

/**
 * Scrollable live log, newest entries first. Auto-pins to the top when a
 * new entry arrives, unless the person has scrolled down to read history —
 * in which case their scroll position is left undisturbed.
 */
export function LiveLog<T extends { id: string }>({
  items,
  renderItem,
  emptyLabel,
  maxHeight = '100%',
}: LiveLogProps<T>) {
  const containerRef = useRef<HTMLDivElement>(null)
  const wasNearTop = useRef(true)

  useEffect(() => {
    const el = containerRef.current
    if (el && wasNearTop.current) {
      el.scrollTop = 0
    }
  }, [items])

  const handleScroll = () => {
    const el = containerRef.current
    if (!el) return
    wasNearTop.current = el.scrollTop < 48
  }

  if (items.length === 0) {
    return (
      <div className="flex h-full min-h-[120px] flex-col items-center justify-center gap-2 text-text-muted">
        <Radio size={18} className="opacity-40" />
        <p className="font-mono text-2xs">{emptyLabel}</p>
      </div>
    )
  }

  return (
    <ScrollArea ref={containerRef} onScroll={handleScroll} style={{ maxHeight }} className="pr-1">
      <div className="flex flex-col gap-2">
        {items.map((item, index) => (
          <div key={item.id} className="animate-slide-in">
            {renderItem(item, index)}
          </div>
        ))}
      </div>
    </ScrollArea>
  )
}
