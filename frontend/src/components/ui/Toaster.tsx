import { AlertTriangle, CheckCircle2, Info, X, XCircle } from 'lucide-react'
import type { Toast, ToastTone } from '@/hooks/useToasts'
import { cn } from '@/lib/utils'

const toneConfig: Record<ToastTone, { icon: typeof Info; classes: string }> = {
  info: { icon: Info, classes: 'border-cyan-dim text-cyan' },
  success: { icon: CheckCircle2, classes: 'border-emerald-dim text-emerald' },
  warning: { icon: AlertTriangle, classes: 'border-amber-dim text-amber' },
  danger: { icon: XCircle, classes: 'border-red-dim text-red' },
}

interface ToasterProps {
  toasts: Toast[]
  onDismiss: (id: string) => void
}

export function Toaster({ toasts, onDismiss }: ToasterProps) {
  return (
    <div className="pointer-events-none fixed bottom-4 right-4 z-50 flex w-80 flex-col gap-2">
      {toasts.map((toast) => {
        const { icon: Icon, classes } = toneConfig[toast.tone]
        return (
          <div
            key={toast.id}
            className={cn(
              'animate-toast-in pointer-events-auto flex items-start gap-2.5 rounded-lg border bg-panel-raised p-3 shadow-panel',
              classes,
            )}
          >
            <Icon size={16} className="mt-0.5 shrink-0" />
            <div className="min-w-0 flex-1">
              <p className="font-sans text-sm font-medium text-text-primary">{toast.title}</p>
              {toast.description && (
                <p className="mt-0.5 font-mono text-2xs text-text-muted">{toast.description}</p>
              )}
            </div>
            <button
              type="button"
              onClick={() => onDismiss(toast.id)}
              className="shrink-0 text-text-muted hover:text-text-primary"
              aria-label="Dismiss notification"
            >
              <X size={14} />
            </button>
          </div>
        )
      })}
    </div>
  )
}
