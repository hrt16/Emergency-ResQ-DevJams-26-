import { pathSteps, victims } from "@/lib/scan-data"
import { ArrowRight, Ban, Check, Navigation } from "lucide-react"

export function PathGuidance() {
  const target = victims[0]
  const totalDistance = target.distance
  const clearRoute = pathSteps.every((s) => s.clear)

  return (
    <section
      aria-label="Safest path guidance"
      className="flex flex-col rounded-lg border border-safe/40 bg-card"
    >
      <div className="flex items-center justify-between border-b border-border px-4 py-3">
        <div className="flex items-center gap-2">
          <Navigation className="size-4 text-safe" aria-hidden="true" />
          <h2 className="text-sm font-semibold">Safest Path</h2>
        </div>
        <span className="font-mono text-xs text-muted-foreground">
          → {target.id} · {totalDistance} m
        </span>
      </div>

      <div className="border-b border-border bg-safe/10 px-4 py-2.5">
        <p className="text-xs text-safe-foreground/90">
          <span className="font-semibold text-safe">
            {clearRoute ? "Route clear" : "Route partially obstructed"}
          </span>{" "}
          — routing around active fire in Office B.
        </p>
      </div>

      <ol className="relative divide-y divide-border">
        {pathSteps.map((step, i) => (
          <li key={i} className="flex items-start gap-3 p-4">
            <span
              className={`mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full text-xs font-semibold ${
                step.clear
                  ? "bg-safe/15 text-safe"
                  : "bg-destructive/15 text-destructive"
              }`}
            >
              {step.clear ? <Check className="size-3.5" aria-hidden="true" /> : <Ban className="size-3.5" aria-hidden="true" />}
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-sm text-foreground">{step.instruction}</p>
              <p className="font-mono text-xs text-muted-foreground">{step.zone}</p>
            </div>
            {i < pathSteps.length - 1 && (
              <ArrowRight className="mt-1 size-3.5 shrink-0 text-muted-foreground" aria-hidden="true" />
            )}
          </li>
        ))}
      </ol>
    </section>
  )
}
