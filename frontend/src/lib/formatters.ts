/** Format an ISO timestamp as a local HH:MM:SS clock string. */
export function formatClockTime(iso: string | Date): string {
  const d = typeof iso === 'string' ? new Date(iso) : iso
  return d.toLocaleTimeString(undefined, {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  })
}

/** Format an ISO timestamp with milliseconds for high-frequency logs. */
export function formatClockTimeMs(iso: string | Date): string {
  const d = typeof iso === 'string' ? new Date(iso) : iso
  const base = formatClockTime(d)
  const ms = d.getMilliseconds().toString().padStart(3, '0')
  return `${base}.${ms}`
}

/** Format a duration in milliseconds as a compact human string. */
export function formatMs(ms: number): string {
  if (ms < 1000) return `${Math.round(ms)}ms`
  return `${(ms / 1000).toFixed(2)}s`
}

/** Format seconds elapsed as an uptime string like "2h 14m 03s". */
export function formatUptime(totalSeconds: number): string {
  const h = Math.floor(totalSeconds / 3600)
  const m = Math.floor((totalSeconds % 3600) / 60)
  const s = Math.floor(totalSeconds % 60)
  const parts: string[] = []
  if (h > 0) parts.push(`${h}h`)
  if (h > 0 || m > 0) parts.push(`${m.toString().padStart(h > 0 ? 2 : 1, '0')}m`)
  parts.push(`${s.toString().padStart(2, '0')}s`)
  return parts.join(' ')
}

/** Format a 0-1 float as a percentage string. */
export function formatConfidence(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—'
  return `${Math.round(value * 100)}%`
}

/** Format a large count with thousands separators. */
export function formatCount(n: number): string {
  return n.toLocaleString()
}
