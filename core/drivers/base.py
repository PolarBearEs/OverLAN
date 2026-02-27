from abc import ABC, abstractmethod
from typing import Annotated, Any

from pydantic import BaseModel, Field


class PoEData(BaseModel):
    power: float = 0.0
    voltage: float = 0.0
    current: float = 0.0
    poe_type: str | None = None # Store "AT", "BT", etc
    poe_class: Annotated[str | None, Field(alias="class")] = None # Store raw class string like "AT(Class4)"

class Port(BaseModel):
    id: str
    name: str # Human readable name
    status: str # "up" | "down"
    speed: str # "1G", "100M", "10G", etc
    type: str = "rj45" # "rj45" | "sfp" | "fiber"
    poe: PoEData | None = None

class BaseSwitchDriver(ABC):
    def __init__(self, ip: str, auth: dict[str, Any]):
        self.ip = ip
        self.auth = auth
        self._last_ports: list[Port] | None = None
    
    @abstractmethod
    async def connect(self) -> bool:
        """Establish session or check connectivity"""
        pass

    @abstractmethod
    async def get_ports(self) -> list[Port]:
        """Retrieve current port status"""
        pass
