import { useEffect, useState } from 'react'
import { Brain, Cpu, GitBranch, ScanSearch, Siren } from 'lucide-react'
import { cn } from '@/lib/utils'

export type PipelineStageId = 'ingest' | 'fusion' | 'rag' | 'llm' | 'decision'

interface PipelineFlowProps {
  /** Timestamp (ms) of the most recent pulse for each stage, used to trigger a flash. */
  pulses: Partial<Record<PipelineStageId, number>>
  alertActive: boolean
}

const stages: { id: PipelineStageId; label: string; icon: typeof Cpu }[] = [
  { id: 'ingest', label: 'Arduino / Mobile', icon: Cpu },
  { id: 'fusion', label: 'Fusion Engine', icon: GitBranch },
  { id: 'rag', label: 'RAG Retrieval', icon: ScanSearch },
  { id: 'llm', label: 'Gemma LLM', icon: Brain },
  { id: 'decision', label: 'Decision', icon: Siren },
]

/**
 * The dashboard's signature element: a live schematic of the actual backend
 * pipeline (Arduino/Mobile → Fusion → RAG → LLM → Decision). Each node
 * flashes its accent color the instant a real event passes through that
 * stage, so the strip doubles as both wayfinding and a live activity
 * monitor rather than decorative chrome.
 */
export function PipelineFlow({ pulses, alertActive }: PipelineFlowProps) {
  return (
    <div
      className={cn(
        'flex items-center gap-1 overflow-x-auto border-b border-line bg-panel px-4 py-2 transition-colors',
        alertActive && 'bg-red-glow',
      )}
    >
      {stages.map((stage, index) => (
        <div key={stage.id} className="flex shrink-0 items-center">
          <PipelineNode stage={stage} pulseAt={pulses[stage.id]} />
          {index < stages.length - 1 && <PipelineConnector active={Boolean(pulses[stage.id])} />}
        </div>
      ))}
    </div>
  )
}

function PipelineNode({
  stage,
  pulseAt,
}: {
  stage: (typeof stages)[number]
  pulseAt?: number
}) {
  const [flash, setFlash] = useState(false)
  const Icon = stage.icon

  useEffect(() => {
    if (!pulseAt) return
    setFlash(true)
    const timer = setTimeout(() => setFlash(false), 900)
    return () => clearTimeout(timer)
  }, [pulseAt])

  return (
    <div
      className={cn(
        'flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-mono text-2xs transition-all duration-300',
        flash
          ? 'border-cyan-dim bg-cyan-glow text-cyan shadow-[0_0_12px_rgba(53,208,192,0.35)]'
          : 'border-line-bright bg-panel-raised text-text-muted',
      )}
    >
      <Icon size={12} className={flash ? 'text-cyan' : 'text-text-muted'} />
      <span className="hidden font-sans font-medium tracking-wide sm:inline">{stage.label}</span>
    </div>
  )
}

function PipelineConnector({ active }: { active: boolean }) {
  return (
    <div className="relative mx-1 h-px w-6 overflow-hidden bg-line-bright sm:w-10">
      {active && (
        <div className="animate-flow-pulse absolute inset-y-0 left-0 w-1/2 bg-gradient-to-r from-transparent via-cyan to-transparent" />
      )}
    </div>
  )
}
