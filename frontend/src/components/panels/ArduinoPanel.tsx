import { Droplets, Flame, Gauge, Lightbulb, Ruler, Thermometer, Vibrate, Wind, Zap } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { JsonViewer } from '@/components/ui/JsonViewer'
import { LiveLog } from '@/components/LiveLog'
import { StatTile } from '@/components/StatTile'
import { StatusPill } from '@/components/StatusPill'
import { formatClockTimeMs } from '@/lib/formatters'
import type { ArduinoEventData, LogEntry } from '@/types/dashboard'

interface ArduinoPanelProps {
  connected: boolean
  latest: ArduinoEventData['parsed'] | null
  latestRaw: Record<string, unknown> | null
  lastSeen: string | null
  log: LogEntry<ArduinoEventData>[]
}

export function ArduinoPanel({ connected, latest, latestRaw, lastSeen, log }: ArduinoPanelProps) {
  return (
    <section className="flex h-full min-h-0 flex-col gap-3 overflow-hidden p-3">
      <div className="flex items-center justify-between">
        <h2 className="font-sans text-xs font-semibold uppercase tracking-wider text-text-secondary">
          Arduino Data
        </h2>
        <StatusPill label="Sensor" connected={connected} />
      </div>

      <div className="font-mono text-2xs text-text-muted">
        Last packet: <span className="text-text-secondary">{lastSeen ? formatClockTimeMs(lastSeen) : '—'}</span>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Parsed Sensor Values</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-2 gap-2">
          <StatTile
            label="Temperature"
            icon={<Thermometer size={14} />}
            alert={(latest?.temperature_c ?? 0) >= 60}
            muted={latest?.temperature_c == null}
            value={latest?.temperature_c != null ? `${latest.temperature_c}°C` : '—'}
          />
          <StatTile
            label="Humidity"
            icon={<Droplets size={14} />}
            muted={latest?.humidity_pct == null}
            value={latest?.humidity_pct != null ? `${latest.humidity_pct}%` : '—'}
          />
          <StatTile
            label="Gas"
            icon={<Wind size={14} />}
            alert={Boolean(latest?.gas_detected)}
            muted={latest?.gas_ppm == null && !latest?.gas_detected}
            value={latest?.gas_ppm != null ? `${latest.gas_ppm} ppm` : latest?.gas_detected ? 'Detected' : 'Clear'}
          />
          <StatTile
            label="Smoke"
            icon={<Wind size={14} />}
            alert={Boolean(latest?.smoke_detected)}
            muted={!latest}
            value={latest ? (latest.smoke_detected ? 'Detected' : 'Clear') : '—'}
          />
          <StatTile
            label="Flame"
            icon={<Flame size={14} />}
            alert={Boolean(latest?.flame_detected)}
            muted={!latest}
            value={latest ? (latest.flame_detected ? 'Detected' : 'Clear') : '—'}
          />
          <StatTile
            label="Vibration"
            icon={<Vibrate size={14} />}
            alert={Boolean(latest?.vibration_detected)}
            muted={!latest}
            value={latest ? (latest.vibration_detected ? 'Active' : 'Still') : '—'}
          />
          <StatTile
            label="Motion"
            icon={<Zap size={14} />}
            alert={Boolean(latest?.motion_detected)}
            muted={!latest}
            value={latest ? (latest.motion_detected ? 'Active' : 'None') : '—'}
          />
          <StatTile
            label="Distance"
            icon={<Ruler size={14} />}
            alert={(latest?.distance_cm ?? 999) < 15}
            muted={latest?.distance_cm == null}
            value={latest?.distance_cm != null ? `${latest.distance_cm} cm` : '—'}
          />
          <StatTile
            label="Light Level"
            icon={<Lightbulb size={14} />}
            muted={latest?.light_level == null}
            value={latest?.light_level != null ? latest.light_level : '—'}
          />
          <StatTile
            label="Device"
            icon={<Gauge size={14} />}
            muted={!latest}
            value={latest?.device_id ?? '—'}
          />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Raw JSON</CardTitle>
        </CardHeader>
        <CardContent className="pt-0">
          <JsonViewer data={latestRaw ?? { status: 'awaiting first packet' }} maxHeight="140px" />
        </CardContent>
      </Card>

      <Card className="flex min-h-0 flex-1 flex-col">
        <CardHeader>
          <CardTitle>Live Stream</CardTitle>
          <span className="font-mono text-2xs text-text-muted">{log.length} msgs</span>
        </CardHeader>
        <CardContent className="min-h-0 flex-1 pt-2">
          <LiveLog
            items={log}
            emptyLabel="Waiting for Arduino data..."
            renderItem={(entry) => (
              <div className="rounded-md border border-line bg-panel px-2.5 py-2">
                <div className="mb-1 flex items-center justify-between">
                  <span className="font-mono text-2xs text-cyan">{formatClockTimeMs(entry.timestamp)}</span>
                </div>
                <JsonViewer data={entry.data.raw} className="border-0 bg-transparent p-0" />
              </div>
            )}
          />
        </CardContent>
      </Card>
    </section>
  )
}
