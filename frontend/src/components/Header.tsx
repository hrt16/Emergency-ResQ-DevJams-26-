import { Cpu, Radio, ShieldHalf, Smartphone } from 'lucide-react'
import { StatusPill } from '@/components/StatusPill'
import { useClock } from '@/hooks/useClock'
import { cn } from '@/lib/utils'
import type { ConnectionState } from '@/types/dashboard'

interface HeaderProps {
  backendConnection: ConnectionState
  arduinoConnected: boolean
  mobileConnected: boolean
  llmActive: boolean
}

export function Header({ backendConnection, arduinoConnected, mobileConnected, llmActive }: HeaderProps) {
  const clock = useClock()
  const backendConnected = backendConnection === 'connected'

  return (
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-line bg-panel px-4 py-3">
      <div className="flex items-center gap-2.5">
        <div className="flex h-8 w-8 items-center justify-center rounded-md border border-cyan-dim bg-cyan-glow text-cyan">
          <ShieldHalf size={17} />
        </div>
        <div className="leading-tight">
          <h1 className="font-sans text-sm font-semibold tracking-wide text-text-primary">
            Edge AI Safety Dashboard
          </h1>
          <p className="font-mono text-2xs text-text-muted">Live monitoring console</p>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <StatusPill label="Backend" connected={backendConnected} icon={<Radio size={12} />} />
        <StatusPill label="Arduino" connected={arduinoConnected} icon={<Cpu size={12} />} />
        <StatusPill label="Mobile" connected={mobileConnected} icon={<Smartphone size={12} />} />
        <div
          className={cn(
            'flex items-center gap-2 rounded-md border px-2.5 py-1 font-mono text-2xs',
            llmActive
              ? 'border-violet-dim bg-violet-glow text-violet'
              : 'border-line-bright bg-panel-raised text-text-muted',
          )}
        >
          <span className={cn('h-1.5 w-1.5 rounded-full', llmActive ? 'animate-pulse-dot bg-violet' : 'bg-text-muted')} />
          <span className="font-sans font-medium tracking-wide text-text-primary">LLM</span>
          <span className="uppercase">{llmActive ? 'Reasoning' : 'Idle'}</span>
        </div>
        <div className="rounded-md border border-line-bright bg-panel-raised px-2.5 py-1 font-mono text-2xs tabular-nums text-text-secondary">
          {clock}
        </div>
      </div>
    </header>
  )
}
