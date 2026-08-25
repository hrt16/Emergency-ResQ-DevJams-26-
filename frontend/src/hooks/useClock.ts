import { useEffect, useState } from 'react'
import { formatClockTime } from '@/lib/formatters'

/** Returns the current time as a ticking HH:MM:SS string, updated every second. */
export function useClock(): string {
  const [now, setNow] = useState(() => new Date())

  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000)
    return () => clearInterval(id)
  }, [])

  return formatClockTime(now)
}
