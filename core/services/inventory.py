from pathlib import Path
from typing import Annotated

import yaml
from pydantic import BaseModel, Field


class DeviceAuth(BaseModel):
    username: str | None = None
    password: str | None = None
    community: str | None = "public"
    api_key: str | None = None
    api_secret: str | None = None

class DeviceConfig(BaseModel):
    name: str
    ip: str
    brand: str
    model: str
    auth: DeviceAuth
    protocol: str = "snmp"

class InventoryConfig(BaseModel):
    devices: Annotated[list[DeviceConfig], Field()]

class Inventory:
    def __init__(self, config_path: str = "../devices.yaml"):
        self.config_path = Path(config_path)
        self.devices: list[DeviceConfig] = []
        self.load()

    def load(self):
        if not self.config_path.exists():
            print(f"Config file {self.config_path} not found.")
            return

        with open(self.config_path) as f:
            data = yaml.safe_load(f)
            config = InventoryConfig(**data)
            self.devices = config.devices
            print(f"Loaded {len(self.devices)} devices from inventory.")

    def get_devices(self) -> list[DeviceConfig]:
        return self.devices

inventory = Inventory()
