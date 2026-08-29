import { sensors, type Severity } from "@/lib/scan-data"

const severityText: Record<Severity, string> = {
  critical: "text-destructive",
  warning: "text-warning",
  nominal: "text-safe",
}

const severityBar: Record<Severity, string> = {
  critical: "bg-destructive",
  warning: "bg-warning",
  nominal: "bg-safe",
}

export function SensorPanel() {
  return (
    <section
      aria-label="Sensor telemetry"
      className="flex flex-col rounded-lg border border-border bg-card"
    >
      <div className="border-b border-border px-4 py-3">
        <h2 className="text-sm font-semibold">Sensor Telemetry</h2>
        <p className="font-mono text-xs text-muted-foreground">Live atmospheric readings</p>
      </div>

      <ul className="grid grid-cols-2 gap-px overflow-hidden rounded-b-lg bg-border">
        {sensors.map((s) => {
          const pct = Math.min(100, Math.round((s.value / s.max) * 100))
          return (
            <li key={s.id} className="bg-card p-3">
              <div className="flex items-baseline justify-between">
                <span className="text-xs text-muted-foreground">{s.label}</span>
              </div>
              <div className="mt-1 flex items-baseline gap-1">
                <span className={`font-mono text-lg font-semibold tabular-nums ${severityText[s.status]}`}>
                  {s.value}
                </span>
                <span className="text-xs text-muted-foreground">{s.unit}</span>
              </div>
              <div className="mt-2 h-1 w-full overflow-hidden rounded-full bg-muted">
                <div
                  className={`h-full rounded-full ${severityBar[s.status]}`}
                  style={{ width: `${pct}%` }}
                />
              </div>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
