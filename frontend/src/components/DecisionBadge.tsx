import { AlertOctagon, CheckCircle2, Flame, PersonStanding, ShieldAlert, Siren } from 'lucide-react'
import { Badge } from '@/components/ui/Badge'
import type { LLMDecision } from '@/types/dashboard'

interface DecisionBadgeListProps {
  decision: LLMDecision
}

/** Renders the set of colored decision badges (Fire Detected, Fall Detected, Emergency, etc.) for an LLM cycle. */
export function DecisionBadgeList({ decision }: DecisionBadgeListProps) {
  const badges: { key: string; show: boolean; tone: 'red' | 'amber' | 'emerald' | 'violet'; icon: typeof Siren; label: string }[] = [
    { key: 'emergency', show: decision.emergency, tone: 'red', icon: Siren, label: 'Emergency' },
    { key: 'fire', show: Boolean(decision.fire_detected), tone: 'red', icon: Flame, label: 'Fire Detected' },
    { key: 'alert', show: decision.alert_required, tone: 'red', icon: AlertOctagon, label: 'Alert Required' },
    { key: 'fall', show: decision.fall_detected, tone: 'amber', icon: PersonStanding, label: 'Fall Detected' },
    { key: 'smoke', show: Boolean(decision.smoke_detected), tone: 'amber', icon: AlertOctagon, label: 'Smoke Detected' },
    { key: 'unsafe', show: decision.unsafe_environment, tone: 'amber', icon: ShieldAlert, label: 'Unsafe Hazard' },
    { key: 'normal', show: decision.normal_situation, tone: 'emerald', icon: CheckCircle2, label: 'Normal Situation' },
  ]

  const active = badges.filter((b) => b.show)

  if (active.length === 0) {
    return (
      <Badge tone="neutral">
        <span>No flags</span>
      </Badge>
    )
  }

  return (
    <div className="flex flex-wrap gap-1.5">
      {active.map(({ key, tone, icon: Icon, label }) => (
        <Badge key={key} tone={tone}>
          <Icon size={11} />
          {label}
        </Badge>
      ))}
    </div>
  )
}

const riskTone: Record<string, 'emerald' | 'cyan' | 'amber' | 'red'> = {
  safe: 'emerald',
  low: 'cyan',
  moderate: 'amber',
  high: 'red',
  critical: 'red',
}

export function RiskLevelBadge({ level }: { level: string }) {
  return (
    <Badge tone={riskTone[level] ?? 'neutral'} className="text-[0.7rem]">
      {level}
    </Badge>
  )
}
