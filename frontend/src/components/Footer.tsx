import { Activity, Brain, Cpu, Link2, Smartphone, Timer } from 'lucide-react'
import { MetricCard } from '@/components/MetricCard'
import { formatCount, formatMs, formatUptime } from '@/lib/formatters'

interface FooterProps {
  arduinoPackets: number
  mobilePackets: number
  llmRequests: number
  avgLlmLatencyMs: number
  uptimeSeconds: number
  activeConnections: number
}

export function Footer({
  arduinoPackets,
  mobilePackets,
  llmRequests,
  avgLlmLatencyMs,
  uptimeSeconds,
  activeConnections,
}: FooterProps) {
  return (
    <footer className="flex flex-wrap items-center divide-x divide-line border-t border-line bg-panel px-4 py-1.5">
      <MetricCard
        label="Arduino Packets"
        value={formatCount(arduinoPackets)}
        icon={<Cpu size={14} />}
        tone="cyan"
      />
      <MetricCard
        label="Mobile Packets"
        value={formatCount(mobilePackets)}
        icon={<Smartphone size={14} />}
        tone="emerald"
      />
      <MetricCard
        label="LLM Requests"
        value={formatCount(llmRequests)}
        icon={<Brain size={14} />}
        tone="violet"
      />
      <MetricCard
        label="Avg LLM Latency"
        value={llmRequests > 0 ? formatMs(avgLlmLatencyMs) : '—'}
        icon={<Timer size={14} />}
      />
      <MetricCard
        label="System Uptime"
        value={formatUptime(uptimeSeconds)}
        icon={<Activity size={14} />}
      />
      <MetricCard
        label="Active Connections"
        value={formatCount(activeConnections)}
        icon={<Link2 size={14} />}
      />
    </footer>
  )
}
