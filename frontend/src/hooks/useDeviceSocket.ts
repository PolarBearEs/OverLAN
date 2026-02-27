import { useState, useEffect } from "react"
import useWebSocket, { ReadyState } from "react-use-websocket"

const BACKEND_HOST = import.meta.env.VITE_BACKEND_URL || `${window.location.hostname}:10000`
const SOCKET_URL = `ws://${BACKEND_HOST}/api/v1/ws`

export interface PoeStats {
    power: number
    voltage: number
    current: number
    poe_type?: string | null
    poe_class?: string | null
}

export interface PortData {
    id: string
    name: string
    status: "up" | "down"
    speed: string
    type?: "rj45" | "sfp" | "fiber" // Optional for backward compat, defaults to rj45 logic
    in?: number
    out?: number
    poe?: PoeStats | null
}

export interface DeviceData {
    device_id: string
    ip: string
    brand: string
    type: string
    cpu_usage: number | null
    memory_usage?: number | null
    poe_max: number | null
    status: "online" | "offline" | "error"
    ports: PortData[]
}

export const useDeviceSocket = () => {
    const [deviceList, setDeviceList] = useState<DeviceData[]>([])

    const { lastJsonMessage, readyState } = useWebSocket(SOCKET_URL, {
        shouldReconnect: () => true,
        reconnectInterval: 3000,
    })

    useEffect(() => {
        if (lastJsonMessage) {
            // Ensure we handle both single object (legacy) and array
            const data = Array.isArray(lastJsonMessage) ? lastJsonMessage : [lastJsonMessage]
            // eslint-disable-next-line react-hooks/set-state-in-effect
            setDeviceList(data as DeviceData[])
        }
    }, [lastJsonMessage])

    const connectionStatus = {
        [ReadyState.CONNECTING]: "Connecting",
        [ReadyState.OPEN]: "Open",
        [ReadyState.CLOSING]: "Closing",
        [ReadyState.CLOSED]: "Closed",
        [ReadyState.UNINSTANTIATED]: "Uninstantiated",
    }[readyState]

    return {
        deviceList,
        connectionStatus,
        readyState,
    }
}
