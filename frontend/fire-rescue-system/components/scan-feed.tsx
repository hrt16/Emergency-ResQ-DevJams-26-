import Image from "next/image"

export function ScanFeed() {
  return (
    <section
      aria-label="Live thermal feed"
      className="flex flex-col overflow-hidden rounded-lg border border-border bg-card"
    >
      <div className="flex items-center justify-between border-b border-border px-4 py-3">
        <div>
          <h2 className="text-sm font-semibold">Thermal Feed</h2>
          <p className="font-mono text-xs text-muted-foreground">CAM-04 · IR overlay</p>
        </div>
        <span className="flex items-center gap-1.5 font-mono text-xs text-destructive">
          <span className="size-2 animate-pulse rounded-full bg-destructive" />
          REC
        </span>
      </div>

      <div className="relative aspect-video w-full">
        <Image
          src="/thermal-scan.png"
          alt="Thermal infrared view of a smoke-filled hallway with fire heat signatures"
          fill
          sizes="(max-width: 1024px) 100vw, 33vw"
          className="object-cover"
        />
        {/* HUD overlay */}
        <div className="pointer-events-none absolute inset-0">
          <div className="absolute left-3 top-3 rounded bg-background/70 px-2 py-1 font-mono text-[10px] text-safe">
            THERMAL · 342°C PEAK
          </div>
          <div className="absolute bottom-3 right-3 rounded bg-background/70 px-2 py-1 font-mono text-[10px] text-foreground">
            30 FPS · 1080p
          </div>
          {/* corner brackets */}
          <span className="absolute left-2 top-2 size-4 border-l-2 border-t-2 border-primary/70" />
          <span className="absolute right-2 top-2 size-4 border-r-2 border-t-2 border-primary/70" />
          <span className="absolute bottom-2 left-2 size-4 border-b-2 border-l-2 border-primary/70" />
          <span className="absolute bottom-2 right-2 size-4 border-b-2 border-r-2 border-primary/70" />
        </div>
      </div>
    </section>
  )
}
