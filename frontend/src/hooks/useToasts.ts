import { useCallback, useState } from 'react'

export type ToastTone = 'info' | 'success' | 'warning' | 'danger'

export interface Toast {
  id: string
  tone: ToastTone
  title: string
  description?: string
}

let toastIdCounter = 0

/** Manages a small queue of auto-dismissing toast notifications. */
export function useToasts(autoDismissMs = 4500) {
  const [toasts, setToasts] = useState<Toast[]>([])

  const dismiss = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id))
  }, [])

  const push = useCallback(
    (toast: Omit<Toast, 'id'>) => {
      toastIdCounter += 1
      const id = `toast-${toastIdCounter}`
      setToasts((prev) => [...prev, { ...toast, id }])
      setTimeout(() => dismiss(id), autoDismissMs)
    },
    [autoDismissMs, dismiss],
  )

  return { toasts, push, dismiss }
}
