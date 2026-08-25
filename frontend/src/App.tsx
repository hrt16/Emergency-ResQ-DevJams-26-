import { useEffect, useRef, useState } from 'react'
import { Footer } from '@/components/Footer'
import { Header } from '@/components/Header'
import { ArduinoPanel } from '@/components/panels/ArduinoPanel'
import { LLMPanel } from '@/components/panels/LLMPanel'
import { MobilePanel } from '@/components/panels/MobilePanel'
import { PipelineFlow, type PipelineStageId } from '@/components/PipelineFlow'
import { Toaster } from '@/components/ui/Toaster'
import { useDashboardStream } from '@/hooks/useDashboardStream'
import { useToasts } from '@/hooks/useToasts'

export default function App() {
  const { toasts, push, dismiss } = useToasts()

  const state = useDashboardStream({
    onArduinoConnected: () => push({ tone: 'success', title: 'Arduino connected', description: 'Serial link established' }),
    onArduinoDisconnected: () => push({ tone: 'danger', title: 'Arduino disconnected', description: 'Attempting to reconnect...' }),
    onMobileConnected: () => push({ tone: 'success', title: 'Mobile app connected', description: 'Streaming AI inference data' }),
    onMobileDisconnected: () => push({ tone: 'warning', title: 'Mobile app disconnected' }),
    onBackendConnected: () => push({ tone: 'info', title: 'Backend online', description: 'Dashboard stream established' }),
    onBackendDisconnected: () => push({ tone: 'danger', title: 'Backend offline', description: 'Reconnecting to dashboard stream...' }),
    onAlert: (data) =>
      push({
        tone: 'danger',
        title: `Alert: ${data.decision.risk_level.toUpperCase()}`,
        description: data.llm_response.overall_status,
      }),
  })

  const [pulses, setPulses] = useState<Partial<Record<PipelineStageId, number>>>({})
  const timersRef = useRef<ReturnType<typeof setTimeout>[]>([])

  // Ingest pulse whenever a new Arduino or Mobile packet arrives.
  useEffect(() => {
    if (state.arduino.packetCount === 0) return
    setPulses((p) => ({ ...p, ingest: Date.now() }))
  }, [state.arduino.packetCount])

  useEffect(() => {
    if (state.mobile.packetCount === 0) return
    setPulses((p) => ({ ...p, ingest: Date.now() }))
  }, [state.mobile.packetCount])

  // Sequence fusion -> RAG -> LLM -> decision pulses to trace one reasoning cycle.
  useEffect(() => {
    if (!state.llm.latest) return
    timersRef.current.forEach(clearTimeout)
    timersRef.current = []

    const { prompt_generation_ms, llm_response_ms } = state.llm.latest.timing
    const now = Date.now()
    setPulses((p) => ({ ...p, fusion: now, rag: now }))

    timersRef.current.push(
      setTimeout(() => setPulses((p) => ({ ...p, llm: Date.now() })), Math.min(prompt_generation_ms, 600)),
    )
    timersRef.current.push(
      setTimeout(
        () => setPulses((p) => ({ ...p, decision: Date.now() })),
        Math.min(prompt_generation_ms, 600) + Math.min(llm_response_ms, 800),
      ),
    )

    return () => {
      timersRef.current.forEach(clearTimeout)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state.llm.requestCount])

  const [uptimeSeconds, setUptimeSeconds] = useState(0)
  useEffect(() => {
    if (!state.connectedSince) return
    const id = setInterval(() => {
      setUptimeSeconds(Math.floor((Date.now() - (state.connectedSince ?? Date.now())) / 1000))
    }, 1000)
    return () => clearInterval(id)
  }, [state.connectedSince])

  const avgLlmLatency = state.llm.requestCount > 0 ? state.llm.totalLatencyMs / state.llm.requestCount : 0
  const activeConnections =
    (state.backendConnection === 'connected' ? 1 : 0) +
    (state.arduino.connected ? 1 : 0) +
    state.mobile.activeClients

  const llmActive = Boolean(pulses.llm && Date.now() - pulses.llm < 2500)
  const alertActive = Boolean(state.llm.latest?.decision.emergency || state.llm.latest?.decision.alert_required)

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-void">
      <Header
        backendConnection={state.backendConnection}
        arduinoConnected={state.arduino.connected}
        mobileConnected={state.mobile.connected}
        llmActive={llmActive}
      />

      <PipelineFlow pulses={pulses} alertActive={alertActive} />

      <main className="grid min-h-0 flex-1 grid-cols-1 divide-y divide-line overflow-hidden lg:grid-cols-3 lg:divide-x lg:divide-y-0">
        <div className="min-h-0 overflow-hidden">
          <ArduinoPanel
            connected={state.arduino.connected}
            latest={state.arduino.latest}
            latestRaw={state.arduino.latestRaw}
            lastSeen={state.arduino.lastSeen}
            log={state.arduino.log}
          />
        </div>
        <div className="min-h-0 overflow-hidden">
          <MobilePanel
            connected={state.mobile.connected}
            activeClients={state.mobile.activeClients}
            latest={state.mobile.latest}
            latestRaw={state.mobile.latestRaw}
            lastSeen={state.mobile.lastSeen}
            log={state.mobile.log}
          />
        </div>
        <div className="min-h-0 overflow-hidden">
          <LLMPanel latest={state.llm.latest} log={state.llm.log} />
        </div>
      </main>

      <Footer
        arduinoPackets={state.arduino.packetCount}
        mobilePackets={state.mobile.packetCount}
        llmRequests={state.llm.requestCount}
        avgLlmLatencyMs={avgLlmLatency}
        uptimeSeconds={uptimeSeconds}
        activeConnections={activeConnections}
      />

      <Toaster toasts={toasts} onDismiss={dismiss} />
    </div>
  )
}
