import base64
import logging
from typing import Any

import httpx

from .base import BaseSwitchDriver, Port

logger = logging.getLogger("uvicorn")

class OpnsenseDriver(BaseSwitchDriver):
    def __init__(self, ip: str, auth: dict[str, Any]):
        super().__init__(ip, auth)
        self.api_key = auth.get("api_key", "")
        self.api_secret = auth.get("api_secret", "")
        self.base_url = f"https://{self.ip}/api"
        
        # OPNsense Basic Auth with API Key and Secret
        auth_string = f"{self.api_key}:{self.api_secret}"
        self.b64_auth = base64.b64encode(auth_string.encode()).decode()
        self.headers = {
            "Authorization": f"Basic {self.b64_auth}",
            "Content-Type": "application/json"
        }
        
        self.client = httpx.AsyncClient(verify=False, timeout=5.0)
        self.cpu_usage = None
        self.memory_usage = None

    async def connect(self) -> bool:
        # Just check if we can hit the interface info endpoint
        try:
            r = await self.client.post(
                f"{self.base_url}/interfaces/overview/interfacesInfo",
                headers=self.headers,
                json={}
            )
            return r.status_code == 200
        except Exception as e:
            logger.error(f"OPNsense {self.ip} connection failed: {e}")
            return False

    async def get_ports(self) -> list[Port]:
        try:
            r = await self.client.post(
                f"{self.base_url}/interfaces/overview/interfacesInfo",
                headers=self.headers,
                json={}
            )
            
            if r.status_code != 200:
                logger.error(f"OPNsense {self.ip} API error: {r.status_code}")
                return self._last_ports or []
                
            data = r.json()
            rows = data.get("rows", [])
            
            ports = []
            for i, row in enumerate(rows):
                # Skip unassigned or loopback / internal interfaces if they don't have a specific user description
                desc = row.get("description", "")
                device = row.get("device", "")
                
                if desc == "Unassigned Interface" or device == "lo0" or device.startswith("enc") or device.startswith("pflog"):
                    continue
                    
                status = "up" if row.get("status") == "up" else "down"
                raw_media = row.get("media", "").lower()
                speed = self._parse_speed(raw_media) if status == "up" else "Down"
                
                # Treat physical fiber as sfp, else rj45
                port_type = "sfp" if "twinax" in raw_media or "sfp" in str(row.get("sfp", "")).lower() else "rj45"
                
                # Create deterministic ID since opnsense interface mapping can be messy
                port_id = f"port-{device}"
                
                ports.append(Port(
                    id=port_id,
                    name=desc or device,
                    status=status,
                    speed=speed,
                    type=port_type
                ))
                
            if ports:
                # Sort alphabetically by name
                ports.sort(key=lambda p: p.name)
                self._last_ports = ports
                
            # Fetch Activity for CPU / MEM
            try:
                act_req = await self.client.post(
                    f"{self.base_url}/diagnostics/activity/getActivity",
                    headers=self.headers,
                    json={}
                )
                if act_req.status_code == 200:
                    headers = act_req.json().get("headers", [])
                    self._parse_activity(headers)
            except Exception as e:
                logger.error(f"OPNsense getActivity failed: {e}")
                
            return ports
            
        except Exception as e:
            logger.error(f"OPNsense poll failed for {self.ip}: {e}")
            return self._last_ports or []

    def _parse_activity(self, headers: list[str]):
        import re
        for h in headers:
            if h.startswith("CPU:"):
                # CPU:  2.9% user,  0.0% nice,  4.6% system,  0.3% interrupt, 92.2% idle
                match = re.search(r"([\d\.]+)%\s*idle", h)
                if match:
                    idle = float(match.group(1))
                    self.cpu_usage = round(100.0 - idle, 1)
            elif h.startswith("Mem:"):
                # Mem: 463M Active, 3288M Inact, 576M Laundry, 3385M Wired, 722M Buf, 374M Free
                mem_parts = h.replace("Mem:", "").split(",")
                total_mem = 0
                free_mem = 0
                inact_mem = 0
                for part in mem_parts:
                    val_match = re.search(r"(\d+)[A-Z]\s+(\w+)", part)
                    if val_match:
                        # Assuming all are in M for now, or just proportional
                        val = int(val_match.group(1))
                        type_str = val_match.group(2).lower()
                        total_mem += val
                        if type_str == "free":
                            free_mem = val
                        elif type_str == "inact":
                            inact_mem = val
                if total_mem > 0:
                    self.memory_usage = round(((total_mem - free_mem - inact_mem) / total_mem) * 100, 1)

    def _parse_speed(self, media: str) -> str:
        if "10gbase" in media:
            return "10G"
        if "2500base" in media:
            return "2.5G"
        if "1000base" in media:
            return "1G"
        if "100base" in media:
            return "100M"
        if "10base" in media:
            return "10M"
        return "Unknown"
