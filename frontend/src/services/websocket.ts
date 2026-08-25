/**
 * A small resilient WebSocket wrapper: connects, auto-reconnects with
 * exponential backoff on drop/error, and exposes simple callback hooks.
 * Framework-agnostic so it can be driven from a React hook via refs.
 */

import { config } from './config'

export interface ReconnectingSocketOptions {
  url: string
  onOpen?: () => void
  onClose?: () => void
  onMessage: (raw: string) => void
  onError?: (event: Event) => void
}

export class ReconnectingSocket {
  private ws: WebSocket | null = null
  private attempt = 0
  private closedByUser = false
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null
  private readonly options: ReconnectingSocketOptions

  constructor(options: ReconnectingSocketOptions) {
    this.options = options
  }

  connect(): void {
    this.closedByUser = false
    this.open()
  }

  private open(): void {
    try {
      this.ws = new WebSocket(this.options.url)
    } catch {
      this.scheduleReconnect()
      return
    }

    this.ws.onopen = () => {
      this.attempt = 0
      this.options.onOpen?.()
    }

    this.ws.onmessage = (event: MessageEvent<string>) => {
      this.options.onMessage(event.data)
    }

    this.ws.onerror = (event) => {
      this.options.onError?.(event)
    }

    this.ws.onclose = () => {
      this.options.onClose?.()
      if (!this.closedByUser) {
        this.scheduleReconnect()
      }
    }
  }

  private scheduleReconnect(): void {
    if (this.reconnectTimer) return
    const delay = Math.min(
      config.reconnectBaseDelayMs * 2 ** this.attempt,
      config.reconnectMaxDelayMs,
    )
    this.attempt += 1
    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null
      if (!this.closedByUser) this.open()
    }, delay)
  }

  close(): void {
    this.closedByUser = true
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer)
      this.reconnectTimer = null
    }
    this.ws?.close()
    this.ws = null
  }
}
