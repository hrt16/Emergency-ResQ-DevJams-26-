/**
 * Type definitions mirroring the event envelopes broadcast by the backend's
 * `/ws/dashboard` WebSocket (see `backend/realtime/broadcaster.py`,
 * `services/mobile_gateway.py`, and `services/pipeline.py`).
 */

export type RiskLevel = 'safe' | 'low' | 'moderate' | 'high' | 'critical'

// ---------------------------------------------------------------------------
// Mobile Edge AI
// ---------------------------------------------------------------------------

export interface MobileParsedPayload {
  device_id: string
  node_id?: string
  person_detected: boolean
  person_count: number
  fire_detected?: boolean
  smoke_detected?: boolean
  fall_detected: boolean
  fall_confidence: number | null
  depth_estimate_m: number | null
  motion_x: number | null
  motion_y: number | null
  motion_speed: number | null
  audio_transcript?: string
  gps: { latitude: number; longitude: number; accuracy_m: number | null } | null
  orientation: { pitch: number | null; roll: number | null; yaw: number | null } | null
  accelerometer: { x: number; y: number; z: number } | null
  gyroscope: { x: number; y: number; z: number } | null
  camera_labels: string[]
  detection_confidence: number | null
  frame_base64?: string | null
  image_base64?: string | null
  bounding_boxes?: Array<{
    xmin: number
    ymin: number
    xmax: number
    ymax: number
    class_name?: string
    className?: string
    confidence?: number
    track_id?: number
  }>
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
// Tactical Routing & Topology
// ---------------------------------------------------------------------------

export interface RoutingPlan {
  origin_node: string
  destination_node: string
  destination_name: string
  path: string[]
  path_names: string[]
  total_distance_m: number
  is_safe: boolean
  navigational_steps: string[]
  hazards_avoided: string[]
}

export interface RoutingEventData {
  routing_plan: RoutingPlan
  topology: Record<string, unknown>
}

// ---------------------------------------------------------------------------
// LLM & Tactical Brief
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
  mobile_payload: MobileParsedPayload | null
  risk: RiskBreakdown
  triggered_flags: string[]
  routing_plan: RoutingPlan | null
  retrieved_documents: RetrievedDocument[]
}

export interface LLMSafetyResponse {
  overall_status: string
  risk_level: RiskLevel
  confidence: number
  reasoning: string[]
  predicted_next_event: string
  recommended_actions: string[]
  alert_required: boolean
}

export interface TacticalRescueBrief {
  incident_summary: string
  severity_level: string
  trapped_victims_summary: Array<{
    node_id: string
    location_name: string
    count: number
    triage_priority: string
  }>
  evacuation_destination: string
  evacuation_steps: string[]
  hazmat_warnings: string[]
  first_responder_directives: string[]
  shelter_in_place_required: boolean
  confidence: number
}

export interface LLMDecision {
  risk_level: RiskLevel
  alert_required: boolean
  fall_detected: boolean
  fire_detected?: boolean
  smoke_detected?: boolean
  unsafe_environment: boolean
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
  tactical_brief?: TacticalRescueBrief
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
  | { type: 'mobile_event'; timestamp: string; data: MobileEventData }
  | { type: 'mobile_status'; timestamp: string; data: MobileStatusData }
  | { type: 'routing_event'; timestamp: string; data: RoutingEventData }
  | { type: 'llm_event'; timestamp: string; data: LLMEventData }

export type ConnectionState = 'connecting' | 'connected' | 'disconnected'

/** A log entry as displayed in a LiveLog list (newest first). */
export interface LogEntry<T> {
  id: string
  timestamp: string
  data: T
}
