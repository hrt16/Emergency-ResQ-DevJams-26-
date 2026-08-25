import { useMemo } from 'react'
import { cn } from '@/lib/utils'

interface JsonViewerProps {
  data: unknown
  className?: string
  maxHeight?: string
}

/**
 * Renders JSON with lightweight syntax highlighting (keys, strings, numbers,
 * booleans, null) without pulling in a heavyweight highlighter dependency —
 * appropriate for the small, frequently-updating payloads in this console.
 */
export function JsonViewer({ data, className, maxHeight }: JsonViewerProps) {
  const html = useMemo(() => highlightJson(data), [data])

  return (
    <pre
      className={cn(
        'scrollbar-thin overflow-auto rounded-md border border-line bg-void/60 p-3 font-mono text-2xs leading-relaxed text-text-secondary',
        className,
      )}
      style={maxHeight ? { maxHeight } : undefined}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  )
}

function highlightJson(data: unknown): string {
  const json = JSON.stringify(data, null, 2) ?? 'null'
  const escaped = json
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')

  return escaped.replace(
    /("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false)\b|\bnull\b|-?\d+(?:\.\d*)?(?:[eE][+-]?\d+)?)/g,
    (match) => {
      let cls = 'text-amber'
      if (/^"/.test(match)) {
        cls = /:$/.test(match) ? 'text-cyan' : 'text-emerald'
      } else if (/true|false/.test(match)) {
        cls = 'text-violet'
      } else if (/null/.test(match)) {
        cls = 'text-text-muted'
      }
      return `<span class="${cls}">${match}</span>`
    },
  )
}
