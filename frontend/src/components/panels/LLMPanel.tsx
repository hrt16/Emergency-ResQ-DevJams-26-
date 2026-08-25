import { Brain, ChevronDown, Clock, Gauge, ListChecks, MessageSquareCode, Sparkles } from 'lucide-react'
import { DecisionBadgeList, RiskLevelBadge } from '@/components/DecisionBadge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { JsonViewer } from '@/components/ui/JsonViewer'
import { LiveLog } from '@/components/LiveLog'
import { formatClockTimeMs, formatConfidence, formatMs } from '@/lib/formatters'
import { cn } from '@/lib/utils'
import type { LLMEventData, LogEntry } from '@/types/dashboard'

interface LLMPanelProps {
  latest: LLMEventData | null
  log: LogEntry<LLMEventData>[]
}

export function LLMPanel({ latest, log }: LLMPanelProps) {
  const history = log.slice(1) // latest is shown expanded above; rest is compact history

  return (
    <section className="flex h-full min-h-0 flex-col gap-3 overflow-hidden p-3">
      <div className="flex items-center justify-between">
        <h2 className="font-sans text-xs font-semibold uppercase tracking-wider text-text-secondary">
          LLM Analysis &amp; Response
        </h2>
        {latest && <RiskLevelBadge level={latest.decision.risk_level} />}
      </div>

      {!latest && (
        <Card className="flex flex-1 items-center justify-center">
          <div className="flex flex-col items-center gap-2 py-10 text-text-muted">
            <Brain size={20} className="opacity-40" />
            <p className="font-mono text-2xs">Awaiting first reasoning cycle...</p>
          </div>
        </Card>
      )}

      {latest && (
        <div className="scrollbar-thin flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto pr-1">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-1.5">
                <Sparkles size={12} /> Extracted Decision
              </CardTitle>
              <span className="font-mono text-2xs text-text-muted">
                {formatClockTimeMs(log[0]?.timestamp ?? '')}
              </span>
            </CardHeader>
            <CardContent className="flex flex-col gap-2.5">
              <p className="font-sans text-sm text-text-primary">{latest.llm_response.overall_status}</p>
              <DecisionBadgeList decision={latest.decision} />
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-1.5">
                <Clock size={12} /> Processing Time
              </CardTitle>
            </CardHeader>
            <CardContent className="grid grid-cols-3 gap-2 text-center">
              <TimingStat label="Prompt Gen" value={formatMs(latest.timing.prompt_generation_ms)} />
              <TimingStat label="LLM Response" value={formatMs(latest.timing.llm_response_ms)} />
              <TimingStat label="Total" value={formatMs(latest.timing.total_ms)} emphasize />
            </CardContent>
            <div className="flex items-center justify-between border-t border-line px-3.5 py-2">
              <span className="flex items-center gap-1.5 font-mono text-2xs text-text-muted">
                <Gauge size={12} /> Confidence
              </span>
              <span className="font-mono text-sm font-semibold text-violet">
                {formatConfidence(latest.confidence)}
              </span>
            </div>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-1.5">
                <ListChecks size={12} /> Reasoning
              </CardTitle>
            </CardHeader>
            <CardContent>
              {latest.llm_response.reasoning.length > 0 ? (
                <ul className="flex flex-col gap-1.5">
                  {latest.llm_response.reasoning.map((reason, i) => (
                    <li key={i} className="flex gap-2 font-mono text-2xs text-text-secondary">
                      <span className="text-violet">›</span>
                      {reason}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="font-mono text-2xs text-text-muted">No reasoning provided.</p>
              )}
              {latest.llm_response.predicted_next_event && (
                <div className="mt-2.5 border-t border-line pt-2.5">
                  <p className="font-mono text-2xs uppercase tracking-wide text-text-muted">
                    Predicted Next Event
                  </p>
                  <p className="mt-0.5 font-mono text-2xs text-amber">
                    {latest.llm_response.predicted_next_event}
                  </p>
                </div>
              )}
            </CardContent>
          </Card>

          <details className="group rounded-lg border border-line bg-panel-raised shadow-panel" open>
            <summary className="flex cursor-pointer list-none items-center justify-between px-3.5 py-2.5">
              <span className="flex items-center gap-1.5 font-sans text-2xs font-semibold uppercase tracking-wider text-text-secondary">
                <MessageSquareCode size={12} /> Prompt Sent to LLM
              </span>
              <ChevronDown size={14} className="text-text-muted transition-transform group-open:rotate-180" />
            </summary>
            <div className="px-3.5 pb-3.5">
              <JsonViewer data={latest.prompt} maxHeight="220px" />
            </div>
          </details>

          <details className="group rounded-lg border border-line bg-panel-raised shadow-panel">
            <summary className="flex cursor-pointer list-none items-center justify-between px-3.5 py-2.5">
              <span className="font-sans text-2xs font-semibold uppercase tracking-wider text-text-secondary">
                Context Used
              </span>
              <ChevronDown size={14} className="text-text-muted transition-transform group-open:rotate-180" />
            </summary>
            <div className="px-3.5 pb-3.5">
              <JsonViewer data={latest.context} maxHeight="220px" />
            </div>
          </details>

          <details className="group rounded-lg border border-line bg-panel-raised shadow-panel">
            <summary className="flex cursor-pointer list-none items-center justify-between px-3.5 py-2.5">
              <span className="font-sans text-2xs font-semibold uppercase tracking-wider text-text-secondary">
                Complete LLM Response
              </span>
              <ChevronDown size={14} className="text-text-muted transition-transform group-open:rotate-180" />
            </summary>
            <div className="px-3.5 pb-3.5">
              <JsonViewer data={latest.llm_response} maxHeight="220px" />
            </div>
          </details>

          {history.length > 0 && (
            <Card className="flex min-h-0 flex-1 flex-col">
              <CardHeader>
                <CardTitle>Inference History</CardTitle>
                <span className="font-mono text-2xs text-text-muted">{log.length} cycles</span>
              </CardHeader>
              <CardContent className="min-h-0 flex-1 pt-2">
                <LiveLog
                  items={history}
                  emptyLabel="No prior inference cycles."
                  renderItem={(entry) => (
                    <details className="rounded-md border border-line bg-panel px-2.5 py-2">
                      <summary className="flex cursor-pointer list-none items-center justify-between gap-2">
                        <span className="flex items-center gap-2 font-mono text-2xs text-text-secondary">
                          {formatClockTimeMs(entry.timestamp)}
                          <RiskLevelBadge level={entry.data.decision.risk_level} />
                        </span>
                        <span className="font-mono text-2xs text-text-muted">
                          {formatMs(entry.data.timing.total_ms)}
                        </span>
                      </summary>
                      <p className="mt-2 font-sans text-2xs text-text-secondary">
                        {entry.data.llm_response.overall_status}
                      </p>
                      <div className="mt-2">
                        <DecisionBadgeList decision={entry.data.decision} />
                      </div>
                    </details>
                  )}
                />
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </section>
  )
}

function TimingStat({ label, value, emphasize }: { label: string; value: string; emphasize?: boolean }) {
  return (
    <div className="flex flex-col items-center gap-0.5">
      <span
        className={cn(
          'font-mono text-sm font-semibold',
          emphasize ? 'text-violet' : 'text-text-primary',
        )}
      >
        {value}
      </span>
      <span className="font-mono text-2xs uppercase tracking-wide text-text-muted">{label}</span>
    </div>
  )
}
