import { useCallback, useEffect, useReducer, useRef } from 'react'
import { config } from '@/services/config'
import { ReconnectingSocket } from '@/services/websocket'
import type {
  ConnectionState,
  DashboardEvent,
  LLMEventData,
  LogEntry,
  MobileEventData,
  MobileParsedPayload,
  RoutingPlan,
} from '@/types/dashboard'

interface DashboardState {
  backendConnection: ConnectionState
  connectedSince: number | null
  mobile: {
    connected: boolean
    activeClients: number
    lastSeen: string | null
    latest: MobileParsedPayload | null
    latestRaw: Record<string, unknown> | null
    log: LogEntry<MobileEventData>[]
    packetCount: number
  }
  routing: {
    latestPlan: RoutingPlan | null
    topology: Record<string, unknown> | null
    lastUpdated: string | null
  }
  llm: {
    latest: LLMEventData | null
    log: LogEntry<LLMEventData>[]
    requestCount: number
    totalLatencyMs: number
  }
}

const initialState: DashboardState = {
  backendConnection: 'connecting',
  connectedSince: null,
  mobile: {
    connected: false,
    activeClients: 0,
    lastSeen: null,
    latest: null,
    latestRaw: null,
    log: [],
    packetCount: 0,
  },
  routing: {
    latestPlan: null,
    topology: null,
    lastUpdated: null,
  },
  llm: {
    latest: null,
    log: [],
    requestCount: 0,
    totalLatencyMs: 0,
  },
}

type Action =
  | { kind: 'ws_open' }
  | { kind: 'ws_close' }
  | { kind: 'event'; event: DashboardEvent }

let idCounter = 0
function nextId(): string {
  idCounter += 1
  return `evt-${idCounter}-${Date.now()}`
}

function pushCapped<T>(log: LogEntry<T>[], entry: LogEntry<T>): LogEntry<T>[] {
  const next = [entry, ...log]
  if (next.length > config.maxLogEntries) next.length = config.maxLogEntries
  return next
}

function reducer(state: DashboardState, action: Action): DashboardState {
  switch (action.kind) {
    case 'ws_open':
      return { ...state, backendConnection: 'connected', connectedSince: Date.now() }
    case 'ws_close':
      return { ...state, backendConnection: 'disconnected' }
    case 'event': {
      const evt = action.event
      switch (evt.type) {
        case 'mobile_status':
          return {
            ...state,
            mobile: {
              ...state.mobile,
              connected: evt.data.connected,
              activeClients: evt.data.active_clients,
            },
          }
        case 'mobile_event': {
          const entry: LogEntry<MobileEventData> = {
            id: nextId(),
            timestamp: evt.timestamp,
            data: evt.data,
          }
          return {
            ...state,
            mobile: {
              ...state.mobile,
              connected: true,
              latest: evt.data.parsed,
              latestRaw: evt.data.raw,
              lastSeen: evt.timestamp,
              log: pushCapped(state.mobile.log, entry),
              packetCount: state.mobile.packetCount + 1,
            },
          }
        }
        case 'routing_event': {
          return {
            ...state,
            routing: {
              latestPlan: evt.data.routing_plan,
              topology: evt.data.topology,
              lastUpdated: evt.timestamp,
            },
          }
        }
        case 'llm_event': {
          const entry: LogEntry<LLMEventData> = {
            id: nextId(),
            timestamp: evt.timestamp,
            data: evt.data,
          }
          return {
            ...state,
            llm: {
              latest: evt.data,
              log: pushCapped(state.llm.log, entry),
              requestCount: state.llm.requestCount + 1,
              totalLatencyMs: state.llm.totalLatencyMs + evt.data.timing.total_ms,
            },
          }
        }
        default:
          return state
      }
    }
  }
}

export interface UseDashboardStreamCallbacks {
  onMobileConnected?: () => void
  onMobileDisconnected?: () => void
  onBackendConnected?: () => void
  onBackendDisconnected?: () => void
  onAlert?: (data: LLMEventData) => void
}

export function useDashboardStream(callbacks: UseDashboardStreamCallbacks = {}) {
  const [state, dispatch] = useReducer(reducer, initialState)
  const callbacksRef = useRef(callbacks)
  callbacksRef.current = callbacks

  const prevBackendState = useRef<ConnectionState>('connecting')
  const prevMobileConnected = useRef(false)

  const handleMessage = useCallback((raw: string) => {
    try {
      const parsed = JSON.parse(raw) as DashboardEvent
      dispatch({ kind: 'event', event: parsed })

      if (parsed.type === 'llm_event' && (parsed.data.decision.emergency || parsed.data.decision.alert_required)) {
        callbacksRef.current.onAlert?.(parsed.data)
      }
    } catch {
      // Ignore unparseable frames
    }
  }, [])

  useEffect(() => {
    const socket = new ReconnectingSocket({
      url: config.dashboardWsUrl,
      onOpen: () => dispatch({ kind: 'ws_open' }),
      onClose: () => dispatch({ kind: 'ws_close' }),
      onMessage: handleMessage,
    })
    socket.connect()
    return () => socket.close()
  }, [handleMessage])

  // Connection edge notifications
  useEffect(() => {
    if (state.backendConnection === 'connected' && prevBackendState.current !== 'connected') {
      callbacksRef.current.onBackendConnected?.()
    } else if (state.backendConnection === 'disconnected' && prevBackendState.current === 'connected') {
      callbacksRef.current.onBackendDisconnected?.()
    }
    prevBackendState.current = state.backendConnection
  }, [state.backendConnection])

  useEffect(() => {
    if (state.mobile.connected && !prevMobileConnected.current) {
      callbacksRef.current.onMobileConnected?.()
    } else if (!state.mobile.connected && prevMobileConnected.current) {
      callbacksRef.current.onMobileDisconnected?.()
    }
    prevMobileConnected.current = state.mobile.connected
  }, [state.mobile.connected])

  return state
}
