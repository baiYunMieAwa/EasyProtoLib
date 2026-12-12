from ..datatypes import MCPHeightMap, MCPLightData, MCPBitSet


class MCDimension:
    def __init__(self, height: int, min_y: int):
        self.height = height
        self.min_y = min_y
        self.cls_heightmap = MCPHeightMap.set_world_data(height, min_y)
        self.cls_light_data = MCPLightData.set_world_data(height, min_y)
        self.cls_bitset = MCPBitSet.set_data(height >> 4)

    def get_cls_heightmap(self) -> type[MCPHeightMap]:
        return self.cls_heightmap

    def get_cls_light_data(self) -> type[MCPLightData]:
        return self.cls_light_data


__all__ = ["MCDimension"]
