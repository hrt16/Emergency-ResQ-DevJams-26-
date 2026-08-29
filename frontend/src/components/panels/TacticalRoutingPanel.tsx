import { AlertTriangle, CheckCircle2, Compass, Navigation, ShieldAlert, Users } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import type { LLMEventData, RoutingPlan } from '@/types/dashboard'
import { cn } from '@/lib/utils'

interface TacticalRoutingPanelProps {
  routingPlan: RoutingPlan | null
  latestLlm: LLMEventData | null
  activeNode?: string
}

export function TacticalRoutingPanel({
  routingPlan,
  latestLlm,
  activeNode = 'N-104',
}: TacticalRoutingPanelProps) {
  const brief = latestLlm?.tactical_brief
  const isSafe = routingPlan?.is_safe ?? true
  const hasFire = latestLlm?.decision.fire_detected || (latestLlm?.context.triggered_flags.some((f) => f.includes('fire')) ?? false)

  return (
    <section className="flex h-full min-h-0 flex-col gap-3 overflow-hidden p-3">
      <div className="flex items-center justify-between">
        <h2 className="font-sans text-xs font-semibold uppercase tracking-wider text-text-secondary">
          Tactical Evacuation &amp; Dijkstra Routing
        </h2>
        <Badge tone={hasFire ? 'red' : isSafe ? 'emerald' : 'amber'}>
          {hasFire ? '🔥 ACTIVE FIRE ALERT' : isSafe ? 'SAFE ESCAPE PATH' : 'SHELTER IN PLACE'}
        </Badge>
      </div>

      <div className="scrollbar-thin flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto pr-1">
        {/* Real-Time Evacuation Route Card */}
        <Card className={cn(hasFire && 'border-red-dim shadow-[0_0_15px_rgba(239,68,68,0.15)]')}>
          <CardHeader>
            <CardTitle className="flex items-center gap-1.5 text-cyan">
              <Compass size={14} /> Dijkstra Optimal Escape Path
            </CardTitle>
            <span className="font-mono text-2xs text-text-muted">
              Origin: <strong className="text-cyan">{routingPlan?.origin_node ?? activeNode}</strong>
            </span>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            <div className="flex items-center justify-between rounded-md border border-line-bright bg-panel-raised p-2.5">
              <div className="flex items-center gap-2">
                <Navigation size={16} className="text-emerald" />
                <div>
                  <div className="font-mono text-2xs text-text-muted">DESTINATION EXIT</div>
                  <div className="font-sans text-xs font-bold text-text-primary">
                    {routingPlan?.destination_name ?? 'Exit North (N-107)'}
                  </div>
                </div>
              </div>
              <div className="text-right">
                <div className="font-mono text-2xs text-text-muted">TOTAL DISTANCE</div>
                <div className="font-mono text-xs font-semibold text-cyan">
                  {routingPlan?.total_distance_m ? `${routingPlan.total_distance_m}m` : '18.0m'}
                </div>
              </div>
            </div>

            {/* Path Breadcrumbs */}
            <div>
              <div className="mb-1 font-mono text-2xs text-text-muted">ACTIVE EVACUATION VECTOR</div>
              <div className="flex flex-wrap items-center gap-1.5">
                {(routingPlan?.path ?? [activeNode, 'N-105', 'N-107']).map((node, i, arr) => (
                  <div key={node} className="flex items-center gap-1.5">
                    <span
                      className={cn(
                        'rounded border px-2 py-0.5 font-mono text-2xs font-bold',
                        i === 0
                          ? 'border-cyan-dim bg-cyan-glow text-cyan'
                          : i === arr.length - 1
                            ? 'border-emerald-dim bg-emerald-glow text-emerald'
                            : 'border-line-bright bg-panel-raised text-text-secondary',
                      )}
                    >
                      {node}
                    </span>
                    {i < arr.length - 1 && <span className="font-mono text-2xs text-text-muted">➔</span>}
                  </div>
                ))}
              </div>
            </div>

            {/* Navigational Turn-by-Turn Steps */}
            {routingPlan?.navigational_steps && routingPlan.navigational_steps.length > 0 && (
              <div className="flex flex-col gap-1 rounded-md border border-line bg-void/50 p-2 font-mono text-2xs">
                {routingPlan.navigational_steps.map((step, idx) => (
                  <div key={idx} className="flex items-start gap-1.5 text-text-secondary">
                    <span className="text-cyan">[{idx + 1}]</span>
                    <span>{step}</span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Tactical Rescue Brief from Ollama RAG */}
        {brief && (
          <Card className="border-cyan-dim/40 bg-panel-raised/50">
            <CardHeader>
              <CardTitle className="flex items-center gap-1.5 text-text-primary">
                <ShieldAlert size={14} className="text-amber" /> Tactical Rescue Brief
              </CardTitle>
              <Badge tone={brief.severity_level.includes('CRITICAL') || brief.severity_level.includes('EVACUATE') ? 'red' : 'emerald'}>
                {brief.severity_level}
              </Badge>
            </CardHeader>
            <CardContent className="flex flex-col gap-2.5">
              <p className="font-sans text-xs text-text-primary leading-relaxed">{brief.incident_summary}</p>

              {/* Trapped Victims */}
              {brief.trapped_victims_summary.length > 0 && (
                <div className="rounded border border-red-dim bg-red-glow/30 p-2">
                  <div className="mb-1 flex items-center gap-1 font-mono text-2xs font-bold text-red">
                    <Users size={12} /> TRAPPED OCCUPANTS REQUIRING EXTRACTION
                  </div>
                  {brief.trapped_victims_summary.map((v, i) => (
                    <div key={i} className="flex items-center justify-between font-mono text-2xs text-text-primary">
                      <span>{v.location_name} ({v.node_id})</span>
                      <span className="font-bold text-red">Count: {v.count} [PRIORITY: {v.triage_priority}]</span>
                    </div>
                  ))}
                </div>
              )}

              {/* HazMat Warnings */}
              {brief.hazmat_warnings.length > 0 && (
                <div className="flex flex-col gap-1 rounded border border-amber-dim bg-amber-glow/20 p-2 font-mono text-2xs text-amber">
                  <div className="flex items-center gap-1 font-bold">
                    <AlertTriangle size={12} /> HAZMAT PROTOCOL WARNINGS
                  </div>
                  {brief.hazmat_warnings.map((w, i) => (
                    <div key={i} className="text-text-primary">• {w}</div>
                  ))}
                </div>
              )}

              {/* First Responder Directives */}
              {brief.first_responder_directives.length > 0 && (
                <div className="flex flex-col gap-1 rounded border border-emerald-dim bg-emerald-glow/20 p-2 font-mono text-2xs text-emerald">
                  <div className="flex items-center gap-1 font-bold">
                    <CheckCircle2 size={12} /> FIRST RESPONDER ACTION ORDERS
                  </div>
                  {brief.first_responder_directives.map((d, i) => (
                    <div key={i} className="text-text-primary">• {d}</div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        )}
      </div>
    </section>
  )
}
