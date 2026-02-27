import asyncio
import json
import logging
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from drivers.hasivo import HasivoDriver
from drivers.onti import OntiDriver
from drivers.opnsense import OpnsenseDriver
from drivers.tplink import TplinkDriver
from services.inventory import inventory

router = APIRouter()
logger = logging.getLogger("uvicorn")

# Drivers cache: ip -> driver instance
drivers: dict[str, Any] = {}

async def get_device_data(device_config) -> dict[str, Any]:
    brand = device_config.brand.lower()
    
    driver = drivers.get(device_config.ip)
    
    # Generic Driver Factory (Simple version)
    if not driver:
        if brand == "hasivo":
            driver = HasivoDriver(device_config.ip, device_config.auth.model_dump())
        elif brand == "tplink":
            driver = TplinkDriver(device_config.ip, device_config.auth.model_dump())
        elif brand == "onti":
            driver = OntiDriver(device_config.ip, device_config.auth.model_dump())
        elif brand == "opnsense":
            driver = OpnsenseDriver(device_config.ip, device_config.auth.model_dump())
            
        if driver:
            drivers[device_config.ip] = driver
            await driver.connect()

    if driver:
        # Generic get_ports
        ports_obj = await driver.get_ports()
        # Serialize Pydantic objects to dicts
        ports_data = [p.model_dump() for p in ports_obj]
        
        # Metadata based on brand
        poe_max = 60 if brand == "hasivo" else None
        
        return {
            "device_id": device_config.name,
            "ip": device_config.ip,
            "status": "online" if ports_data else "offline",
            "cpu_usage": getattr(driver, "cpu_usage", None) if hasattr(driver, "cpu_usage") else None,
            "memory_usage": getattr(driver, "memory_usage", None) if hasattr(driver, "memory_usage") else None,
            "poe_max": poe_max,
            "type": "router" if brand == "opnsense" else "switch",
            "brand": brand,
            "ports": ports_data
        }
    
    return {
        "device_id": device_config.name,
        "ip": device_config.ip,
        "status": "unknown",
        "cpu_usage": 0,
        "type": "unknown",
        "brand": "generic",
        "ports": []
    }

# Global cache for "Last Known Good" state to enable instant dashboard loads
global_device_cache: dict[str, Any] = {}

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await websocket.accept()
    
    # Send immediate cached state if available for instant load
    if global_device_cache:
        await websocket.send_text(json.dumps(list(global_device_cache.values())))
        
    last_sent_hash = None
    try:
        while True:
            # Parallel poll all devices
            devices = inventory.get_devices()
            
            async def get_with_timeout(device):
                try:
                    return await asyncio.wait_for(get_device_data(device), timeout=8.0)
                except Exception as e:
                    logger.error(f"Failed to poll device {device.ip}: {e}")
                    # Return last known state from cache if available
                    return global_device_cache.get(device.ip, {
                        "device_id": device.name,
                        "ip": device.ip,
                        "status": "offline",
                        "ports": [],
                        "brand": device.brand.lower(),
                        "type": "switch"
                    })

            tasks = [get_with_timeout(device) for device in devices]
            results = await asyncio.gather(*tasks)
            
            # Update global cache
            for data in results:
                global_device_cache[data["ip"]] = data
            
            payload = results
            current_hash = hash(json.dumps(payload, sort_keys=True))
            
            # Delta Sensing: Only send if data changed
            if current_hash != last_sent_hash:
                await websocket.send_text(json.dumps(payload))
                last_sent_hash = current_hash
            
            await asyncio.sleep(5)
    except WebSocketDisconnect:
        logger.info("Client disconnected")
    except Exception as e:
        logger.error(f"WebSocket Error: {e}")
        await asyncio.sleep(2)
