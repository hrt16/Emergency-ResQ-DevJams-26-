"use client"

import { useEffect, useState } from "react"
import { Flame, Radio, Wifi } from "lucide-react"

export function DashboardHeader() {
  const [time, setTime] = useState<string>("--:--:--")

  useEffect(() => {
    const tick = () =>
      setTime(
        new Date().toLocaleTimeString("en-US", {
          hour12: false,
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
        }),
      )
    tick()
    const id = setInterval(tick, 1000)
    return () => clearInterval(id)
  }, [])

  return (
    <header className="flex flex-col gap-4 border-b border-border bg-sidebar px-4 py-3 sm:flex-row sm:items-center sm:justify-between sm:px-6">
      <div className="flex items-center gap-3">
        <div className="flex size-9 items-center justify-center rounded-md bg-primary text-primary-foreground">
          <Flame className="size-5" aria-hidden="true" />
        </div>
        <div>
          <h1 className="text-sm font-semibold tracking-tight sm:text-base">
            PYRO <span className="text-muted-foreground">/ Fire &amp; Rescue Response</span>
          </h1>
          <p className="font-mono text-xs text-muted-foreground">Sector B — Level 2 · Node #A17</p>
        </div>
      </div>

      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2 rounded-md border border-destructive/40 bg-destructive/10 px-3 py-1.5">
          <span className="relative flex size-2">
            <span className="absolute inline-flex size-full animate-ping rounded-full bg-destructive opacity-75" />
            <span className="relative inline-flex size-2 rounded-full bg-destructive" />
          </span>
          <span className="text-xs font-medium text-destructive">FIRE DETECTED</span>
        </div>

        <div className="hidden items-center gap-4 text-muted-foreground sm:flex">
          <span className="flex items-center gap-1.5 text-xs" title="Sensor uplink active">
            <Radio className="size-4 text-safe" aria-hidden="true" />
            <span className="font-mono">LIVE</span>
          </span>
          <span className="flex items-center gap-1.5 text-xs" title="Mesh network">
            <Wifi className="size-4 text-safe" aria-hidden="true" />
            <span className="font-mono">98%</span>
          </span>
        </div>

        <time className="font-mono text-sm tabular-nums text-foreground" aria-label="Current time">
          {time}
        </time>
      </div>
    </header>
  )
}
