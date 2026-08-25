# Edge AI Safety Dashboard (Frontend)

A real-time, three-column monitoring console for the Edge AI Safety backend —
built with React, TypeScript, Vite, and Tailwind CSS. It connects live to the
backend's WebSocket streams and displays Arduino sensor data, mobile AI
detections, and every LLM reasoning cycle as they happen, with no page
refresh and no mock data.

---

## Design

This is an instrument panel, not a marketing page — every choice is in
service of reading live data quickly and correctly.

- **Palette**: a near-black industrial base (`#0A0D12` / `#10141B` panels)
  with four *semantic* accents tied to real system states rather than
  decoration — cyan for sensor/Arduino data, emerald for mobile/human data,
  violet for LLM reasoning, amber/red for warning/critical.
- **Type**: IBM Plex Mono for all data and console content (JSON, logs,
  metrics), IBM Plex Sans for labels and chrome — a technical-console
  pairing rather than a single default sans everywhere.
- **Signature element**: the **pipeline flow strip** under the header — five
  live nodes (Arduino/Mobile → Fusion → RAG → LLM → Decision) that pulse in
  real time as actual events move through the backend's architecture. It's
  functional, not decorative: it's the literal shape of the system you're
  monitoring.

## Prerequisites

- Node.js 18+
- The backend running and reachable (see `backend/README.md`). This
  dashboard requires the backend's `/ws/dashboard` broadcast endpoint,
  added alongside `/ws/mobile` — make sure you're running the updated
  backend that includes `backend/realtime/broadcaster.py`.

## Setup

```bash
cd frontend
npm install
cp .env.example .env
# Edit .env if your backend isn't on http://localhost:8000
npm run dev
```

Open the printed local URL (typically `http://localhost:5173`).

## How it connects

The dashboard opens a single WebSocket to `${VITE_API_BASE_URL}/ws/dashboard`
and reduces the incoming event stream into three independent panels:

| Event type        | Drives                                  |
|--------------------|------------------------------------------|
| `arduino_status`   | Arduino connection pill, header status   |
| `arduino_event`    | Column 1: parsed values, raw JSON, live log |
| `mobile_status`    | Mobile connection pill, active client count |
| `mobile_event`     | Column 2: parsed values, raw JSON, live log |
| `llm_event`        | Column 3: prompt, context, response, decision badges, timing, confidence |

If the socket drops, it reconnects automatically with exponential backoff,
and a toast notification reports the disconnect/reconnect.

## Project Structure

```
src/
├── components/
│   ├── ui/            # Card, Badge, ScrollArea, JsonViewer, Toaster
│   ├── panels/         # ArduinoPanel, MobilePanel, LLMPanel (the 3 columns)
│   ├── Header.tsx, Footer.tsx, PipelineFlow.tsx
│   ├── StatusPill.tsx, StatTile.tsx, MetricCard.tsx, DecisionBadge.tsx, LiveLog.tsx
├── hooks/              # useDashboardStream, useClock, useToasts
├── services/           # config.ts (env), websocket.ts (reconnecting client)
├── types/              # dashboard.ts — mirrors backend event payloads exactly
├── lib/                # utils.ts (cn), formatters.ts
├── App.tsx, main.tsx
```

## Build

```bash
npm run build   # type-checks with tsc -b, then builds to dist/
npm run preview # preview the production build locally
```

## Notes

- No mock data anywhere — every value on screen comes from a live backend
  event. Empty states show "Waiting for..." until the first real packet
  arrives.
- The JSON viewer is a small hand-rolled highlighter (keys/strings/numbers/
  booleans colored) rather than a heavy syntax-highlighting dependency,
  since payloads here are small and update frequently.
- Live logs pin to the newest entry unless you've scrolled down to read
  history, in which case your scroll position is preserved.
