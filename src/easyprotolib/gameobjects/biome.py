from .mcid import MCID
from ..map import MCBiomeMap


class MCBiome:
    mcid: MCID = None
    protocol_id: int = -1

    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z

    @classmethod
    def get_identifier(cls):
        return cls.mcid

    @classmethod
    def get_protocol_id(cls):
        return cls.protocol_id

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if cls is not MCBiome:
            MCBiomeMap.set(cls)


__all__ = ["MCBiome"]
