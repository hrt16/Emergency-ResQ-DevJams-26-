// Simulated scan data for the fire & rescue response template.
// Replace these values with live feeds from your sensors / detection model.

export type Severity = "critical" | "warning" | "nominal"

export type Sensor = {
  id: string
  label: string
  value: number
  unit: string
  max: number
  status: Severity
}

export type Victim = {
  id: string
  label: string
  zone: string
  confidence: number
  distance: number // meters from responder entry
  vitals: "moving" | "still" | "unknown"
  triage: Severity
  x: number // percent position on floor plan
  y: number
}

export type FireZone = {
  id: string
  x: number
  y: number
  radius: number // percent
  temperature: number
  spread: "rising" | "stable" | "contained"
}

export type Room = {
  id: string
  label: string
  x: number
  y: number
  w: number
  h: number
}

export const sensors: Sensor[] = [
  { id: "temp", label: "Temperature", value: 342, unit: "°C", max: 600, status: "critical" },
  { id: "smoke", label: "Smoke Density", value: 78, unit: "%", max: 100, status: "critical" },
  { id: "co", label: "Carbon Monoxide", value: 410, unit: "ppm", max: 800, status: "warning" },
  { id: "o2", label: "Oxygen Level", value: 17.4, unit: "%", max: 21, status: "warning" },
  { id: "humidity", label: "Humidity", value: 22, unit: "%", max: 100, status: "nominal" },
  { id: "visibility", label: "Visibility", value: 3.1, unit: "m", max: 20, status: "warning" },
]

// Floor plan rooms (percent-based coordinates on a 100x100 grid)
export const rooms: Room[] = [
  { id: "lobby", label: "Lobby", x: 4, y: 60, w: 30, h: 34 },
  { id: "corridor", label: "Corridor", x: 34, y: 42, w: 44, h: 14 },
  { id: "officeA", label: "Office A", x: 34, y: 6, w: 22, h: 34 },
  { id: "officeB", label: "Office B", x: 58, y: 6, w: 20, h: 34 },
  { id: "storage", label: "Storage", x: 80, y: 6, w: 16, h: 34 },
  { id: "server", label: "Server Rm", x: 80, y: 58, w: 16, h: 36 },
  { id: "breakroom", label: "Break Rm", x: 4, y: 6, w: 28, h: 50 },
]

export const fireZones: FireZone[] = [
  { id: "f1", x: 88, y: 24, radius: 11, temperature: 520, spread: "rising" },
  { id: "f2", x: 68, y: 20, radius: 7, temperature: 310, spread: "stable" },
]

export const victims: Victim[] = [
  {
    id: "V-01",
    label: "Victim 01",
    zone: "Office A",
    confidence: 96,
    distance: 24,
    vitals: "still",
    triage: "critical",
    x: 45,
    y: 22,
  },
  {
    id: "V-02",
    label: "Victim 02",
    zone: "Break Room",
    confidence: 88,
    distance: 12,
    vitals: "moving",
    triage: "warning",
    x: 16,
    y: 28,
  },
  {
    id: "V-03",
    label: "Victim 03",
    zone: "Server Rm",
    confidence: 71,
    distance: 31,
    vitals: "unknown",
    triage: "warning",
    x: 88,
    y: 74,
  },
]

// Safest path waypoints (percent coords) from entry to primary victim
export const safePath: { x: number; y: number }[] = [
  { x: 8, y: 90 }, // responder entry
  { x: 20, y: 74 },
  { x: 40, y: 49 },
  { x: 45, y: 30 },
  { x: 45, y: 22 }, // reaches Victim 01
]

export const entryPoint = { x: 8, y: 90 }

export const pathSteps = [
  { instruction: "Enter through Lobby (south entrance)", zone: "Lobby", clear: true },
  { instruction: "Proceed north along corridor", zone: "Corridor", clear: true },
  { instruction: "Avoid Office B — active fire spread", zone: "Office B", clear: false },
  { instruction: "Enter Office A, reach Victim 01", zone: "Office A", clear: true },
]
