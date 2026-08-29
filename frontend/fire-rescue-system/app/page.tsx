import { DashboardHeader } from "@/components/dashboard-header"
import { FloorPlan } from "@/components/floor-plan"
import { PathGuidance } from "@/components/path-guidance"
import { ScanFeed } from "@/components/scan-feed"
import { SensorPanel } from "@/components/sensor-panel"
import { VictimList } from "@/components/victim-list"

export default function Page() {
  return (
    <div className="flex min-h-svh flex-col">
      <DashboardHeader />

      <main className="mx-auto grid w-full max-w-[1600px] flex-1 grid-cols-1 gap-4 p-4 lg:grid-cols-12 lg:p-6">
        {/* primary: floor plan */}
        <div className="lg:col-span-7 xl:col-span-8">
          <FloorPlan />
        </div>

        {/* side rail */}
        <div className="flex flex-col gap-4 lg:col-span-5 xl:col-span-4">
          <ScanFeed />
          <PathGuidance />
        </div>

        {/* bottom row */}
        <div className="lg:col-span-7 xl:col-span-8">
          <SensorPanel />
        </div>
        <div className="lg:col-span-5 xl:col-span-4">
          <VictimList />
        </div>
      </main>

      <footer className="border-t border-border px-4 py-3 sm:px-6">
        <p className="font-mono text-xs text-muted-foreground">
          PYRO Response System · Template with simulated data — connect your sensors and detection model in{" "}
          <span className="text-foreground">lib/scan-data.ts</span>
        </p>
      </footer>
    </div>
  )
}
