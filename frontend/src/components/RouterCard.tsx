import { Shield, Activity, Network, ArrowUpRight, ArrowDownRight, Globe } from "lucide-react"
import type { DeviceData } from "../hooks/useDeviceSocket"

const clsx = (...classes: (string | undefined | null | false)[]) => classes.filter(Boolean).join(" ")

interface RouterCardProps {
    data: DeviceData
    status: string
}

const getInterfaceIcon = (name: string) => {
    const lower = name.toLowerCase()
    if (lower.includes("wan") || lower.includes("internet")) return <Globe className="w-4 h-4 text-emerald-400" />
    if (lower.includes("lan") || lower.includes("bridge")) return <Network className="w-4 h-4 text-indigo-400" />
    return <Network className="w-4 h-4 text-slate-400" />
}

export const RouterCard = ({ data, status }: RouterCardProps) => {
    const isOnline = data.status === "online"

    const sortedPorts = [...(data.ports || [])].sort((a, b) => {
        // Put WAN first, then LAN, then alphabetical
        const aName = a.name.toLowerCase()
        const bName = b.name.toLowerCase()
        if (aName.includes("wan")) return -1
        if (bName.includes("wan")) return 1
        return a.name.localeCompare(b.name)
    })

    return (
        <div className="relative overflow-hidden rounded-xl border border-slate-800 bg-slate-950 p-6 shadow-2xl transition-all hover:border-slate-700">
            {/* Glow Effect */}
            <div className={clsx(
                "absolute -right-20 -top-20 h-48 w-48 rounded-full blur-[80px] opacity-20 pointer-events-none",
                isOnline ? "bg-cyan-500" : "bg-red-500"
            )} />

            {/* Header */}
            <div className="flex items-center justify-between mb-6 relative z-10">
                <div className="flex items-center gap-3">
                    <div className="p-2 bg-slate-900 rounded-lg border border-slate-800 shadow-inner">
                        <Shield className="w-5 h-5 text-cyan-400" />
                    </div>
                    <div>
                        <h3 className="font-semibold text-slate-100">{data.device_id}</h3>
                        <p className="text-xs text-slate-400 font-mono">{data.ip}</p>
                    </div>
                </div>
                <div className={clsx(
                    "px-3 py-1 rounded-full text-[10px] font-bold tracking-wider uppercase border flex items-center gap-1.5 shadow-sm",
                    isOnline ? "bg-emerald-950/40 border-emerald-900 text-emerald-400" : "bg-red-950/40 border-red-900 text-red-400"
                )}>
                    <div className={clsx("w-1.5 h-1.5 rounded-full animate-pulse", isOnline ? "bg-emerald-400" : "bg-red-400")} />
                    {data.status}
                </div>
            </div>

            {/* System Metrics */}
            <div className="space-y-4 relative z-10 mb-4">
                {data.cpu_usage !== null && data.cpu_usage !== undefined && (
                    <div className="bg-slate-900/50 rounded-lg p-3 border border-slate-800/50">
                        <div className="flex justify-between items-center mb-1.5">
                            <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider flex items-center gap-1.5">
                                <Activity className="w-3 h-3 text-cyan-500" />
                                CPU USAGE
                            </span>
                            <span className="text-xs font-mono text-cyan-400">{data.cpu_usage.toFixed(1)}%</span>
                        </div>
                        <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
                            <div
                                className="h-full bg-cyan-500 shadow-[0_0_10px_rgba(6,182,212,0.5)] transition-all duration-500 ease-out"
                                style={{ width: `${Math.min(100, Math.max(0, data.cpu_usage))}%` }}
                            />
                        </div>
                    </div>
                )}
                {data.memory_usage !== null && data.memory_usage !== undefined && (
                    <div className="bg-slate-900/50 rounded-lg p-3 border border-slate-800/50">
                        <div className="flex justify-between items-center mb-1.5">
                            <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider flex items-center gap-1.5">
                                <Activity className="w-3 h-3 text-fuchsia-500" />
                                MEMORY
                            </span>
                            <span className="text-xs font-mono text-fuchsia-400">{data.memory_usage.toFixed(1)}%</span>
                        </div>
                        <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
                            <div
                                className="h-full bg-fuchsia-500 shadow-[0_0_10px_rgba(217,70,239,0.5)] transition-all duration-500 ease-out"
                                style={{ width: `${Math.min(100, Math.max(0, data.memory_usage))}%` }}
                            />
                        </div>
                    </div>
                )}
            </div>

            {/* Interface List */}
            {data.ports && data.ports.length > 0 && (
                <div className="mb-6 relative z-10">
                    <div className="flex items-center gap-2 mb-3 text-slate-400 border-b border-slate-800/50 pb-2">
                        <Activity className="w-4 h-4" />
                        <span className="text-[10px] font-bold uppercase tracking-widest text-slate-500">Logical Interfaces</span>
                    </div>

                    <div className="space-y-1.5 max-h-[220px] overflow-y-auto pr-2 custom-scrollbar">
                        {sortedPorts.map(port => {
                            const isUp = port.status === "up"
                            return (
                                <div key={port.id} className="flex items-center justify-between p-2.5 rounded-lg bg-slate-900/50 border border-slate-800/50 hover:bg-slate-800/50 transition-colors group">
                                    <div className="flex items-center gap-3">
                                        <div className="p-1.5 rounded-md bg-slate-950 border border-slate-800 shadow-sm">
                                            {getInterfaceIcon(port.name)}
                                        </div>
                                        <div>
                                            <div className="text-sm font-semibold text-slate-200 group-hover:text-white transition-colors">{port.name}</div>
                                            <div className="text-[9px] text-slate-500 font-mono uppercase tracking-tighter">ID: {port.id.replace("port-", "")}</div>
                                        </div>
                                    </div>

                                    <div className="flex items-center gap-3 text-right">
                                        <div className="flex flex-col items-end">
                                            <span className={clsx(
                                                "text-xs font-bold tracking-tight",
                                                isUp ? "text-emerald-400" : "text-slate-600"
                                            )}>
                                                {isUp ? "UP" : "DOWN"}
                                            </span>
                                            <span className="text-[10px] text-slate-500 font-mono">
                                                {port.speed}
                                            </span>
                                        </div>
                                        {/* Activity Indicators (Mocked for now, but UI structure is there) */}
                                        <div className="flex flex-col gap-0.5 opacity-50">
                                            <ArrowUpRight className={clsx("w-3 h-3", isUp ? "text-emerald-500" : "text-slate-700")} />
                                            <ArrowDownRight className={clsx("w-3 h-3", isUp ? "text-rose-500" : "text-slate-700")} />
                                        </div>
                                    </div>
                                </div>
                            )
                        })}
                    </div>
                </div>
            )}

            <div className="mt-4 pt-4 border-t border-slate-800/50 text-[10px] text-slate-600 font-mono flex justify-between items-center relative z-10">
                <span>GATEWAY / FIREWALL</span>
                <span>WS: {status}</span>
            </div>

            {/* Custom Scrollbar CSS for this component */}
            <style dangerouslySetInnerHTML={{
                __html: `
                .custom-scrollbar::-webkit-scrollbar {
                    width: 4px;
                }
                .custom-scrollbar::-webkit-scrollbar-track {
                    background: transparent;
                }
                .custom-scrollbar::-webkit-scrollbar-thumb {
                    background-color: #334155;
                    border-radius: 4px;
                }
            `}} />
        </div>
    )
}
