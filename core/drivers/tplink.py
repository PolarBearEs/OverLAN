import logging
import re
from typing import Any

import httpx

from .base import BaseSwitchDriver, Port

logger = logging.getLogger("uvicorn.error")

class TplinkDriver(BaseSwitchDriver):
    def __init__(self, ip: str, auth: dict[str, Any]):
        super().__init__(ip, auth)
        self.username = auth.get("username", "admin")
        self.password = auth.get("password", "admin")
        self.base_url = f"http://{ip}"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": f"http://{ip}/",
            "Origin": f"http://{ip}"
        }
        self.client = httpx.AsyncClient(timeout=10.0, http2=False, verify=False)
        self.is_logged_in = False
    
    async def connect(self) -> bool:
        return await self.login()

    async def login(self) -> bool:
        try:
            # 1. GET /
            await self.client.get(f"{self.base_url}/", headers=self.headers)
            
            # 2. POST /logon.cgi
            data = {"username": self.username, "password": self.password, "logon": "Login"}
            login_headers = self.headers.copy()
            login_headers["Referer"] = f"{self.base_url}/"
            r = await self.client.post(f"{self.base_url}/logon.cgi", data=data, headers=login_headers)
            
            if r.status_code == 200:
                self.is_logged_in = True
                return True
            return False
        except Exception as e:
            logger.error(f"TPLink {self.ip} login failed: {e}")
            return False

    async def get_ports(self) -> list[Port]:
        try:
            # Ensure session is active
            if not self.is_logged_in:
                if not await self.login():
                    return []

            # 3. GET / to ensure context
            await self.client.get(f"{self.base_url}/", headers=self.headers)
            
            # 4. GET /PortStatisticsRpm.htm
            r4 = await self.client.get(f"{self.base_url}/PortStatisticsRpm.htm", headers=self.headers)
            
            if "all_info" in r4.text:
                ports = self._parse_stats(r4.text)
                if ports:
                    self._last_ports = ports
                return ports
            else:
                # Retry login once if page redirect happened
                if await self.login():
                    r4 = await self.client.get(f"{self.base_url}/PortStatisticsRpm.htm", headers=self.headers)
                    if "all_info" in r4.text:
                        ports = self._parse_stats(r4.text)
                        if ports:
                            self._last_ports = ports
                        return ports
                
                logger.warning(f"TPLink {self.ip}: No 'all_info' found. Auth might have expired.")
                return self._last_ports or []

        except Exception as e:
            logger.error(f"TPLink {self.ip}: Get Stats exception: {e}")
            return self._last_ports or []

    def _parse_stats(self, html) -> list[Port]:
        try:
            state_match = re.search(r'state:\[([\d,]+)\]', html)
            link_match = re.search(r'link_status:\[([\d,]+)\]', html)
            
            if not state_match or not link_match:
                return []
                
            states = [int(x) for x in state_match.group(1).split(',')]
            links = [int(x) for x in link_match.group(1).split(',')]
            
            speed_map = {
                0: "0M",
                1: "Auto",
                2: "10M",
                3: "10M",
                4: "100M",
                5: "100M",
                6: "1G",
                7: "Unknown"
            }
            
            ports = []
            # Max 8 ports for this model
            for i in range(8):
                if i >= len(states) or i >= len(links):
                    break
                    
                is_enabled = states[i] == 1
                link_code = links[i]
                is_up = link_code != 0
                
                speed = speed_map.get(link_code, "0M")
                
                ports.append(Port(
                    id=f"port-{i+1}",
                    name=f"Port {i+1}",
                    status="up" if is_up else "down",
                    speed=speed,
                    type="rj45"
                ))
                
            return ports

        except Exception as e:
            logger.error(f"TPLink Parse Error: {e}")
            return []
