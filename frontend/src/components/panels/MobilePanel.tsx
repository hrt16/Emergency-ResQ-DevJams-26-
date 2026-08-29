import { useState, useRef, useEffect } from 'react'
import {
  Activity,
  Camera,
  Compass,
  Eye,
  Flame,
  Gauge,
  MapPin,
  PersonStanding,
  ScanFace,
  ShieldAlert,
  Smartphone,
  Video,
  RefreshCw,
} from 'lucide-react'
import { Badge } from '@/components/ui/Badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { JsonViewer } from '@/components/ui/JsonViewer'
import { LiveLog } from '@/components/LiveLog'
import { StatTile } from '@/components/StatTile'
import { StatusPill } from '@/components/StatusPill'
import { formatClockTimeMs, formatConfidence } from '@/lib/formatters'
import { config } from '@/services/config'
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
  const [streamMode, setStreamMode] = useState<'backend' | 'webcam'>('backend')
  const videoRef = useRef<HTMLVideoElement>(null)
  const streamKeyRef = useRef(0)

  const frameBase64 =
    latest?.frame_base64 ||
    latest?.image_base64 ||
    (latestRaw?.frame_base64 as string) ||
    (latestRaw?.image_base64 as string) ||
    null

  const boundingBoxes =
    latest?.bounding_boxes ||
    (latestRaw?.bounding_boxes as Array<any>) ||
    (latestRaw?.detections as Array<any>) ||
    []

  const mjpegUrl = `${config.httpBaseUrl}/video/stream`

  // Handle local webcam activation
  useEffect(() => {
    let localStream: MediaStream | null = null

    if (streamMode === 'webcam') {
      navigator.mediaDevices
        ?.getUserMedia({ video: { width: { ideal: 1280 }, height: { ideal: 720 } } })
        .then((stream) => {
          localStream = stream
          if (videoRef.current) {
            videoRef.current.srcObject = stream
            videoRef.current.play().catch(() => {})
          }
        })
        .catch((err) => {
          console.warn('Webcam access error:', err)
        })
    } else {
      if (videoRef.current && videoRef.current.srcObject) {
        const stream = videoRef.current.srcObject as MediaStream
        stream.getTracks().forEach((track) => track.stop())
        videoRef.current.srcObject = null
      }
    }

    return () => {
      if (localStream) {
        localStream.getTracks().forEach((track) => track.stop())
      }
    }
  }, [streamMode])

  const toggleWebcam = () => {
    setStreamMode((prev) => (prev === 'webcam' ? 'backend' : 'webcam'))
  }

  const reloadStream = () => {
    streamKeyRef.current += 1
  }

  return (
    <section className="flex h-full min-h-0 flex-col gap-3 overflow-y-auto p-3 custom-scrollbar">
      <div className="flex items-center justify-between">
        <h2 className="font-sans text-xs font-semibold uppercase tracking-wider text-text-secondary">
          Mobile App Data & Live Video
        </h2>
        <StatusPill label="App" connected={connected} detail={`${activeClients} client(s)`} />
      </div>

      <div className="font-mono text-2xs text-text-muted">
        Last packet: <span className="text-text-secondary">{lastSeen ? formatClockTimeMs(lastSeen) : '—'}</span>
      </div>

      {/* Live Camera Video Feed & Tactical HUD Overlay */}
      <Card className="border-emerald/30 bg-background-elevated/80 shadow-lg">
        <CardHeader className="flex flex-row items-center justify-between pb-2">
          <div className="flex items-center gap-2">
            <Video size={14} className="text-emerald animate-pulse" />
            <CardTitle className="text-xs font-mono font-bold uppercase tracking-wider text-text-primary">
              Live Camera Feed {streamMode === 'webcam' ? '(Local Webcam)' : '(Edge Node)'}
            </CardTitle>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={toggleWebcam}
              className={`flex items-center gap-1 px-2 py-0.5 rounded text-3xs font-mono border transition-colors ${
                streamMode === 'webcam'
                  ? 'bg-cyan-500/20 border-cyan-400 text-cyan-300'
                  : 'bg-panel border-line text-text-secondary hover:text-text-primary'
              }`}
              title="Toggle Local Webcam / Backend Video Stream"
            >
              <Camera size={11} />
              {streamMode === 'webcam' ? 'Use Edge Stream' : 'Use Webcam'}
            </button>
            <button
              onClick={reloadStream}
              className="p-1 rounded bg-panel border border-line text-text-secondary hover:text-text-primary text-3xs"
              title="Reload Video Stream"
            >
              <RefreshCw size={10} />
            </button>
            <Badge tone="emerald" className="animate-pulse text-3xs font-mono">
              ● LIVE
            </Badge>
          </div>
        </CardHeader>

        <CardContent className="pt-0">
          <div className="relative aspect-video w-full overflow-hidden rounded-md border border-line bg-black flex items-center justify-center">
            {streamMode === 'webcam' ? (
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                className="h-full w-full object-contain"
              />
            ) : frameBase64 ? (
              <img
                key={`b64-${streamKeyRef.current}`}
                src={frameBase64.startsWith('data:') ? frameBase64 : `data:image/jpeg;base64,${frameBase64}`}
                alt="Mobile Edge Camera Stream"
                className="h-full w-full object-contain"
              />
            ) : (
              <img
                key={`mjpeg-${streamKeyRef.current}`}
                src={`${mjpegUrl}?t=${streamKeyRef.current}`}
                alt="Live Edge Video Stream"
                className="h-full w-full object-contain"
              />
            )}

            {/* Tactical Corner HUD Reticles */}
            <div className="pointer-events-none absolute inset-0">
              <div className="absolute top-2 left-2 w-4 h-4 border-t-2 border-l-2 border-emerald/80" />
              <div className="absolute top-2 right-2 w-4 h-4 border-t-2 border-r-2 border-emerald/80" />
              <div className="absolute bottom-2 left-2 w-4 h-4 border-b-2 border-l-2 border-emerald/80" />
              <div className="absolute bottom-2 right-2 w-4 h-4 border-b-2 border-r-2 border-emerald/80" />
              <div className="absolute top-3 right-3 font-mono text-3xs text-emerald bg-background/80 px-1.5 py-0.5 rounded border border-emerald/40">
                NODE: {latest?.node_id ?? 'N-104'}
              </div>
              <div className="absolute bottom-3 left-3 font-mono text-3xs text-text-secondary bg-background/80 px-1.5 py-0.5 rounded border border-line">
                FEED: {streamMode === 'webcam' ? 'BROWSER WEBCAM' : 'EDGE AI OPTICAL'}
              </div>
            </div>

            {/* Live Tactical Bounding Boxes Overlay */}
            {boundingBoxes.map((box, idx) => {
              const xmin = box.xmin ?? (box.bbox ? box.bbox[0] : 0)
              const ymin = box.ymin ?? (box.bbox ? box.bbox[1] : 0)
              const xmax = box.xmax ?? (box.bbox ? box.bbox[2] : 0)
              const ymax = box.ymax ?? (box.bbox ? box.bbox[3] : 0)
              const name = box.className ?? box.class_name ?? box.class ?? 'detection'
              const conf = box.confidence ? Math.round(box.confidence * 100) : 90
              const isFire = name === 'fire'
              const isSmoke = name === 'smoke'
              const isHuman = name === 'human' || name === 'person' || name === 'face'

              const borderColor = isFire
                ? 'border-red-500 bg-red-500/15 text-red-400'
                : isSmoke
                ? 'border-amber-500 bg-amber-500/15 text-amber-400'
                : isHuman
                ? 'border-cyan-400 bg-cyan-400/15 text-cyan-300'
                : 'border-emerald-400 bg-emerald-400/15 text-emerald-300'

              return (
                <div
                  key={idx}
                  className={`absolute border-2 rounded-sm pointer-events-none transition-all duration-150 ${borderColor}`}
                  style={{
                    left: `${xmin * 100}%`,
                    top: `${ymin * 100}%`,
                    width: `${(xmax - xmin) * 100}%`,
                    height: `${(ymax - ymin) * 100}%`,
                  }}
                >
                  <span className="absolute -top-5 left-0 font-mono text-3xs font-bold px-1 py-0.2 bg-background/90 rounded border border-line">
                    {name.toUpperCase()} {conf}%
                  </span>
                </div>
              )
            })}
          </div>
        </CardContent>
      </Card>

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
            label="Fire"
            icon={<Flame size={14} />}
            alert={Boolean(latest?.fire_detected)}
            muted={!latest}
            value={latest?.fire_detected ? 'ACTIVE FLAME' : 'None'}
          />
          <StatTile
            label="Smoke"
            icon={<ShieldAlert size={14} />}
            alert={Boolean(latest?.smoke_detected)}
            muted={!latest}
            value={latest?.smoke_detected ? 'OPTICAL HAZE' : 'None'}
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
