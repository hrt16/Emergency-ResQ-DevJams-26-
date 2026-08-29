import { victims, type Victim } from "@/lib/scan-data"
import { Activity, MapPin, Ruler } from "lucide-react"

const triageStyle: Record<Victim["triage"], string> = {
  critical: "border-destructive/50 bg-destructive/10 text-destructive",
  warning: "border-warning/50 bg-warning/10 text-warning",
  nominal: "border-safe/50 bg-safe/10 text-safe",
}

const vitalsLabel: Record<Victim["vitals"], string> = {
  moving: "Movement detected",
  still: "No movement",
  unknown: "Signal unclear",
}

export function VictimList() {
  return (
    <section
      aria-label="Victim detection"
      className="flex flex-col rounded-lg border border-border bg-card"
    >
      <div className="flex items-center justify-between border-b border-border px-4 py-3">
        <div>
          <h2 className="text-sm font-semibold">Victim Detection</h2>
          <p className="font-mono text-xs text-muted-foreground">Thermal + motion analysis</p>
        </div>
        <span className="rounded-full bg-primary/15 px-2.5 py-1 font-mono text-xs font-medium text-primary">
          {victims.length} FOUND
        </span>
      </div>

      <ul className="divide-y divide-border">
        {victims.map((v) => (
          <li key={v.id} className="p-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="font-mono text-sm font-semibold">{v.id}</p>
                <p className="flex items-center gap-1 text-xs text-muted-foreground">
                  <MapPin className="size-3" aria-hidden="true" />
                  {v.zone}
                </p>
              </div>
              <span
                className={`rounded-md border px-2 py-0.5 text-xs font-medium uppercase ${triageStyle[v.triage]}`}
              >
                {v.triage}
              </span>
            </div>

            <div className="mt-3 grid grid-cols-3 gap-2 text-xs">
              <Stat icon={<Activity className="size-3" />} label="Vitals" value={vitalsLabel[v.vitals]} />
              <Stat icon={<Ruler className="size-3" />} label="Distance" value={`${v.distance} m`} />
              <Stat label="Confidence" value={`${v.confidence}%`} />
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}

function Stat({
  icon,
  label,
  value,
}: {
  icon?: React.ReactNode
  label: string
  value: string
}) {
  return (
    <div className="rounded-md bg-muted/50 p-2">
      <span className="flex items-center gap-1 text-[10px] uppercase tracking-wide text-muted-foreground">
        {icon}
        {label}
      </span>
      <span className="mt-0.5 block font-mono text-xs text-foreground">{value}</span>
    </div>
  )
}
