import hashlib
import logging
import re
from typing import Any

import httpx
from bs4 import BeautifulSoup

from .base import BaseSwitchDriver, PoEData, Port

logger = logging.getLogger("uvicorn")

class HasivoDriver(BaseSwitchDriver):
    def __init__(self, ip: str, auth: dict[str, Any]):
        super().__init__(ip, auth)
        self.username = auth.get("username", "admin")
        self.password = auth.get("password", "admin")
        self.base_url = f"http://{ip}"
        self.session = httpx.Client(timeout=5.0)
        self.cookies = {}

    def _md5(self, s: str) -> str:
        return hashlib.md5(s.encode()).hexdigest()

    async def connect(self) -> bool:
        # Wrapper for sync login
        return self.login()

    def login(self) -> bool:
        """
        Authenticates with the Hasivo switch using the MD5 challenge logic.
        """
        try:
            auth_str = self.username + self.password
            response_hash = self._md5(auth_str)
            
            # Cookie logic based on reverse engineering
            self.cookies = {"admin": response_hash}
            
            data = {
                "username": self.username,
                "password": self.password,
                "Response": response_hash,
                "language": "EN"
            }
            
            headers = {
                "User-Agent": "Mozilla/5.0 (Overlan)",
                "Referer": f"{self.base_url}/login.cgi",
                "Origin": self.base_url
            }

            r = self.session.post(
                f"{self.base_url}/login.cgi",
                data=data,
                cookies=self.cookies,
                headers=headers
            )
            
            if r.status_code == 200:
                # We expect a redirect script or 200 OK. 
                # Verification: Try to fetch port.cgi
                check = self.session.get(
                    f"{self.base_url}/port.cgi", 
                    cookies=self.cookies, 
                    headers=headers
                )
                if check.status_code == 200 and "Port Setting" in check.text:
                    return True
            return False
        except Exception as e:
            logger.error(f"Hasivo Login failed: {e}")
            return False

    async def get_ports(self) -> list[Port]:
        # TODO: Move to AsyncClient for non-blocking
        # For now, we wrap the sync call
        import asyncio
        ports = await asyncio.to_thread(self._get_ports_sync)
        
        if ports:
            self._last_ports = ports
            return ports
        
        # Transient failure: return last known state if available
        if self._last_ports:
            logger.warning(f"Hasivo Scrape returned empty/failed, falling back to cache for {self.ip}")
            return self._last_ports
        
        return []

    def _get_ports_sync(self) -> list[Port]:
        """
        Scrapes port.cgi to get status of all ports.
        """
        if not self.cookies:
            if not self.login():
                return []

        try:
            r = self.session.get(
                f"{self.base_url}/port.cgi", 
                cookies=self.cookies
            )
            
            if r.status_code != 200 or "login.cgi" in r.text:
                # Session expired? Retry login
                if self.login():
                     r = self.session.get(
                        f"{self.base_url}/port.cgi", 
                        cookies=self.cookies
                    )
                else:
                    return []

            soup = BeautifulSoup(r.text, 'html.parser')
            ports = []
            
            # The stats table is the last table in the document usually, or looks for "Actual" header
            tables = soup.find_all("table")
            stats_table = None
            for table in tables:
                if "Actual" in table.text and "Config" in table.text:
                    stats_table = table
                    break
            
            if not stats_table:
                return []

            # Skip headers (first 2 rows)
            rows = stats_table.find_all("tr")[2:] 
            
            # PoE Data Sourcing
            poe_data = self._get_poe_data()

            for row in rows:
                cols = row.find_all("td")
                if not cols or len(cols) < 6:
                    continue
                
                # Format: [Port Name] [Enable] [Auto] [Actual Speed/Link] [Flow] [Flow]
                port_name = cols[0].text.strip()
                link_status_raw = cols[3].text.strip()
                
                is_up = "Link Down" not in link_status_raw
                
                # Normalize speed
                speed = "Down"
                if is_up:
                    if "2500" in link_status_raw or "2.5G" in link_status_raw:
                        speed = "2.5G"
                    elif "10G" in link_status_raw:
                        speed = "10G"
                    elif "1000" in link_status_raw or "1G" in link_status_raw:
                        speed = "1G"
                    elif "100" in link_status_raw:
                        speed = "100M"
                    elif "10" in link_status_raw:
                        speed = "10M"
                    else:
                        speed = link_status_raw # Fallback
                
                # Normalize port ID (extract number)
                port_id_match = re.search(r'\d+', port_name)
                if not port_id_match:
                    continue
                port_num = int(port_id_match.group())

                # Determine Type (S600 specific layout: 1-4 RJ45, 5-6 SFP)
                p_type = "rj45"
                if port_num >= 5:
                    p_type = "sfp"
                
                # Match PoE
                p_poe = poe_data.get(port_num)

                ports.append(Port(
                    id=f"port-{port_num}",
                    name=port_name,
                    status="up" if is_up else "down",
                    speed=speed,
                    type=p_type,
                    poe=p_poe
                ))
            
            return ports

        except Exception as e:
            logger.error(f"Hasivo Scrape failed: {e}")
            return []

    def _get_poe_data(self) -> dict[int, PoEData]:
        poe_data = {}
        try:
            r_poe = self.session.get(
                f"{self.base_url}/pse_port.cgi", 
                cookies=self.cookies,
                 timeout=5.0
            )
            if r_poe.status_code == 200:
                soup_poe = BeautifulSoup(r_poe.text, 'html.parser')
                # Find the table with "Power(W)"
                poe_tables = soup_poe.find_all("table")
                poe_table = None
                for t in poe_tables:
                    if "Power(W)" in t.text:
                        poe_table = t
                        break
                
                if poe_table:
                    # Skip header
                    poe_rows = poe_table.find_all("tr")[1:]
                    for prow in poe_rows:
                        pcols = prow.find_all("td")
                        if not pcols or len(pcols) < 9:
                            continue
                        
                        p_name = pcols[0].text.strip()
                        p_id_match = re.search(r'\d+', p_name)
                        if p_id_match:
                            p_num = int(p_id_match.group())
                            
                            try:
                                power = float(pcols[6].text.strip())
                            except:
                                power = 0.0
                                
                            try:
                                voltage = float(pcols[7].text.strip())
                            except:
                                voltage = 0.0
                                
                            try:
                                current = float(pcols[8].text.strip())
                            except:
                                current = 0.0

                            try:
                                poe_type = pcols[2].text.strip()
                            except:
                                poe_type = None

                            try:
                                poe_class = pcols[5].text.strip()
                            except:
                                poe_class = None

                            poe_data[p_num] = PoEData(
                                power=power,
                                voltage=voltage,
                                current=current,
                                poe_type=poe_type,
                                poe_class=poe_class
                            )
        except Exception as e:
            logger.error(f"Hasivo PoE Scrape failed: {e}")
        
        return poe_data
