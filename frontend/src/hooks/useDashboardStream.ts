import { useCallback, useEffect, useReducer, useRef } from 'react'
import { config } from '@/services/config'
import { ReconnectingSocket } from '@/services/websocket'
import type {
  ArduinoEventData,
  ArduinoParsedReading,
  ConnectionState,
  DashboardEvent,
  LLMEventData,
  LogEntry,
  MobileEventData,
  MobileParsedPayload,
} from '@/types/dashboard'

interface DashboardState {
  backendConnection: ConnectionState
  connectedSince: number | null
  arduino: {
    connected: boolean
    port: string | null
    error: string | null
    lastSeen: string | null
    latest: ArduinoParsedReading | null
    latestRaw: Record<string, unknown> | null
    log: LogEntry<ArduinoEventData>[]
    packetCount: number
  }
  mobile: {
    connected: boolean
    activeClients: number
    lastSeen: string | null
    latest: MobileParsedPayload | null
    latestRaw: Record<string, unknown> | null
    log: LogEntry<MobileEventData>[]
    packetCount: number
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
  arduino: {
    connected: false,
    port: null,
    error: null,
    lastSeen: null,
    latest: null,
    latestRaw: null,
    log: [],
    packetCount: 0,
  },
  mobile: {
    connected: false,
    activeClients: 0,
    lastSeen: null,
    latest: null,
    latestRaw: null,
    log: [],
    packetCount: 0,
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
        case 'arduino_status':
          return {
            ...state,
            arduino: {
              ...state.arduino,
              connected: evt.data.connected,
              port: evt.data.port,
              error: evt.data.error,
            },
          }
        case 'arduino_event': {
          const entry: LogEntry<ArduinoEventData> = {
            id: nextId(),
            timestamp: evt.data.timestamp,
            data: evt.data,
          }
          return {
            ...state,
            arduino: {
              ...state.arduino,
              connected: true,
              lastSeen: evt.data.timestamp,
              latest: evt.data.parsed,
              latestRaw: evt.data.raw,
              log: pushCapped(state.arduino.log, entry),
              packetCount: state.arduino.packetCount + 1,
            },
          }
        }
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
            timestamp: evt.data.timestamp,
            data: evt.data,
          }
          return {
            ...state,
            mobile: {
              ...state.mobile,
              connected: true,
              lastSeen: evt.data.timestamp,
              latest: evt.data.parsed,
              latestRaw: evt.data.raw,
              log: pushCapped(state.mobile.log, entry),
              packetCount: state.mobile.packetCount + 1,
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
    default:
      return state
  }
}

export interface DashboardStreamEvents {
  onArduinoConnected?: () => void
  onArduinoDisconnected?: () => void
  onMobileConnected?: () => void
  onMobileDisconnected?: () => void
  onAlert?: (data: LLMEventData) => void
  onBackendConnected?: () => void
  onBackendDisconnected?: () => void
}

/** Connects to the backend's /ws/dashboard stream and reduces incoming events into state. */
export function useDashboardStream(callbacks: DashboardStreamEvents = {}) {
  const [state, dispatch] = useReducer(reducer, initialState)
  const socketRef = useRef<ReconnectingSocket | null>(null)
  const callbacksRef = useRef(callbacks)
  callbacksRef.current = callbacks

  const prevArduinoConnected = useRef(false)
  const prevMobileConnected = useRef(false)
  const prevBackendConnected = useRef(false)

  const handleEvent = useCallback((event: DashboardEvent) => {
    dispatch({ kind: 'event', event })
    if (event.type === 'llm_event' && event.data.decision.alert_required) {
      callbacksRef.current.onAlert?.(event.data)
    }
  }, [])

  useEffect(() => {
    const socket = new ReconnectingSocket({
      url: config.dashboardWsUrl,
      onOpen: () => {
        dispatch({ kind: 'ws_open' })
      },
      onClose: () => {
        dispatch({ kind: 'ws_close' })
      },
      onMessage: (raw) => {
        try {
          const parsed = JSON.parse(raw) as DashboardEvent
          handleEvent(parsed)
        } catch {
          // ignore malformed frames
        }
      },
    })
    socketRef.current = socket
    socket.connect()
    return () => socket.close()
  }, [handleEvent])

  // Fire toast-worthy callbacks on state transitions.
  useEffect(() => {
    if (state.arduino.connected && !prevArduinoConnected.current) {
      callbacksRef.current.onArduinoConnected?.()
    } else if (!state.arduino.connected && prevArduinoConnected.current) {
      callbacksRef.current.onArduinoDisconnected?.()
    }
    prevArduinoConnected.current = state.arduino.connected
  }, [state.arduino.connected])

  useEffect(() => {
    if (state.mobile.connected && !prevMobileConnected.current) {
      callbacksRef.current.onMobileConnected?.()
    } else if (!state.mobile.connected && prevMobileConnected.current) {
      callbacksRef.current.onMobileDisconnected?.()
    }
    prevMobileConnected.current = state.mobile.connected
  }, [state.mobile.connected])

  useEffect(() => {
    const connected = state.backendConnection === 'connected'
    if (connected && !prevBackendConnected.current) {
      callbacksRef.current.onBackendConnected?.()
    } else if (!connected && prevBackendConnected.current) {
      callbacksRef.current.onBackendDisconnected?.()
    }
    prevBackendConnected.current = connected
  }, [state.backendConnection])

  return state
}

export type { DashboardState }
