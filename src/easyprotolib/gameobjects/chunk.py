import math

from .dimension import MCDimension
from .block import MCBlock
from .biome import MCBiome
from ..datatypes import MCPVarInt, MCPUnsignedByte, MCPVarIntArray
from ..datatypes.advanced_datatypes import _unpack, _pack_to_bytes_fast
from ..datatypes.world_datatypes import MCPLightData, MCPHeightMap, MCPChunkData, MCPChunkSection
from ..data_packet import MCCChunkDataAndUpdateLight
from ..map import MCBlockMap, MCBiomeMap


class MCChunk:
    def __init__(self, x: int, z: int, blocks: list[MCBlock | int] = None, biomes: list[MCBiome | int] = None, light_data: MCPLightData = None, heightmap: MCPHeightMap = None, chunk_section_count: int = 24, min_y: int = -64, *, sections: list[MCPChunkSection] = None):
        self.x = x
        self.z = z
        if sections is None:
            if isinstance(blocks[0], MCBlock):
                blocks = [block.get_protocol_id() for block in blocks]
            if isinstance(biomes[0], MCBiome):
                biomes = [biome.get_protocol_id() for biome in biomes]
            air_count = [MCBlockMap.get_air_count(blocks[i << 12:(i + 1) << 12]) for i in range(chunk_section_count)]
            sections = [MCPChunkSection(blocks[i << 6:(i << 6) + 4096], biomes[i:i + 64], air_count[i >> 6]) for i in range(0, chunk_section_count << 6, 64)]
        self.sections = MCPChunkData(sections)
        if heightmap is None:
            i = len(self.sections) - 1
            while self.sections[i].is_empty():
                i -= 1
            raise RuntimeError("TODO")      # TODO | 使用子区块数据自动计算高度图
        self.min_y = min_y
        self.light_data = light_data
        self.heightmap = heightmap
        self.light_data.generate_empty_mask()

    def get_block_count(self):
        return len(self.sections) << 12

    def get_air_count(self):
        result = 0
        for i in self.sections:
            result += i.air_count
        return result

    def get_chunk_section(self, y):
        return self.sections[y - (self.min_y >> 4)]

    @staticmethod
    def chunk_position(x, z):
        # 将方块坐标换算为区块坐标
        return x >> 4, z >> 4

    def get_packet_with_light(self):
        return MCCChunkDataAndUpdateLight(x=self.x, z=self.z, Heightmap=self.heightmap, data=self.sections, LightData=self.light_data)

    def get_block(self, item: tuple[int, int, int]):
        # 接受区块内相对坐标
        x, y, z = item
        y -= self.min_y
        return self.sections[y >> 4].blocks[x, y & 15, z]

    def set_block(self, item: tuple[int, int, int], block: int | MCBlock):
        if isinstance(block, MCBlock):
            block = block.get_protocol_id()
        x, y, z = item
        y -= self.min_y
        self.sections[y >> 4].blocks[x, y & 15, z] = block

    def get_biome(self, item: tuple[int, int, int]):
        # 接受区块内相对坐标
        x, y, z = item
        y -= self.min_y
        return self.sections[y >> 4].biomes[x >> 2, (y >> 2) & 3, z >> 2]

    def set_biome(self, item: tuple[int, int, int], biome: int | MCBiome):
        if isinstance(biome, MCBiome):
            biome = biome.get_protocol_id()
        x, y, z = item
        y -= self.min_y
        self.sections[y >> 4].biomes[x >> 2, (y >> 2) & 3, z >> 2] = biome

    @staticmethod
    def from_dict(data: dict, dimension: MCDimension) -> 'MCChunk':
        x: int = data["xPos"]
        z: int = data["zPos"]
        section_count: int = len(data["sections"])
        sections: list[MCPChunkSection] = []
        empty_sky_mask = []
        empty_block_mask = []
        sky_data = [MCPVarInt.fast_serialize(section_count)]
        l_block_data = [MCPVarInt.fast_serialize(section_count)]
        varint2048 = MCPVarInt.fast_serialize(2048)
        empty_data = varint2048 + bytes(2048)
        for i in data["sections"]:
            if "SkyLight" in i:
                empty_sky_mask.append(False)
                sky_data.append(varint2048 + i["SkyLight"])
            else:
                empty_sky_mask.append(True)
                sky_data.append(empty_data)
            if "BlockLight" in i:
                empty_block_mask.append(False)
                l_block_data.append(varint2048 + i["BlockLight"])
            else:
                empty_block_mask.append(True)
                l_block_data.append(empty_data)

            block_palette = [MCBlockMap.get_by_mcid(j["Name"]).get_protocol_id_cls(j.get("Properties", {})) for j in i["block_states"]["palette"]]
            block_data = i["block_states"]["data"]
            if len(block_palette) == 1:
                block = bytearray(1) + MCPVarInt.fast_serialize(block_palette[0]) + bytearray(4)
            else:
                length = int.from_bytes(block_data[:4], byteorder='big', signed=True)
                bpe = max(4, math.ceil(math.log2(len(block_palette))))
                if bpe > 8:
                    block_data = [int.from_bytes(block_data[4 + (i << 3):12 + (i << 3)], byteorder='big', signed=False) for i in
                                  range(length)]
                    block_data = _unpack(block_data, bpe, 4096)
                    bpe = max(15, bpe)
                    block = MCPUnsignedByte.fast_serialize(bpe) + _pack_to_bytes_fast([block_palette[i] for i in block_data], bpe)
                else:
                    # 间接模式
                    length = math.ceil(4096 / math.floor(64 / bpe))
                    block = MCPUnsignedByte.fast_serialize(bpe) + MCPVarIntArray(block_palette) + MCPVarInt.fast_serialize(length) + block_data[4:4 + (length << 3)]

            biome_palette = [MCBiomeMap.get_by_mcid(j).protocol_id for j in i["biomes"]["palette"]]
            biome_data = i["biomes"]["data"]
            if len(biome_palette) == 1:
                biome = bytearray(1) + MCPVarInt.fast_serialize(biome_palette[0]) + bytearray(4)
            else:
                length = int.from_bytes(biome_data[:4], byteorder='big', signed=True)
                bpe = max(1, math.ceil(math.log2(len(biome_palette))))
                if bpe > 3:
                    biome_data = [int.from_bytes(biome_data[4 + (i << 3):12 + (i << 3)], byteorder='big', signed=False) for i in
                                  range(length)]
                    biome_data = _unpack(biome_data, bpe, 64)
                    bpe = max(7, bpe)
                    biome = MCPUnsignedByte.fast_serialize(bpe) + _pack_to_bytes_fast([biome_palette[i] for i in biome_data], bpe)
                else:
                    length = math.ceil(4096 / math.floor(64 / bpe))
                    biome = MCPUnsignedByte.fast_serialize(bpe) + MCPVarIntArray(biome_palette) + MCPVarInt.fast_serialize(length) + biome_data[4:4 + (length << 3)]

            sections.append(MCPChunkSection((block, biome)))

        # [存在天空光照掩码][存在方块光照掩码][空天空光照掩码][空方块光照掩码][天空光照数据][方块光照数据]
        # noinspection PyTypeChecker
        light_data: bytearray = (
                dimension.cls_bitset([True] * section_count).serialize() * 2 +
                dimension.cls_bitset(empty_sky_mask).serialize() + dimension.cls_bitset(empty_block_mask).serialize() +
                bytearray().join(sky_data) + bytearray().join(l_block_data)
        )
        heightmap: MCPHeightMap = data["Heightmaps"]
        min_y: int = dimension.min_y
        chunk = MCChunk(x=x, z=z, light_data=dimension.cls_light_data(light_data), heightmap=heightmap, chunk_section_count=section_count, min_y=min_y, sections=sections)
        return chunk


__all__ = ["MCChunk"]
