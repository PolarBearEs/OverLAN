import { useDeviceSocket } from "./hooks/useDeviceSocket"
import { DeviceCard } from "./components/DeviceCard"
import { RouterCard } from "./components/RouterCard"
import { Activity } from "lucide-react"

function App() {
  const { deviceList, connectionStatus } = useDeviceSocket()

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans selection:bg-indigo-500/30 overflow-x-hidden">
      <nav className="border-b border-slate-800 bg-slate-950/50 backdrop-blur-xl sticky top-0 z-50 w-full">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center shadow-lg shadow-indigo-500/20">
              <Activity className="w-5 h-5 text-white" />
            </div>
            <span className="font-bold text-lg tracking-tight">OVERLAN</span>
          </div>
          <div className="flex items-center gap-4">
            <div className="text-xs font-mono text-slate-500">
              v0.1.0-alpha
            </div>
          </div>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8 sm:py-12 w-full">
        <div className="columns-1 md:columns-2 lg:columns-3 gap-6 space-y-6">
          {deviceList.map((device) => (
            <div key={device.device_id} className="break-inside-avoid">
              {device.type === "router" || device.brand === "opnsense" ? (
                <RouterCard data={device} status={connectionStatus} />
              ) : (
                <DeviceCard data={device} status={connectionStatus} />
              )}
            </div>
          ))}

          {deviceList.length === 0 && (
            <div className="break-inside-avoid text-center py-20 text-slate-500">
              {connectionStatus === "Open" ? "No devices found." : "Connecting to OVERLAN core..."}
            </div>
          )}

          {/* Placeholder for future devices visual */}
          <div className="break-inside-avoid rounded-xl border border-slate-800 border-dashed bg-slate-900/20 p-6 flex flex-col items-center justify-center text-slate-500 h-[240px] opacity-50 hover:opacity-100 transition-opacity">
            <span className="text-sm">Scan for new devices...</span>
          </div>
        </div>
      </main>
    </div>
  )
}

export default App
