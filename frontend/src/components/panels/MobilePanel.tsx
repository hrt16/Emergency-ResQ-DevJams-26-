import {
  Activity,
  Compass,
  Eye,
  Gauge,
  MapPin,
  PersonStanding,
  ScanFace,
  Smartphone,
} from 'lucide-react'
import { Badge } from '@/components/ui/Badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { JsonViewer } from '@/components/ui/JsonViewer'
import { LiveLog } from '@/components/LiveLog'
import { StatTile } from '@/components/StatTile'
import { StatusPill } from '@/components/StatusPill'
import { formatClockTimeMs, formatConfidence } from '@/lib/formatters'
import type { LogEntry, MobileEventData } from '@/types/dashboard'

interface MobilePanelProps {
  connected: boolean
  activeClients: number
  latest: MobileEventData['parsed'] | null
  latestRaw: Record<string, unknown> | null
  lastSeen: string | null
  log: LogEntry<MobileEventData>[]
}

export function MobilePanel({
  connected,
  activeClients,
  latest,
  latestRaw,
  lastSeen,
  log,
}: MobilePanelProps) {
  return (
    <section className="flex h-full min-h-0 flex-col gap-3 overflow-hidden p-3">
      <div className="flex items-center justify-between">
        <h2 className="font-sans text-xs font-semibold uppercase tracking-wider text-text-secondary">
          Mobile App Data
        </h2>
        <StatusPill label="App" connected={connected} detail={`${activeClients} client(s)`} />
      </div>

      <div className="font-mono text-2xs text-text-muted">
        Last packet: <span className="text-text-secondary">{lastSeen ? formatClockTimeMs(lastSeen) : '—'}</span>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>AI Detection Summary</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-2 gap-2">
          <StatTile
            label="Person"
            icon={<ScanFace size={14} />}
            muted={!latest}
            value={latest ? `${latest.person_count} detected` : '—'}
          />
          <StatTile
            label="Fall"
            icon={<PersonStanding size={14} />}
            alert={Boolean(latest?.fall_detected)}
            muted={!latest}
            value={
              latest
                ? latest.fall_detected
                  ? `Detected (${formatConfidence(latest.fall_confidence)})`
                  : 'None'
                : '—'
            }
          />
          <StatTile
            label="Motion Speed"
            icon={<Activity size={14} />}
            alert={(latest?.motion_speed ?? 0) > 8}
            muted={latest?.motion_speed == null}
            value={latest?.motion_speed != null ? latest.motion_speed.toFixed(2) : '—'}
          />
          <StatTile
            label="Depth Est."
            icon={<Eye size={14} />}
            muted={latest?.depth_estimate_m == null}
            value={latest?.depth_estimate_m != null ? `${latest.depth_estimate_m} m` : '—'}
          />
          <StatTile
            label="Orientation"
            icon={<Compass size={14} />}
            muted={!latest?.orientation}
            value={
              latest?.orientation
                ? `P${latest.orientation.pitch ?? 0}° R${latest.orientation.roll ?? 0}°`
                : '—'
            }
          />
          <StatTile
            label="GPS"
            icon={<MapPin size={14} />}
            muted={!latest?.gps}
            value={latest?.gps ? `${latest.gps.latitude.toFixed(3)}, ${latest.gps.longitude.toFixed(3)}` : '—'}
          />
          <StatTile
            label="Detection Conf."
            icon={<Gauge size={14} />}
            muted={latest?.detection_confidence == null}
            value={formatConfidence(latest?.detection_confidence)}
          />
          <StatTile
            label="Device"
            icon={<Smartphone size={14} />}
            muted={!latest}
            value={latest?.device_id ?? '—'}
          />
        </CardContent>
        {latest && latest.camera_labels.length > 0 && (
          <div className="flex flex-wrap gap-1.5 border-t border-line px-3.5 py-2.5">
            {latest.camera_labels.map((label) => (
              <Badge key={label} tone="emerald">
                {label}
              </Badge>
            ))}
          </div>
        )}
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
            emptyLabel="Waiting for mobile app data..."
            renderItem={(entry) => (
              <div className="rounded-md border border-line bg-panel px-2.5 py-2">
                <div className="mb-1 flex items-center justify-between">
                  <span className="font-mono text-2xs text-emerald">{formatClockTimeMs(entry.timestamp)}</span>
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
