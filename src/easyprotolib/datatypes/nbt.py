from typing import Any

from mutf8 import encode_modified_utf8, decode_modified_utf8
from .basic_datatypes import MCPObject, MCPFloat, MCPDouble, MCPUnsignedLong


class MCPNBT(MCPObject):
    """MC-NBT数据类型 NBT基类"""
    id = 0xFF

    def __init__(self, name: tuple[str, Any] | str, data=None):
        if isinstance(name, tuple):
            self.name = name[0]
            super().__init__(name[1])
        else:
            if data is None:
                raise ValueError("请传入 data")
            self.name = name
            super().__init__(data)

    def _obj_serialize(self) -> bytearray:
        # [标签ID][标签名字节数][mutf-8编码的标签名][负载]
        # [1B][2B][...][...]
        if self.name == "":
            return bytearray(self.id.to_bytes()) + b'\x00\x00' + self._nbt_serialize(self.data)
        name = encode_modified_utf8(self.name)
        return bytearray(self.id.to_bytes()) + len(name).to_bytes(2) + name + self._nbt_serialize(self.data)

    @classmethod
    def fast_serialize(cls, data: tuple[str, Any]) -> bytearray | bytes:
        if data[0] == "":
            return bytearray(cls.id.to_bytes()) + b'\x00\x00' + cls._nbt_serialize(data[1])
        name = encode_modified_utf8(data[0])
        return bytearray(cls.id.to_bytes()) + len(name).to_bytes(2) + name + cls._nbt_serialize(data[1])

    @staticmethod
    def _obj_deserialize(data: bytearray, offset=0) -> tuple[tuple[type['MCPNBT'], str, ...], int]:
        id = data[offset]
        if id == 0:
            return (TAGEnd, "", None), 1
        old_offset = offset
        tag = NBT_tag_id[id]
        offset += 1
        name_length = int.from_bytes(data[offset:offset + 2], byteorder='big', signed=False)
        offset += 2
        name = decode_modified_utf8(data[offset:offset+name_length])
        offset += name_length
        result = tag._nbt_deserialize(data[offset:])
        return (tag, name, result[0]), offset + result[1] - old_offset

    @classmethod
    def get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        if data[offset] == 0:
            return 1
        tag = NBT_tag_id[data[offset]]
        offset += 1
        name_length = int.from_bytes(data[offset:offset + 2], byteorder='big', signed=False)
        return 3 + name_length + tag._nbt_get_length(data, offset + 2 + name_length)

    @classmethod
    def _nbt_get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int: ...

    @staticmethod
    def _nbt_serialize(data) -> bytearray:
        """序列化 NBT 专用, 子类可重写

        Return:
            序列化结果
        """
        ...

    @staticmethod
    def _nbt_deserialize(data: bytearray) -> tuple[..., int]:
        """反序列化 NBT 专用, 子类可重写

        Args:
            data: 数据

        Return:
            反序列化结果, 本段数据长度
        """
        ...

    def __str__(self):
        if type(self.data) != str:
            return f"{type(self).__name__}('{self.name}', {self.data})"
        return f"{type(self).__name__}('{self.name}', '{self.data}')"

    def __repr__(self):
        return str(self)


class TAGEnd(MCPNBT):
    """MC-NBT数据类型 结束标签"""
    id = 0x00

    def __init__(self):
        super().__init__(("", None))

    @classmethod
    def fast_serialize(cls, data: tuple[str, ...]) -> bytes:
        return b'\x00'

    def _obj_serialize(self) -> bytes:
        return b'\x00'

    @staticmethod
    def _obj_deserialize(data: bytearray, offset=0) -> tuple[tuple[type[MCPNBT], str, None], int]:
        if data[offset] == 0:
            return (TAGEnd, "", None), 1
        raise ValueError("data 的 id 不是 0x00, 却尝试解码为 TAGEnd 标签")

    @classmethod
    def get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        return 1


class TAGByte(MCPNBT):
    """MC-NBT数据类型 有符号字节"""
    id = 0x01
    
    def __init__(self, name: str, data: int):
        super().__init__(name, data)

    @staticmethod
    def _nbt_serialize(data) -> bytes:
        return data.to_bytes(1, byteorder='big', signed=True)

    @staticmethod
    def _nbt_deserialize(data: bytearray) -> tuple[int, int]:
        return (data[0] ^ 0x80) - 0x80, 1

    @classmethod
    def _nbt_get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        return 1


class TAGShort(MCPNBT):
    """MC-NBT数据类型 有符号短整型"""
    id = 0x02

    def __init__(self, name: str, data: int):
        super().__init__(name, data)

    @staticmethod
    def _nbt_serialize(data) -> bytes:
        return data.to_bytes(2, byteorder='big', signed=True)

    @staticmethod
    def _nbt_deserialize(data: bytearray) -> tuple[int, int]:
        return int.from_bytes(data[0:2], byteorder='big', signed=True), 2

    @classmethod
    def _nbt_get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        return 2


class TAGInt(MCPNBT):
    """MC-NBT数据类型 有符号整型"""
    id = 0x03

    def __init__(self, name: str, data: int):
        super().__init__(name, data)

    @staticmethod
    def _nbt_serialize(data) -> bytes:
        return data.to_bytes(4, byteorder='big', signed=True)

    @staticmethod
    def _nbt_deserialize(data: bytearray) -> tuple[int, int]:
        return int.from_bytes(data[0:4], byteorder='big', signed=True), 4

    @classmethod
    def _nbt_get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        return 4


class TAGLong(MCPNBT):
    """MC-NBT数据类型 有符号长整型"""
    id = 0x04

    def __init__(self, name: str, data: int):
        super().__init__(name, data)

    @staticmethod
    def _nbt_serialize(data) -> bytes:
        return data.to_bytes(8, byteorder='big', signed=True)

    @staticmethod
    def _nbt_deserialize(data: bytearray) -> tuple[int, int]:
        return int.from_bytes(data[0:8], byteorder='big', signed=True), 8

    @classmethod
    def _nbt_get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        return 8


class TAGFloat(MCPNBT):
    """MC-NBT数据类型 单精度浮点数"""
    id = 0x05

    def __init__(self, name: str, data: float):
        super().__init__(name, data)

    @staticmethod
    def _nbt_serialize(data) -> bytes:
        return MCPFloat.fast_serialize(data)

    @staticmethod
    def _nbt_deserialize(data: bytearray) -> tuple[float, int]:
        return MCPFloat._obj_deserialize(data)

    @classmethod
    def _nbt_get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        return 4


class TAGDouble(MCPNBT):
    """MC-NBT数据类型 双精度浮点数"""
    id = 0x06

    def __init__(self, name: str, data: float):
        super().__init__(name, data)

    @staticmethod
    def _nbt_serialize(data) -> bytes:
        return MCPDouble.fast_serialize(data)

    @staticmethod
    def _nbt_deserialize(data: bytearray) -> tuple[float, int]:
        return MCPDouble._obj_deserialize(data)

    @classmethod
    def _nbt_get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        return 8


class TAGArray(MCPNBT):
    """MC-NBT数据类型 数组基类"""
    tag_type: MCPObject = MCPObject

    @classmethod
    def _nbt_serialize(cls, data) -> bytearray:
        # [元素个数]([元素负载][...])
        return bytearray(len(data).to_bytes(4, byteorder='big', signed=True)) + bytearray().join([cls.tag_type.fast_serialize(i) for i in data])

    # noinspection DuplicatedCode
    @classmethod
    def _nbt_deserialize(cls, data: bytearray) -> tuple[list[int], int]:
        length = int.from_bytes(data[0:4], byteorder='big', signed=True)
        offset = 4
        result = []
        for i in range(length):
            t = cls.tag_type._obj_deserialize(data, offset)
            result.append(t[0])
            offset += t[1]
        return result, offset

    @classmethod
    def _nbt_get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        length = int.from_bytes(data[offset:offset + 4], byteorder='big')
        if cls.tag_type.length > 0:
            return length * cls.tag_type.length + 4
        offset2 = 4
        for i in range(length):
            offset2 += cls.tag_type.get_length(data, offset2 + offset)
        return offset2


class TAGByteArray(TAGArray):
    """MC-NBT数据类型 字节数组"""
    id = 0x07

    @classmethod
    def _nbt_serialize(cls, data) -> bytearray:
        return bytearray(len(data).to_bytes(4, byteorder='big', signed=True)) + bytearray().join([i.to_bytes(1, signed=True) for i in data])

    # noinspection DuplicatedCode
    @classmethod
    def _nbt_deserialize(cls, data: bytearray) -> tuple[list[int], int]:
        length = int.from_bytes(data[0:4], byteorder='big', signed=True)
        return [(data[i] ^ 0x80) - 0x80 for i in range(4, length + 4)], length + 4

    @classmethod
    def _nbt_get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        return int.from_bytes(data[offset:offset + 4], byteorder='big') + 4


class TAGString(MCPNBT):
    """MC-NBT数据类型 字符串"""
    id = 0x08

    def __init__(self, name: str, data: str):
        super().__init__(name, data)

    @staticmethod
    def _nbt_serialize(data) -> bytes:
        # [字符串字节数][mutf-8编码的字符串]
        data = encode_modified_utf8(data)
        return len(data).to_bytes(2, byteorder='big', signed=False) + data

    @staticmethod
    def _nbt_deserialize(data: bytearray) -> tuple[str, int]:
        length = int.from_bytes(data[0:2], byteorder='big', signed=False)
        result = decode_modified_utf8(data[2:2 + length])
        return result, length + 2

    @classmethod
    def _nbt_get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        return int.from_bytes(data[offset:offset + 2], byteorder='big', signed=False) + 2


class TAGList(MCPNBT):
    """MC-NBT数据类型 列表"""
    id = 0x09

    def __init__(self, name: str, data: list[MCPNBT]):
        super().__init__(name, data)

    @staticmethod
    def _nbt_serialize(data) -> bytearray:
        # [元素类型ID][元素个数]([元素负载][...])
        if len(data) == 0:
            # 第1个 0x00 表示列表元素ID(无符号Byte), 在列表为空时, 元素ID始终为 0x00
            # 后4个 0x00 表示列表元素个数(Int), 在列表为空时, 元素个数始终为 0
            return bytearray(5)
        result = bytearray(0)
        result += bytearray(data[0].id.to_bytes())
        result += len(data).to_bytes(4, byteorder='big', signed=True)
        for i in data:
            result += i._nbt_serialize(i.data)
        return result

    @staticmethod
    def _nbt_deserialize(data: bytearray) -> tuple[list, int]:
        tag = NBT_tag_id[data[0]]
        num = int.from_bytes(data[1:5], byteorder='big', signed=True)
        offset = 5
        result = []
        if data[0] <= 0x06:
            tag_length = tag._nbt_get_length()
            for i in range(num):
                t = tag._nbt_deserialize(data[offset:offset+tag_length])
                result.append(tag("", t[0]))
                offset += t[1]
        else:
            for i in range(num):
                t = tag._nbt_deserialize(data[offset:])
                result.append(tag("", t[0]))
                offset += t[1]
        return result, offset

    @classmethod
    def _nbt_get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        if (id := data[offset]) == 0:
            return 5
        old_offset = offset
        tag = NBT_tag_id[id]
        offset += 5
        num = int.from_bytes(data[offset - 4:offset], byteorder='big', signed=True)
        if id <= 0x06:
            return 5 + tag._nbt_get_length() * num      # 这些类型的长度和 data 无关
        for i in range(num):
            offset += tag._nbt_get_length(data, offset)
        return offset - old_offset


class TAGCompound(MCPNBT):
    """MC-NBT数据类型 复合标签"""
    id = 0x0A
    
    def __init__(self, name: str, data: list[MCPNBT]):
        super().__init__(name, data)

    @staticmethod
    def _nbt_serialize(data: list[MCPNBT]) -> bytearray:
        # ([元素][...])[结束标签]
        return bytearray().join([i.serialize() for i in data]) + b'\x00'     # b'\x00': TAGEnd()

    @staticmethod
    def _nbt_deserialize(data: bytearray) -> tuple[list, int]:
        result = []
        offset = 0
        while True:
            (tag, name, data2), length = MCPNBT._obj_deserialize(data, offset)
            offset += length
            if tag == TAGEnd:
                return result, offset
            result.append(tag(name, data2))

    @classmethod
    def _nbt_get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        old_offset = offset
        while True:
            if data[offset] == 0:
                return offset - old_offset + 1
            offset += MCPNBT.get_length(data, offset)


class TAGIntArray(TAGArray):
    """MC-NBT数据类型 整型数组"""
    id = 0x0B
    @classmethod
    def _nbt_serialize(cls, data) -> bytearray:
        # [元素个数]([元素负载][...])
        return bytearray(len(data).to_bytes(4, byteorder='big', signed=True)) + bytearray().join([i.to_bytes(4, byteorder='big', signed=True) for i in data])

    # noinspection DuplicatedCode
    @classmethod
    def _nbt_deserialize(cls, data: bytearray) -> tuple[list[int], int]:
        length = int.from_bytes(data[0:4], byteorder='big', signed=True)
        return [int.from_bytes(data[i:i + 4], signed=True) for i in range(4, (length + 1) << 2, 4)], (length + 1) << 2

    @classmethod
    def _nbt_get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        return (int.from_bytes(data[offset:offset + 4], byteorder='big') + 1) << 2


class TAGLongArray(TAGArray):
    """MC-NBT数据类型 长整型数组"""
    id = 0x0C
    @classmethod
    def _nbt_serialize(cls, data) -> bytearray:
        # [元素个数]([元素负载][...])
        return bytearray(len(data).to_bytes(4, byteorder='big', signed=True)) + bytearray().join([i.to_bytes(8, byteorder='big', signed=True) for i in data])

    # noinspection DuplicatedCode
    @classmethod
    def _nbt_deserialize(cls, data: bytearray) -> tuple[list[int], int]:
        length = int.from_bytes(data[0:4], byteorder='big', signed=True)
        return [int.from_bytes(data[i:i + 8], byteorder='big', signed=True) for i in range(4, (length << 3) + 4, 8)], (length << 3) + 4

    @classmethod
    def _nbt_get_length(cls, data: bytearray | bytes | None = None, offset: int = 0) -> int:
        return (int.from_bytes(data[offset:offset + 4], byteorder='big') << 3) + 4


class TAGUnsignedLongArray(TAGArray):
    """MC-NBT非标准数据类型 长整型数组"""
    id = 0x0C
    tag_type = MCPUnsignedLong


NBT_tag_id = [
    TAGEnd,
    TAGByte,
    TAGShort,
    TAGInt,
    TAGLong,
    TAGFloat,
    TAGDouble,
    TAGByteArray,
    TAGString,
    TAGList,
    TAGCompound,
    TAGIntArray,
    TAGLongArray
]


__all__ = [
    "TAGEnd",
    "TAGByte",
    "TAGShort",
    "TAGInt",
    "TAGLong",
    "TAGFloat",
    "TAGDouble",
    "TAGByteArray",
    "TAGString",
    "TAGList",
    "TAGCompound",
    "TAGIntArray",
    "TAGLongArray",
    "TAGUnsignedLongArray",
    "MCPNBT"
]
