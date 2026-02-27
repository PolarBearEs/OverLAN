import { useState } from "react"
import { Activity, Cpu, Server, Network, Zap, X } from "lucide-react"

import type { DeviceData, PortData } from "../hooks/useDeviceSocket"

// Simplified CN utility for now
const clsx = (...classes: (string | undefined | null | false)[]) => classes.filter(Boolean).join(" ")

interface DeviceCardProps {
    data: DeviceData
    status: string
}

const getPortColor = (speed: string, status: "up" | "down") => {
    if (status === "down") return "bg-slate-800 border-slate-700 text-slate-600"
    if (speed.includes("10G")) return "bg-blue-500 border-blue-400 text-white shadow-[0_0_10px_rgba(59,130,246,0.5)]"
    if (speed.includes("2.5G")) return "bg-emerald-500 border-emerald-400 text-white shadow-[0_0_10px_rgba(16,185,129,0.5)]"
    if (speed.includes("1G")) return "bg-cyan-500 border-cyan-400 text-white"
    return "bg-slate-600 border-slate-500 text-white" // Default up
}

const PortIcon = ({
    port,
    type,
    isSelected,
    onSelect
}: {
    port: PortData,
    type: "rj45" | "sfp",
    isSelected: boolean,
    onSelect: () => void
}) => {
    const colorClass = getPortColor(port.speed, port.status)
    const isUp = port.status === "up"
    const hasPoE = port.poe && port.poe.power > 0

    return (
        <button
            onClick={(e) => {
                e.stopPropagation();
                onSelect();
            }}
            className="flex flex-col items-center gap-1 group relative outline-none"
        >
            {/* Port Shape */}
            <div
                className={clsx(
                    "relative flex items-center justify-center border transition-all duration-300",
                    type === "rj45" ? "w-8 h-8 rounded-sm" : "w-8 h-10 rounded-sm", // SFP+ taller
                    colorClass,
                    isUp && "border-opacity-50",
                    isSelected && "ring-2 ring-indigo-500 ring-offset-2 ring-offset-slate-950 scale-110 z-10 shadow-[0_0_20px_rgba(99,102,241,0.6)]"
                )}
            >
                {/* LED Indicator (Top Left) */}
                <div className={clsx(
                    "absolute top-0.5 left-1 w-1 h-1 rounded-full",
                    isUp ? "bg-white animate-pulse" : "bg-transparent"
                )} />

                {/* Port Number / Identifier */}
                <span className={clsx(
                    "font-mono font-bold select-none truncate px-0.5 max-w-full text-center tracking-tighter",
                    type === "rj45" ? "text-[10px]" : "text-[8px]"
                )}>
                    {port.id.replace("port-", "").length > 4
                        ? port.id.replace("port-", "").substring(0, 4)
                        : port.id.replace("port-", "")}
                </span>

                {/* PoE Indicator */}
                {hasPoE && (
                    <div className="absolute top-0.5 right-0.5 flex items-center text-yellow-300">
                        {port.poe?.poe_type?.includes("AT") && <span className="text-[8px] font-black leading-none">+</span>}
                        {port.poe?.poe_type?.includes("BT") && <span className="text-[8px] font-black leading-none">++</span>}
                        <Zap className="w-2.5 h-2.5 fill-yellow-300" />
                    </div>
                )}

                {/* Metal Shield Effect for SFP */}
                {type === "sfp" && (
                    <div className="absolute bottom-0 w-full h-1/3 bg-white/10" />
                )}
            </div>

            {/* Speed Label (Only if UP) */}
            <div className={clsx(
                "text-[9px] font-mono font-bold transition-opacity",
                isUp ? "opacity-100" : "opacity-0"
            )}>
                {port.speed}
            </div>
        </button>
    )
}

export const DeviceCard = ({ data, status }: DeviceCardProps) => {
    const [selectedPortId, setSelectedPortId] = useState<string | null>(null)
    const isOnline = data.status === "online"
    const totalPoE = data.ports?.reduce((acc, port) => acc + (port.poe?.power || 0), 0) || 0;

    const sortedPorts = [...(data.ports || [])].sort((a, b) => {
        const idA = parseInt(a.id.replace("port-", ""))
        const idB = parseInt(b.id.replace("port-", ""))
        return idA - idB
    })

    const selectedPort = data.ports?.find(p => p.id === selectedPortId)

    const rj45Ports = sortedPorts.filter(p => p.type === "rj45")
    const sfpPorts = sortedPorts.filter(p => p.type === "sfp" || p.type === "fiber")

    return (
        <div className="relative overflow-visible rounded-xl border border-slate-800 bg-slate-950 p-6 shadow-2xl transition-all hover:border-slate-700">
            {/* Glow Effect */}
            <div className={clsx(
                "absolute -right-10 -top-10 h-32 w-32 rounded-full blur-[60px] opacity-20",
                isOnline ? "bg-emerald-500" : "bg-red-500"
            )} />

            {/* Header */}
            <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                    <div className="p-2 bg-slate-900 rounded-lg border border-slate-800">
                        {data.brand === "hasivo" ? <Network className="w-5 h-5 text-indigo-400" /> : <Server className="w-5 h-5 text-indigo-400" />}
                    </div>
                    <div>
                        <h3 className="font-semibold text-slate-100">{data.device_id}</h3>
                        <p className="text-xs text-slate-400 font-mono">{data.ip}</p>
                    </div>
                </div>
                <div className={clsx(
                    "px-2 py-1 rounded-full text-xs font-medium border flex items-center gap-1",
                    isOnline ? "bg-emerald-950/30 border-emerald-900 text-emerald-400" : "bg-red-950/30 border-red-900 text-red-400"
                )}>
                    <div className={clsx("w-1.5 h-1.5 rounded-full animate-pulse", isOnline ? "bg-emerald-400" : "bg-red-400")} />
                    {data.status.toUpperCase()}
                </div>
            </div>

            {/* Visual Port Layout */}
            {data.ports && data.ports.length > 0 && (
                <div className="mb-6">
                    <div className="flex items-center justify-between mb-3 text-slate-400">
                        <div className="flex items-center gap-2">
                            <Activity className="w-4 h-4" />
                            <span className="text-xs font-medium uppercase tracking-wider">Interface</span>
                        </div>
                    </div>

                    <div className="p-3 sm:p-4 rounded-lg bg-slate-900/80 border border-slate-800 overflow-x-auto scrollbar-hide overflow-y-hidden">
                        <div className="flex items-center justify-center w-fit mx-auto px-2 gap-4">
                            {/* RJ45 Group */}
                            {rj45Ports.length > 0 && (
                                <div className="flex justify-center gap-2">
                                    {rj45Ports.map(port => (
                                        <PortIcon
                                            key={port.id}
                                            port={port}
                                            type="rj45"
                                            isSelected={selectedPortId === port.id}
                                            onSelect={() => setSelectedPortId(selectedPortId === port.id ? null : port.id)}
                                        />
                                    ))}
                                </div>
                            )}

                            {/* Filler/Divider to push groups apart */}
                            {sfpPorts.length > 0 && rj45Ports.length > 0 && (
                                <div className="flex flex-col justify-center mx-2">
                                    <div className="w-px h-10 bg-slate-700/50 flex-shrink-0" />
                                </div>
                            )}

                            {/* SFP+ Group */}
                            {sfpPorts.length > 0 && (
                                <div className="flex justify-center gap-2">
                                    {sfpPorts.map(port => (
                                        <PortIcon
                                            key={port.id}
                                            port={port}
                                            type="sfp"
                                            isSelected={selectedPortId === port.id}
                                            onSelect={() => setSelectedPortId(selectedPortId === port.id ? null : port.id)}
                                        />
                                    ))}
                                </div>
                            )}
                        </div>
                    </div>

                    {/* Port Detail Panel (Mobile Friendly) */}
                    {selectedPort && (
                        <div className="mt-4 p-4 rounded-lg bg-slate-900 border border-slate-700 animate-in fade-in slide-in-from-top-2 duration-300">
                            <div className="flex justify-between items-start mb-2">
                                <div>
                                    <h4 className="font-bold text-slate-100">{selectedPort.name}</h4>
                                    <div className="text-[10px] text-slate-400 font-mono mt-1 uppercase tracking-tight">
                                        Status: <span className={selectedPort.status === 'up' ? "text-emerald-400" : "text-slate-500"}>{selectedPort.status.toUpperCase()}</span>
                                        {selectedPort.status === 'up' && <span className="mx-2 font-black">•</span>}
                                        {selectedPort.status === 'up' && `Speed: ${selectedPort.speed}`}
                                    </div>
                                </div>
                                <button
                                    onClick={() => setSelectedPortId(null)}
                                    className="p-1 hover:bg-slate-800 rounded-full transition-colors"
                                >
                                    <X className="w-4 h-4 text-slate-500 hover:text-slate-300" />
                                </button>
                            </div>

                            {selectedPort.poe && (
                                <div className="grid grid-cols-2 gap-4 mt-3 pt-3 border-t border-slate-800">
                                    <div className="flex items-center gap-2">
                                        <Zap className="w-4 h-4 text-yellow-500" />
                                        <div>
                                            <div className="text-[9px] text-slate-500 uppercase font-black tracking-tighter">Power Consumption</div>
                                            <div className="text-sm font-mono text-slate-100">{selectedPort.poe.power}W <span className="text-[10px] text-slate-500 font-normal ml-1">({selectedPort.poe.poe_type})</span></div>
                                        </div>
                                    </div>
                                    <div className="flex items-center gap-2">
                                        <Activity className="w-4 h-4 text-indigo-400" />
                                        <div>
                                            <div className="text-[9px] text-slate-500 uppercase font-black tracking-tighter">V / A Metrics</div>
                                            <div className="text-sm font-mono text-slate-100">{selectedPort.poe.voltage}V <span className="text-[10px] text-slate-500 font-normal mx-1">/</span> {selectedPort.poe.current}mA</div>
                                        </div>
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                </div>
            )}

            {/* Metrics */}
            <div className="space-y-4">
                {data.cpu_usage !== null && (
                    <div className="p-3 rounded-lg bg-slate-900/50 border border-slate-800/50">
                        <div className="flex items-center justify-between mb-2">
                            <div className="flex items-center gap-2 text-slate-400">
                                <Cpu className="w-4 h-4" />
                                <span className="text-xs font-medium uppercase tracking-wider">CPU</span>
                            </div>
                            <span className="text-sm font-bold text-slate-100">{data.cpu_usage}%</span>
                        </div>
                        <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
                            <div
                                className="h-full bg-indigo-500 transition-all duration-1000 ease-out"
                                style={{ width: `${data.cpu_usage}%` }}
                            />
                        </div>
                    </div>
                )}

                {data.poe_max && (
                    <div className="p-3 rounded-lg bg-slate-900/50 border border-slate-800/50">
                        <div className="flex items-center justify-between mb-2">
                            <div className="flex items-center gap-2 text-slate-400">
                                <Zap className="w-4 h-4 text-yellow-500" />
                                <span className="text-xs font-medium uppercase tracking-wider">PoE Delivery</span>
                            </div>
                            <div className="flex items-baseline gap-1">
                                <span className="text-sm font-bold text-slate-100">{totalPoE.toFixed(1)}W</span>
                                <span className="text-[10px] text-slate-500 font-medium">/ {data.poe_max}W</span>
                            </div>
                        </div>
                        <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
                            <div
                                className="h-full bg-yellow-500 transition-all duration-1000 ease-out shadow-[0_0_8px_rgba(234,179,8,0.4)]"
                                style={{ width: `${Math.min(100, (totalPoE / data.poe_max) * 100)}%` }}
                            />
                        </div>
                    </div>
                )}
            </div>

            <div className="mt-4 text-[10px] text-slate-600 font-mono text-center">
                SOCKET STATUS: {status}
            </div>
        </div>
    )
}
