import logging
from typing import Any

from aiosnmp import Snmp

from .base import BaseSwitchDriver, Port

logger = logging.getLogger("uvicorn")

class OntiDriver(BaseSwitchDriver):
    """
    Driver for 8-port 10G SFP+ Layer 3 Switch using SNMP.
    """
    def __init__(self, ip: str, auth: dict[str, Any]):
        super().__init__(ip, auth)
        self.community = auth.get("community", "public")
        self._last_ports: list[Port] = []
        
        # Standard IF-MIB OIDs
        self.OID_IF_DESCR = ".1.3.6.1.2.1.2.2.1.2"
        self.OID_IF_OPER_STATUS = ".1.3.6.1.2.1.2.2.1.8"
        self.OID_IF_HIGH_SPEED = ".1.3.6.1.2.1.31.1.1.1.15"

    async def connect(self) -> bool:
        """
        SNMP is stateless, so we just probe sysDescr.
        """
        try:
            async with Snmp(host=self.ip, community=self.community, timeout=2) as snmp:
                res = await snmp.get(".1.3.6.1.2.1.1.1.0")
                return bool(res)
        except Exception as e:
            logger.error(f"SNMP Connection check failed for {self.ip}: {e}")
            return False

    async def get_ports(self) -> list[Port]:
        """
        Fetch port status using SNMP.
        """
        try:
            async with Snmp(host=self.ip, community=self.community, timeout=3) as snmp:
                # Walk necessary tables
                descrs = await snmp.walk(self.OID_IF_DESCR)
                statuses = await snmp.walk(self.OID_IF_OPER_STATUS)
                speeds = await snmp.walk(self.OID_IF_HIGH_SPEED)

                # Create mappings by index
                status_map = {res.oid.split('.')[-1]: res.value for res in statuses}
                speed_map = {res.oid.split('.')[-1]: res.value for res in speeds}
                
                ports = []
                for res in descrs:
                    descr = res.value
                    if isinstance(descr, bytes):
                        descr = descr.decode(errors='ignore')
                        
                    if not isinstance(descr, str):
                        continue
                    
                    # We only care about physical ports Ethernet1/0/1 - Ethernet1/0/8
                    if descr.startswith("Ethernet1/0/"):
                        idx = res.oid.split('.')[-1]
                        port_num = descr.split('/')[-1]
                        
                        raw_status = status_map.get(idx)
                        is_up = raw_status == 1 # 1=up, 2=down
                        
                        try:
                            raw_speed = int(speed_map.get(idx, 0)) # type: ignore
                        except (ValueError, TypeError):
                            raw_speed = 0
                            
                        speed = self._normalize_speed(raw_speed, is_up)
                        
                        ports.append(Port(
                            id=f"port-{port_num}",
                            name=descr,
                            status="up" if is_up else "down",
                            speed=speed,
                            type="sfp",
                            poe=None
                        ))
                
                # Sort by port number
                ports.sort(key=lambda x: int(x.id.split('-')[-1]))
                self._last_ports = ports
                return ports

        except Exception as e:
            logger.error(f"SNMP poll failed for {self.ip}: {e}")
            if self._last_ports:
                return self._last_ports
            return []

    def _normalize_speed(self, raw_speed: int, is_up: bool) -> str:
        """
        raw_speed is from ifHighSpeed (Mbps).
        """
        if not is_up or raw_speed == 0:
            return "Down"
        
        if raw_speed >= 10000:
            return "10G"
        if raw_speed >= 2500:
            return "2.5G"
        if raw_speed >= 1000:
            return "1G"
        if raw_speed >= 100:
            return "100M"
        if raw_speed >= 10:
            return "10M"
            
        return f"{raw_speed}M"
