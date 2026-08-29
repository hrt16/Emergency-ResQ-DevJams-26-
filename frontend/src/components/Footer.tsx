import { Activity, Brain, Link2, MapPin, Smartphone, Timer } from 'lucide-react'
import { MetricCard } from '@/components/MetricCard'
import { formatCount, formatMs, formatUptime } from '@/lib/formatters'

interface FooterProps {
  mobilePackets: number
  llmRequests: number
  avgLlmLatencyMs: number
  uptimeSeconds: number
  activeConnections: number
  activeNode?: string
}

export function Footer({
  mobilePackets,
  llmRequests,
  avgLlmLatencyMs,
  uptimeSeconds,
  activeConnections,
  activeNode = 'N-104',
}: FooterProps) {
  return (
    <footer className="flex flex-wrap items-center divide-x divide-line border-t border-line bg-panel px-4 py-1.5">
      <MetricCard
        label="Active Floor Node"
        value={activeNode}
        icon={<MapPin size={14} />}
        tone="cyan"
      />
      <MetricCard
        label="Mobile Telemetry Packets"
        value={formatCount(mobilePackets)}
        icon={<Smartphone size={14} />}
        tone="emerald"
      />
      <MetricCard
        label="Tactical AI Inference"
        value={formatCount(llmRequests)}
        icon={<Brain size={14} />}
        tone="violet"
      />
      <MetricCard
        label="Avg Decision Latency"
        value={llmRequests > 0 ? formatMs(avgLlmLatencyMs) : '—'}
        icon={<Timer size={14} />}
      />
      <MetricCard
        label="Fog Uptime"
        value={formatUptime(uptimeSeconds)}
        icon={<Activity size={14} />}
      />
      <MetricCard
        label="Active Sockets"
        value={formatCount(activeConnections)}
        icon={<Link2 size={14} />}
      />
    </footer>
  )
}
