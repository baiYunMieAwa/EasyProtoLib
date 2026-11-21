from typing import Callable

from .datatypes.basic_datatypes import *
from .err import MCPacketNotFound, MCUnpackError
from .map import MCPacketMap, MCConnectMap
from .data_packet import MCPacket
import zlib

SIDE_SERVER  = C2S  = 0
SIDE_CLIENT  = S2C  = 1

STATE_HANDSHAKE     = 0
STATE_STATE         = 1
STATE_LOGIN         = 2
STATE_PLAY          = 3
STATE_CONFIGURATION = 4


class MCNetConnect:
    """连接类 - 管理MC网络连接

    Attributes:
        state: 连接所处的状态
        direction: 连接方向, 负责指明谁是客户端, 谁是服务端
        compression_threshold: 压缩阈值, 当数据包长度 >= compression_threshold >= 0时, 将压缩数据包
        id: 连接标识符
    """

    __funcs: dict[tuple[int, int], list[Callable]] = {}

    def __init__(self, direction: int, state: int = STATE_HANDSHAKE, id: int = None):
        self.state = state
        self.direction = direction
        self.compression_threshold = -1
        if id is None:
            id = MCConnectMap.get_new_id()
        self.id = id
        self.data = bytearray()
        self.packets = []
        self._debug = False

    def set_state(self, new_state: int):
        """设置连接状态

        Args:
            new_state: 新状态
        """
        self.state = new_state

    def set_compression(self, threshold: int):
        self.compression_threshold = threshold

    def add_data(self, data: bytearray | bytes):
        self.data.extend(data)
        while (packet := self._unpack(self.data)) is not None:
            self.packets.append(packet)
            self.data = self.data[packet["length"]:]

    def event_loop(self):
        while True:
            for packet in self.packets:
                funcs = (
                    self.__funcs.get((-1, -1), []) +
                    self.__funcs.get((packet.state, -1), []) +
                    self.__funcs.get((packet.state, packet.packet_id), [])
                )
                for func in funcs:
                    if func(self, packet["result"], packet["packet"]):
                        break
            self.packets = []

    def pack(self, packet: MCPacket) -> bytearray:
        """数据包构建函数

        Args:
            packet: 数据包类

        Return:
            构建结果
        """
        result = bytearray(b'')
        packet_data = {self._standardization(key): packet.data[key] for key in packet.data}
        for field_name, field_type, field_default in packet.fields:
            field_name = self._standardization(field_name)
            value = packet_data.get(field_name, None)
            if value is None:
                value = field_default
            elif value is None:
                raise ValueError("字段不完整")
            elif not isinstance(value, (field_type, MCPVoid)):
                if isinstance(value, MCPObject):
                    raise TypeError(f"字段 {field_name} 类型有误: 预期 {field_type.__name__}, 实际 {value.__class__.__name__}")
                else:
                    value = field_type(value)
            if field_type.__MCObjectSetter__:
                value = MCPObjectDuplicator(field_type, value)
            result += value
        packet_id = MCPVarInt.fast_serialize(packet.packet_id)

        if self.compression_threshold < 0:
            result[:0] = MCPVarInt.fast_serialize(len(result) + len(packet_id)) + packet_id
            return result

        if not self._debug:
            raise RuntimeError("TODO")      # TODO

        result[:0] = packet_id

        if len(result) >= self.compression_threshold:  # 需压缩
            data_length = MCPVarInt.fast_serialize(len(result))
            result = zlib.compress(result)
        else:
            data_length = MCPVarInt.fast_serialize(0)
        packet_length = MCPVarInt.fast_serialize(len(result) + len(data_length))
        return packet_length + data_length + result

    @staticmethod
    def _decompress_unpack(data: bytearray | bytes) -> tuple[int, int, bytes | bytearray] | None:
        """数据包预处理解析函数

        Return:
            (数据包ID, 数据包长度, 解压后的数据包body) | None
        """
        try:
            length, len_length = MCPVarInt.deserialize(data)
        except EOFError:
            return None
        packet_length = len_length + length
        if len(data) < packet_length:
            return None
        data_length, data_len_length = MCPVarInt.deserialize(data, len_length)
        head_length = len_length + data_len_length
        other = data[head_length:packet_length]
        if data_length != 0:
            other = zlib.decompress(other)
        pid, pid_length = MCPVarInt.deserialize(other)
        return pid, packet_length, other[pid_length:]

    @staticmethod
    def _normal_unpack(data: bytearray | bytes) -> tuple[int, int, bytes | bytearray] | None:
        """数据包预处理解析函数

        Return:
            (数据包ID, 数据包长度, 数据包body) | None
        """
        try:
            length, len_length = MCPVarInt.deserialize(data)
        except EOFError:
            return None
        packet_length = len_length + length
        if len(data) < packet_length:
            return None
        pid, pid_length = MCPVarInt.deserialize(data, len_length)
        head_length = len_length + pid_length
        return pid, packet_length, data[head_length:packet_length]

    def _unpack(self, data: bytearray | bytes) -> dict | None:
        """数据包解析函数

        Return:
            解析结果, 如为 None 则代表数据包不完整

        Raises:
            MCPacketNotFound: 当找不到满足指定条件(方向, 状态, 数据包ID)的数据包类时抛出
            MCUnpackError: 当解析数据包出错时抛出
            zlib.error: 当解压数据包出错时爆出
        """
        if len(data) == 0:
            return None

        if self.compression_threshold >= 0:
            result = self._decompress_unpack(data)
            if result is None:
                return None
            pid, length, body = result
        else:
            result = self._normal_unpack(data)
            if result is None:
                return None
            pid, length, body = result

        packet = MCPacketMap.get(self.state, pid, self.direction)
        if packet is None:
            raise MCPacketNotFound(
                f"找不到满足以下条件的数据包类: "
                f"方向: {("Client -> Server", "Server -> Client")[self.direction]}; 状态: {self.state}; 包ID: {hex(pid)}. "
            )

        try:
            result = packet._packet_unpack(self, body)
        except Exception as e:
            raise MCUnpackError(f"解析 {packet.__name__} 时发生错误! 错误: {e.__class__.__name__}: {e}")

        return {"packet": packet, "length": length, "result": result}

    @staticmethod
    def _standardization(name: str):
        """字段名标准化函数"""
        return name.replace(" ", "").replace("_", "").replace("-", "").lower()

    @classmethod
    def set_standardization(cls, func: Callable):
        """自定义字段名匹配机制

        Args:
            func: 自定义的字段名标准化函数, 该函数必须接受一个 str 参数并返回 str
        """
        cls._standardization = func

    @classmethod
    def disable_standardization(cls):
        """禁用字段名模糊匹配"""
        cls._standardization = lambda x: x

    @classmethod
    def addCallback(cls, packet: type[MCPacket]):
        def decorator(func):
            i = (packet.state, packet.packet_id)
            if i in cls.__funcs:
                cls.__funcs[i].append(func)
            else:
                cls.__funcs[i] = [func]
            return func
        return decorator

    @classmethod
    def setCallback(cls, packet: type[MCPacket]):
        def decorator(func):
            cls.__funcs[(packet.state, packet.packet_id)] = [func]
            return func
        return decorator

    @classmethod
    def clearCallback(cls, packet: type[MCPacket]):
        del cls.__funcs[(packet.state, packet.packet_id)]


class MCNetConnect2Server(MCNetConnect):
    def __init__(self, state: int = STATE_HANDSHAKE):
        super().__init__(SIDE_CLIENT, state)


class MCNetConnect2Client(MCNetConnect):
    def __init__(self, state: int = STATE_HANDSHAKE):
        super().__init__(SIDE_SERVER, state)


__all__ = [
    'MCNetConnect',
    'MCNetConnect2Server',
    'MCNetConnect2Client',

    'SIDE_SERVER',
    'SIDE_CLIENT',
    'S2C',
    'C2S',
    'STATE_PLAY',
    'STATE_STATE',
    'STATE_LOGIN',
    'STATE_CONFIGURATION',
    'STATE_HANDSHAKE',
]
