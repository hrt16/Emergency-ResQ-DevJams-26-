/**
 * Type definitions mirroring the event envelopes broadcast by the backend's
 * `/ws/dashboard` WebSocket (see `backend/realtime/broadcaster.py` and its
 * call sites in `arduino/serial_manager.py`, `services/mobile_gateway.py`,
 * and `services/pipeline.py`).
 */

export type RiskLevel = 'safe' | 'low' | 'moderate' | 'high' | 'critical'

// ---------------------------------------------------------------------------
// Arduino
// ---------------------------------------------------------------------------

export interface ArduinoParsedReading {
  temperature_c: number | null
  humidity_pct: number | null
  smoke_detected: boolean
  gas_detected: boolean
  gas_ppm: number | null
  flame_detected: boolean
  motion_detected: boolean
  vibration_detected: boolean
  distance_cm: number | null
  light_level: number | null
  device_id: string
  timestamp: string
}

export interface ArduinoEventData {
  raw: Record<string, unknown>
  parsed: ArduinoParsedReading
  timestamp: string
}

export interface ArduinoStatusData {
  connected: boolean
  port: string | null
  error: string | null
  reconnect_attempts?: number
}

// ---------------------------------------------------------------------------
// Mobile
// ---------------------------------------------------------------------------

export interface MobileParsedPayload {
  device_id: string
  person_detected: boolean
  person_count: number
  fall_detected: boolean
  fall_confidence: number | null
  depth_estimate_m: number | null
  motion_x: number | null
  motion_y: number | null
  motion_speed: number | null
  gps: { latitude: number; longitude: number; accuracy_m: number | null } | null
  orientation: { pitch: number | null; roll: number | null; yaw: number | null } | null
  accelerometer: { x: number; y: number; z: number } | null
  gyroscope: { x: number; y: number; z: number } | null
  camera_labels: string[]
  detection_confidence: number | null
  timestamp: string
}

export interface MobileEventData {
  raw: Record<string, unknown>
  parsed: MobileParsedPayload
  timestamp: string
}

export interface MobileStatusData {
  connected: boolean
  active_clients: number
}

// ---------------------------------------------------------------------------
// LLM
// ---------------------------------------------------------------------------

export interface RiskBreakdown {
  environmental_risk: number
  human_risk: number
  motion_risk: number
  overall_risk: number
  confidence_score: number
}

export interface RetrievedDocument {
  category: string
  text: string
}

export interface LLMContextSnapshot {
  sensor_reading: ArduinoParsedReading | null
  mobile_payload: MobileParsedPayload | null
  risk: RiskBreakdown
  triggered_flags: string[]
  retrieved_documents: RetrievedDocument[]
}

export interface LLMSafetyResponse {
  overall_status: string
  risk_level: RiskLevel
  confidence: number
  reasoning: string[]
  predicted_next_event: string
  recommended_actions: string[]
  arduino_action: { buzzer: boolean; duration: number }
  alert_required: boolean
}

export interface LLMDecision {
  risk_level: RiskLevel
  alert_required: boolean
  fall_detected: boolean
  unsafe_environment: boolean
  high_gas_level: boolean
  emergency: boolean
  normal_situation: boolean
}

export interface LLMTiming {
  prompt_generation_ms: number
  llm_response_ms: number
  total_ms: number
}

export interface LLMEventData {
  context_id: string
  prompt: string
  context: LLMContextSnapshot
  raw_response: string
  llm_response: LLMSafetyResponse
  decision: LLMDecision
  timing: LLMTiming
  confidence: number
  validation: { success: boolean; attempts: number; error: string | null }
  actions_taken: Record<string, unknown>
}

// ---------------------------------------------------------------------------
// Envelope + union
// ---------------------------------------------------------------------------

export type DashboardEvent =
  | { type: 'arduino_event'; timestamp: string; data: ArduinoEventData }
  | { type: 'arduino_status'; timestamp: string; data: ArduinoStatusData }
  | { type: 'mobile_event'; timestamp: string; data: MobileEventData }
  | { type: 'mobile_status'; timestamp: string; data: MobileStatusData }
  | { type: 'llm_event'; timestamp: string; data: LLMEventData }

export type ConnectionState = 'connecting' | 'connected' | 'disconnected'

/** A log entry as displayed in a LiveLog list (newest first). */
export interface LogEntry<T> {
  id: string
  timestamp: string
  data: T
}
