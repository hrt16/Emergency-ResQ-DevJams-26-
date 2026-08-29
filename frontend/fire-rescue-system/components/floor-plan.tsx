import {
  entryPoint,
  fireZones,
  rooms,
  safePath,
  victims,
} from "@/lib/scan-data"
import { DoorOpen, Flame, User } from "lucide-react"

export function FloorPlan() {
  const pathD = safePath
    .map((p, i) => `${i === 0 ? "M" : "L"} ${p.x} ${p.y}`)
    .join(" ")

  return (
    <section
      aria-label="Environment scan floor plan"
      className="relative flex h-full flex-col overflow-hidden rounded-lg border border-border bg-card"
    >
      <div className="flex items-center justify-between border-b border-border px-4 py-3">
        <div>
          <h2 className="text-sm font-semibold">Environment Scan</h2>
          <p className="font-mono text-xs text-muted-foreground">
            Floor plan · hazard mapping · safest route
          </p>
        </div>
        <span className="font-mono text-xs text-safe">SCANNING…</span>
      </div>

      <div className="relative flex-1 p-3">
        <div className="relative h-full min-h-[360px] w-full overflow-hidden rounded-md bg-[oklch(0.14_0.01_260)]">
          {/* grid backdrop */}
          <svg
            className="absolute inset-0 size-full"
            viewBox="0 0 100 100"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            <defs>
              <pattern id="grid" width="5" height="5" patternUnits="userSpaceOnUse">
                <path
                  d="M 5 0 L 0 0 0 5"
                  fill="none"
                  stroke="oklch(1 0 0 / 5%)"
                  strokeWidth="0.2"
                />
              </pattern>
              <radialGradient id="fireGlow">
                <stop offset="0%" stopColor="oklch(0.72 0.24 40)" stopOpacity="0.9" />
                <stop offset="60%" stopColor="oklch(0.62 0.24 30)" stopOpacity="0.35" />
                <stop offset="100%" stopColor="oklch(0.62 0.24 25)" stopOpacity="0" />
              </radialGradient>
            </defs>
            <rect width="100" height="100" fill="url(#grid)" />

            {/* rooms */}
            {rooms.map((r) => (
              <g key={r.id}>
                <rect
                  x={r.x}
                  y={r.y}
                  width={r.w}
                  height={r.h}
                  fill="oklch(0.22 0.015 260 / 60%)"
                  stroke="oklch(1 0 0 / 14%)"
                  strokeWidth="0.35"
                  rx="1"
                />
                <text
                  x={r.x + 1.5}
                  y={r.y + 4}
                  fill="oklch(0.7 0.015 260)"
                  fontSize="2.4"
                  fontFamily="var(--font-mono)"
                >
                  {r.label}
                </text>
              </g>
            ))}

            {/* fire zones */}
            {fireZones.map((f) => (
              <g key={f.id}>
                <circle cx={f.x} cy={f.y} r={f.radius} fill="url(#fireGlow)">
                  <animate
                    attributeName="r"
                    values={`${f.radius};${f.radius * 1.15};${f.radius}`}
                    dur="2.4s"
                    repeatCount="indefinite"
                  />
                </circle>
                <circle
                  cx={f.x}
                  cy={f.y}
                  r={f.radius * 0.4}
                  fill="oklch(0.75 0.22 45 / 70%)"
                />
              </g>
            ))}

            {/* safest path */}
            <path
              d={pathD}
              fill="none"
              stroke="oklch(0.72 0.16 158)"
              strokeWidth="1.1"
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeDasharray="3 2"
            >
              <animate
                attributeName="stroke-dashoffset"
                values="10;0"
                dur="1s"
                repeatCount="indefinite"
              />
            </path>
          </svg>

          {/* fire icons */}
          {fireZones.map((f) => (
            <Marker key={f.id} x={f.x} y={f.y} className="text-primary">
              <Flame className="size-4 drop-shadow" aria-hidden="true" />
            </Marker>
          ))}

          {/* entry point */}
          <Marker x={entryPoint.x} y={entryPoint.y} className="text-safe">
            <span className="flex flex-col items-center">
              <DoorOpen className="size-4" aria-hidden="true" />
              <span className="mt-0.5 font-mono text-[9px] text-safe">ENTRY</span>
            </span>
          </Marker>

          {/* victims */}
          {victims.map((v) => (
            <Marker key={v.id} x={v.x} y={v.y} className="text-warning">
              <span className="flex flex-col items-center">
                <span
                  className={`flex size-6 items-center justify-center rounded-full border ${
                    v.triage === "critical"
                      ? "border-destructive bg-destructive/20 text-destructive"
                      : "border-warning bg-warning/20 text-warning"
                  }`}
                >
                  <User className="size-3.5" aria-hidden="true" />
                </span>
                <span className="mt-0.5 rounded bg-background/80 px-1 font-mono text-[9px] text-foreground">
                  {v.id}
                </span>
              </span>
            </Marker>
          ))}
        </div>
      </div>

      {/* legend */}
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-border px-4 py-2.5">
        <Legend color="bg-primary" label="Fire source" />
        <Legend color="bg-safe" label="Safest route" />
        <Legend color="bg-destructive" label="Critical victim" />
        <Legend color="bg-warning" label="Stable victim" />
      </div>
    </section>
  )
}

function Marker({
  x,
  y,
  className,
  children,
}: {
  x: number
  y: number
  className?: string
  children: React.ReactNode
}) {
  return (
    <div
      className={`absolute -translate-x-1/2 -translate-y-1/2 ${className ?? ""}`}
      style={{ left: `${x}%`, top: `${y}%` }}
    >
      {children}
    </div>
  )
}

function Legend({ color, label }: { color: string; label: string }) {
  return (
    <span className="flex items-center gap-1.5 text-xs text-muted-foreground">
      <span className={`size-2.5 rounded-full ${color}`} aria-hidden="true" />
      {label}
    </span>
  )
}
