import array
import zlib
from pathlib import Path
from sys import byteorder
from typing import Callable, TYPE_CHECKING

from mutf8 import decode_modified_utf8

from . import MCChunk
from ..datatypes.nbt import MCPNBT, TAGInt, TAGString, TAGLong, TAGCompound, TAGList, TAGEnd, NBT_tag_id
from ..err import MCUnknownCompressionAlgorithm

if TYPE_CHECKING:
    from .dimension import MCDimension


def _f(_):
    raise ValueError("错误的压缩算法值")


class MCRegion:
    compressors: list[tuple[Callable, Callable]] = [(lambda _: None, lambda _: None) for _ in range(128)]
    compressors[0] = (_f, _f)
    compressors[2] = (zlib.compress, zlib.decompress)
    compressors[3] = (lambda x: x, lambda x: x)

    def __init__(self, file_path, dimension: 'MCDimension', x: int = None, z: int = None):
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError("未找到文件")
        if not self.file_path.is_file():
            raise TypeError("不是文件")
        self.size = self.file_path.stat().st_size
        if self.size < 8192:
            raise ValueError("区域文件无效: 文件头过短")
        if self.size & 4095:
            raise ValueError("区域文件无效: 文件长度未与扇区大小(4KiB)对齐")
        self.x, self.z = x, z
        self.dimension = dimension
        with open(self.file_path, "rb") as file:
            self.head = array.array("I", file.read(4096))
            if byteorder != "big":
                self.head.byteswap()
            file.seek(8192)             # 跳过时间戳部分
            self.data = file.read()
        self.chunks: list[None | MCChunk] = [None] * 1024
        self.unknown_chunks = set([i for i in range(1024) if self.head[i] == 0])
        self.loaded_chunk_number = 0
        self.created_chunk_number = 1024 - len(self.unknown_chunks)

    def __getitem__(self, item):
        if not isinstance(item, int):
            raise TypeError("索引应为整数")
        if item > 1023 or item < -1024:
            raise IndexError(f"索引越界, 预期[-1024, 1023], 实际{item}")
        if item < 0:
            item += 1024
        if item in self.unknown_chunks:
            return None
        chunk = self.chunks[item]
        if chunk is None:
            chunk = MCChunk.from_dict(self._read_chunk(self.head, self.data, item), self.dimension)
            self.chunks[item] = chunk
            self.loaded_chunk_number += 1
            if self.loaded_chunk_number == self.created_chunk_number:
                self.data = self.head = bytearray()
            return chunk
        return chunk

    def __len__(self):
        return 1024

    def __iter__(self):
        for item in range(1024):
            if item in self.unknown_chunks:
                yield None
                continue
            chunk = self.chunks[item]
            if chunk is None:
                data = self._read_chunk(self.head, self.data, item)
                chunk = MCChunk.from_dict(data, self.dimension)
                self.chunks[item] = chunk
                yield chunk
            else:
                yield chunk

    def _read_chunk(self, head, data, index: int):
        """
        区块数据(dict):
            Status(str): 区块生成状态, full 代表已完全生成
            xPos(int):   区块X坐标
            zPos(int):   区块Z坐标
            isLightOn(bool):    能否信任区块文件中的光照数据
            DataVersion(int):   数据版本号
            LastUpdate(int):    最后一次被保存时的游戏时间(tick)
            Heightmaps(MCPHeightMap): 区块高度图
            sections(list): 子区块列表
                项(dict):    单个子区块
                    block_states(dict): 方块调色板
                        data(list):     数据 - 当palette仅有单个元素时为 None
                            项(int):     无符号长整型
                        palette(list):  调色板
                            项(dict):    单个调色板项
                                Name(str):          方块的命名空间ID
                                Properties(dict):   方块状态 - 仅在方块存在不同状态时可能存在
                    biomes(dict):       生物群系调色板
                        data(list):     数据 - 当palette仅有单个元素时为 None
                            项(int):     无符号长整型
                        palette(list):  调色板
                            项(str):    生物群系的命名空间ID
                    SkyLight(bytes):    天空光照数据(去除头部4字节) - 仅在存在不为0的数据时存在
                    BlockLight(bytes):  方块光照数据(去除头部4字节) - 仅在存在不为0的数据时存在
                    Y(int):     该子区块的最低y坐标除以16后的值

        Returns:
            区块数据 | None
        """
        if head[index] == 0:
            return None
        offset = ((head[index] >> 8) - 2) << 12
        length = int.from_bytes(data[offset:offset+4], byteorder="big") - 1
        offset += 4
        compression = data[offset]
        offset += 1
        if length == 0 and compression & 128:
            x = (index & 31) + (self.x << 5)
            z = (index >> 5) + (self.z << 5)
            with open(self.file_path.with_name(f"c.{x}.{z}.mcc"), "rb") as file:
                file.seek(5)
                result = file.read()
        else:
            result = data[offset:offset + length]
        # noinspection PyNoneFunctionAssignment
        result = self.compressors[compression & 127][1](result)
        if result is None:
            raise MCUnknownCompressionAlgorithm(f"未知的压缩算法: {compression & 127}")
        return self._get_chunk_data(result)[0]

    def _get_chunk_data(self, data):
        result, offset = self._get_tag_compound_data(data, 3)

        def set_type(name: str, ptype: type[MCPNBT]):
            result[name] = ptype._nbt_deserialize(result[name])[0]

        set_type("xPos", TAGInt)
        set_type("zPos", TAGInt)
        set_type("yPos", TAGInt)
        set_type("DataVersion", TAGInt)
        set_type("Status", TAGString)
        set_type("LastUpdate", TAGLong)
        result["isLightOn"] = bool(int.from_bytes(result.get("isLightOn", b'\x00')[0:1], signed=True))
        result["sections"] = self._get_sections_data(result["sections"])
        result["Heightmaps"] = self.dimension.get_cls_heightmap()({i.name: i.data for i in TAGCompound._nbt_deserialize(result["Heightmaps"])[0]}, is_packed=True)
        return result, offset + 3

    def _get_sections_data(self, data):
        offset = 1
        num = int.from_bytes(data[offset:offset + 4], byteorder='big', signed=True)
        offset += 4
        result = []
        for i in range(num):
            t = self._get_section_data(data, offset)
            result.append(t[0])
            offset += t[1]
        return result

    def _get_section_data(self, data: bytearray | bytes, offset: int):
        result, length = self._get_tag_compound_data(data, offset)
        result["Y"] = int.from_bytes(result["Y"][0:1], signed=True)
        result["block_states"] = self._get_palette_data(result["block_states"])
        j = 0
        for i in result["block_states"]["palette"]:
            result["block_states"]["palette"][j]["Name"] = decode_modified_utf8(i["Name"][2:])
            if "Properties" in i:
                result["block_states"]["palette"][j]["Properties"] = self._get_prop_data(i["Properties"])
            j += 1
        result["biomes"] = self._get_palette_data(result["biomes"])
        if "SkyLight" in result:
            result["SkyLight"] = result["SkyLight"][4:]
        if "BlockLight" in result:
            result["BlockLight"] = result["BlockLight"][4:]
        return result, length

    def _get_palette_data(self, data) -> dict:
        result, length = self._get_tag_compound_data(data)
        result["palette"] = self._get_tag_list_data(result["palette"])[0]
        if "data" not in result:
            result["data"] = None
        return result

    def _get_prop_data(self, data):
        result = self._get_tag_compound_data(data)[0]
        return {i: decode_modified_utf8(result[i][2:]) for i in result}

    @classmethod
    def _get_tag_list_data(cls, data):
        id, offset = data[0], 1
        tag = NBT_tag_id[id]
        num = int.from_bytes(data[offset:offset + 4], byteorder='big', signed=True)
        offset += 4
        result = []
        for i in range(num):
            if tag == TAGList:
                t = cls._get_tag_list_data(data[offset:])
            elif tag == TAGCompound:
                t = cls._get_tag_compound_data(data, offset)
            else:
                t = tag._nbt_deserialize(data[offset:])
            result.append(t[0])
            offset += t[1]
        return result, offset

    @staticmethod
    def _get_tag_compound_data(data: bytearray | bytes, offset: int = 0) -> tuple[dict | None, int]:
        if data is None:
            return None, 0
        old_offset = offset
        result = {}
        while True:
            # 获取 tag
            tag = NBT_tag_id[data[offset]]
            offset += 1
            if tag == TAGEnd:
                break

            # 获取 name
            name_length = int.from_bytes(data[offset:offset + 2], byteorder='big', signed=False)
            offset += 2
            name = decode_modified_utf8(data[offset:offset + name_length])
            offset += name_length

            # 获取 raw_tag_data
            length = tag._nbt_get_length(data, offset)
            raw_tag_data = data[offset:offset + length]
            offset += length

            result[name] = raw_tag_data
        return result, offset - old_offset


__all__ = ["MCRegion"]
