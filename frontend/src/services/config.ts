/**
 * Backend connection configuration, driven by Vite env vars so the same
 * build can point at different backend deployments without code changes.
 * See `.env.example` for the variables consumed here.
 */

const rawHttpBase = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://localhost:8000'
const httpBase = rawHttpBase.replace(/\/+$/, '')

const wsBase = httpBase.replace(/^http/, 'ws')

export const config = {
  httpBaseUrl: httpBase,
  wsBaseUrl: wsBase,
  dashboardWsUrl: `${wsBase}/ws/dashboard`,
  healthUrl: `${httpBase}/health`,
  incidentsUrl: `${httpBase}/incidents`,
  /** Max entries retained per live log before older entries are dropped. */
  maxLogEntries: 200,
  /** Base delay for WebSocket reconnect backoff, in ms. */
  reconnectBaseDelayMs: 1000,
  reconnectMaxDelayMs: 15000,
}
