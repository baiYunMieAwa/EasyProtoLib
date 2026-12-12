"""构建和解析数据包相关, 详见 docs/..."""
from typing import Callable

from .datatypes import MCPHeightMap, MCPChunkData, MCPBlockEntities, MCPLightData, MCPIdentifierArray, TAGCompound
from .datatypes.basic_datatypes import *
from .datatypes.command_datatypes import MCPCommandGraph
from .map import MCPacketMap
import time
import random


class MCPacket:
    """数据包类 - 构建和解析数据包

    Attributes:
        fields: 数据包字段, 基类基于这个属性构建和解析数据包. 类属性
        packet_id: 数据包ID. 类属性
        state: 数据包所处状态, 建议提供类继承指定. 类属性
        direction: 数据包绑定方向, 建议提供类继承指定. 类属性
    """
    fields: list[tuple[str, type[MCPObject], MCPObject | Callable | None]] = []
    packet_id: int = -1
    state: int = -1
    direction: int = -1

    def __init__(self, **kwargs):
        self.data = kwargs
        self.length = -1

    @classmethod
    def _packet_unpack(cls, connect, data: bytearray | bytes) -> dict:
        """数据包的默认解析方法, 子类可重写

        Args:
            connect: 连接
            data: 去掉数据包头后的原始字节流

        Return:
            解析结果, 键为字段名, 值为字段值
        """
        result = {}
        offset = 0
        for i in cls.fields:
            r, length = i[1].deserialize(data, offset)
            result[i[0]] = r
            offset += length
        return result

    @classmethod
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if cls.__name__ in (
             'MCCPacket',
             'MCSPacket',
             'MCCStatePacket',
             'MCCLoginPacket',
             'MCCPlayPacket',
             'MCCConfigurationPacket',
             'MCSHandshakePacket',
             'MCSStatePacket',
             'MCSLoginPacket',
             'MCSPlayPacket',
             'MCSConfigurationPacket'):
            return
        if cls.packet_id < 0:
            raise ValueError(f"{cls.__name__} 未设定合法的 `packet_id` 值")
        if cls.state < 0:
            raise ValueError(f"{cls.__name__} 未设定合法的 `state` 值")
        if cls.direction not in (0, 1):
            raise ValueError(f"{cls.__name__} 未设定合法的 `direction` 值")
        MCPacketMap.set(cls)


class MCCPacket(MCPacket):
    direction = 1


class MCSPacket(MCPacket):
    direction = 0


class MCCStatePacket(MCCPacket):
    state = 1

class MCCLoginPacket(MCCPacket):
    state = 2

class MCCPlayPacket(MCCPacket):
    state = 3

class MCCConfigurationPacket(MCCPacket):
    # 1.20.2 时加入
    state = 4


class MCSHandshakePacket(MCSPacket):
    state = 0

class MCSStatePacket(MCSPacket):
    state = 1

class MCSLoginPacket(MCSPacket):
    state = 2

class MCSPlayPacket(MCSPacket):
    state = 3

class MCSConfigurationPacket(MCSPacket):
    # 1.20.2 时加入
    state = 4


# State 1
class MCCResponseStatus(MCCStatePacket):
    fields = [("Response", MCPJSONTextComponent, None)]
    packet_id = 0x00


class MCCPongStatus(MCCStatePacket):
    fields = [("Time", MCPLong, None)]
    packet_id = 0x01


# State 2
class MCCDisconnectLogin(MCCLoginPacket):
    fields = [("Reason", MCPJSONTextComponent, MCPJSONTextComponent("Disconnect"))]
    packet_id = 0x00


class MCCEncryptionRequest(MCCLoginPacket):
    fields = [
        ("ServerID", MCPString, MCPString("")),
        ("PublicKey", MCPVarBaseBytearray, None),
        ("VerifyToken", MCPVarBaseBytearray, None)
    ]
    packet_id = 0x01


class MCCLoginSuccess(MCCLoginPacket):
    fields = [
        ("UUID", MCPUUID, None),
        ("Username", MCPString, None)
    ]
    packet_id = 0x02


class MCCSetCompression(MCCLoginPacket):
    fields = [
        ("Threshold", MCPVarInt, MCPVarInt(-1))
    ]
    packet_id = 0x03


class MCCLoginPluginRequest(MCCLoginPacket):
    fields = [
        ("MessageID", MCPVarInt, None),
        ("Channel", MCPIdentifier, None),
        ("Data", MCPBaseBytearray, None)
    ]
    packet_id = 0x04


# State 3
class MCCServerDifficulty(MCCPlayPacket):
    fields = [
        ("Difficulty", MCPUnsignedByte, None),
        ("Locked", MCPBoolean, MCPBoolean(False))
    ]
    packet_id = 0x0E


class MCCChatMessage(MCCPlayPacket):
    fields = [
        ("Data", MCPJSONTextComponent, None),
        ("Position", MCPByte, MCPByte(0)),      # 0: chat (chat box), 1: system message (chat box), 2: game info (above hotbar).
        ("Sender", MCPUUID, MCPUUID(0))
    ]
    packet_id = 0x0F


class MCCDeclareCommands(MCCPlayPacket):
    fields = [("Commands", MCPCommandGraph, None)]
    packet_id = 0x12


class MCCPluginMessage(MCCPlayPacket):
    fields = [
        ("Channel", MCPIdentifier, None),
        ("Data", MCPBaseBytearray, None)
    ]
    packet_id = 0x18


class MCCDisconnectPlay(MCCPlayPacket):
    fields = [("Reason", MCPJSONTextComponent, MCPJSONTextComponent("Disconnect"))]
    packet_id = 0x1A


class MCCUnloadChunk(MCCPlayPacket):
    fields = [
        ("X", MCPInt, None),
        ("Z", MCPInt, None)
    ]
    packet_id = 0x1D


class MCCChangeGameState(MCCPlayPacket):
    fields = [
        ("Reason", MCPUnsignedByte, None),
        ("Value", MCPFloat, None)
    ]
    packet_id = 0x1E


class MCCKeepAlive(MCCPlayPacket):
    fields = [
        ("ID", MCPLong, MCPLong(random.randint(-1 << 63, (1 << 63) - 1)))
    ]
    packet_id = 0x21


class _WorldDataPacketMixin:
    hm = {}
    light = {}

    @staticmethod
    def get_world_data(connect) -> tuple[int, int]:
        """用于获取世界数据, 以解析数据包

        Args:
            connect: 连接配置

        Return:
            世界高度, 世界最低y坐标
        """
        ...

    @classmethod
    def _get_hm(cls, world_data) -> MCPHeightMap:
        heightmap = cls.hm.get(world_data, None)
        if heightmap is None:
            cls.hm[world_data] = MCPHeightMap.set_world_data(world_data[0], world_data[1])
            heightmap = cls.hm[world_data]
        return heightmap

    @classmethod
    def _get_light(cls, world_data) -> MCPLightData:
        light = cls.light.get(world_data, None)
        if light is None:
            cls.light[world_data] = MCPLightData.set_world_data(world_data[0], world_data[1])
            light = cls.light[world_data]
        return light

    @classmethod
    def _get_world_data(cls, connect):
        world_data = cls.get_world_data(connect)
        if world_data is None:
            raise ValueError(f"请为 `{cls.__name__}` 设置正确的 `get_world_data` 方法")
        return world_data

    @classmethod
    def set_get_world_data(cls, func: Callable):
        """设置 用于获取世界数据的方法 的方法

        Args:
            func: 用于获取世界数据的函数, 无参数, 返回 tuple[int(世界高度), int(世界最低y坐标)]
        """
        cls.get_world_data = func


class MCCChunkDataAndUpdateLight(MCCPlayPacket, _WorldDataPacketMixin):
    fields = [
        ("X", MCPInt, None),
        ("Z", MCPInt, None),
        ("Heightmap", MCPHeightMap, None),                   # 0~1ms -> 300us
        ("Data", MCPChunkData, None),                        # 300~360ms -> 140~180ms -> 80~110ms -> 2ms -> 70us
        ("BlockEntities", MCPBlockEntities, MCPBlockEntities([])),
        # 尚未实现实体方块字段, 所以实体方块数量始终为0      (归档)实体方块字段已于 2026/7/23 获得完整实现
        ("TrustEdges", MCPBoolean, MCPBoolean(True)),
        ("LightData", MCPLightData, None)                    # 260~350ms -> 200~250ms -> 30~50ms -> 13~15ms -> 100us
    ]
    packet_id = 0x22
    # 500~600ms -> 460~540ms -> 400~440ms -> [0~1ms] -> 100~130ms -> 15ms~17ms -> 650us


    @classmethod
    def _packet_unpack(cls, config, data):
        # noinspection PyNoneFunctionAssignment
        world_data = cls._get_world_data(config)
        heightmap = cls._get_hm(world_data)
        light = cls._get_light(world_data)
        result = {}
        result["X"], offset = MCPInt.deserialize(data)
        result["Z"], l = MCPInt.deserialize(data, offset)
        offset += l
        # noinspection PyUnresolvedReferences
        result["Heightmap"], l = heightmap.deserialize(data, offset)
        offset += l
        result["Data"], l = MCPChunkData.deserialize(data, offset)
        offset += l
        result["BlockEntities"], l = MCPBlockEntities.deserialize(data, offset)
        offset += l
        result["TrustEdges"], l = MCPBoolean.deserialize(data, offset)
        offset += l
        result["LightData"] = light.deserialize(data, offset)[0]
        return result


class MCCUpdateLight(MCCPlayPacket, _WorldDataPacketMixin):
    fields = [
        ("X", MCPInt, None),
        ("Z", MCPInt, None),
        ("TrustEdges", MCPBoolean, MCPBoolean(True)),
        ("LightData", MCPLightData, None)
    ]
    packet_id = 0x25

    @classmethod
    def _packet_unpack(cls, connect, data: bytearray | bytes) -> dict:
        world_data = cls._get_world_data(connect)
        result = {}
        result["X"], offset = MCPInt.deserialize(data)
        result["Z"], l = MCPInt.deserialize(data, offset)
        offset += l
        result["TrustEdges"], l = MCPBoolean.deserialize(data, offset)
        offset += l
        result["LightData"] = cls._get_light(world_data).deserialize(data, offset)[0]
        return result


class MCCJoinGame(MCCPlayPacket):
    fields = [
        ("EID", MCPInt, None),
        ("IsHardcore", MCPBoolean, MCPBoolean(False)),
        ("Gamemode", MCPUnsignedByte, None),
        ("PreviousGamemode", MCPByte, MCPByte(-1)),
        ("DimensionNames", MCPIdentifierArray, None),
        ("DimensionCodec", TAGCompound, None),
        ("Dimension", TAGCompound, None),
        ("DimensionName", MCPIdentifier, None),
        ("HashedSeed", MCPLong, None),
        ("MaxPlayers", MCPVarInt, None),
        ("ViewDistance", MCPVarInt, None),
        ("SimulationDistance", MCPVarInt, None),
        ("ReducedDebugInfo", MCPBoolean, MCPBoolean(False)),
        ("EnableRespawnScreen", MCPBoolean, MCPBoolean(True)),
        ("IsDebug", MCPBoolean, MCPBoolean(False)),
        ("IsFlat", MCPBoolean, MCPBoolean(False))
    ]
    packet_id = 0x26


class MCCOpenBook(MCCPlayPacket):
    fields = [("Hand", MCPVarInt, MCPVarInt(0))]
    packet_id = 0x2D


class MCCPingPlay(MCCPlayPacket):
    fields = [("ID", MCPInt, None)]
    packet_id = 0x30


class MCCHeldItemChange(MCCPlayPacket):
    fields = [("Slot", MCPByte, None)]
    packet_id = 0x48


class MCCTimeUpdate(MCCPlayPacket):
    fields = [
        ("WorldAge", MCPLong, None),
        ("DayTime", MCPLong, None)
    ]
    packet_id = 0x59


# State 0
class MCSHandshake(MCSHandshakePacket):
    fields = [
        ("ProtocolVersion", MCPVarInt, None),
        ("ServerAddress", MCPString, None),
        ("ServerPort", MCPUnsignedShort, MCPUnsignedShort(25565)),
        ("NextState", MCPVarInt, None)
    ]
    packet_id = 0x00


class MCSLegacyServerListPing(MCSHandshakePacket):
    packet_id = 0xFE


# State 1
class MCSRequestStatus(MCSStatePacket):
    packet_id = 0x00


class MCSPingStatus(MCSStatePacket):
    fields = [("Time", MCPLong, lambda _: MCPLong(int(time.time())))]
    packet_id = 0x01


# State 2
class MCSLoginStart(MCSLoginPacket):
    fields = [("Username", MCPString, None)]
    packet_id = 0x00


class MCSEncryptionResponse(MCSLoginPacket):
    fields = [
        ("SharedSecret", MCPVarBaseBytearray, None),
        ("VerifyToken", MCPVarBaseBytearray, None)
    ]
    packet_id = 0x01


class MCSLoginPluginResponse(MCSLoginPacket):
    fields = [
        ("MessageID", MCPVarInt, None),
        ("Successful", MCPBoolean, None),
        ("Data", MCPBaseBytearray, None)
    ]
    packet_id = 0x02

    @classmethod
    def _packet_unpack(cls, config, data):
        result = {}
        offset = 0
        result["MessageID"], l = MCPVarInt.deserialize(data)
        offset += l
        result["Successful"], l = MCPBoolean.deserialize(data[offset:])
        offset += l
        if result["Successful"]:
            result["Data"], l = MCPBaseBytearray.deserialize(data[offset:])
        else:
            result["Data"] = MCPBaseBytearray(b'')
        return result


# State 3
class MCSTeleportConfirm(MCSPlayPacket):
    fields = [("TeleportID", MCPVarInt, None)]
    packet_id = 0x00


class MCSSetDifficulty(MCSPlayPacket):
    fields = [("NewDifficulty", MCPByte, None)]
    packet_id = 0x02


class MCSChatMessage(MCSPlayPacket):
    fields = [("Message", MCPString, None)]
    packet_id = 0x03


class MCSClientStatus(MCSPlayPacket):
    fields = [("ID", MCPVarInt, None)]
    packet_id = 0x04


class MCSClientSettings(MCSPlayPacket):
    fields = [
        ("Locale", MCPString, None),
        ("ViewDistance", MCPByte, None),
        ("ChatMode", MCPVarInt, None),
        ("ChatColors", MCPBoolean, None),
        ("DisplayedSkinParts", MCPUnsignedByte, None),
        ("MainHand", MCPVarInt, None),
        ("EnableTextFiltering", MCPBoolean, None),
        ("AllowServerListings", MCPBoolean, None)
    ]
    packet_id = 0x05


class MCSPluginMessage(MCSPlayPacket):
    fields = [
        ("Channel", MCPIdentifier, None),
        ("Data", MCPBaseBytearray, None)
    ]
    packet_id = 0x0A


class MCSKeepAlive(MCSPlayPacket):
    fields = [
        ("ID", MCPLong, None)
    ]
    packet_id = 0x0F


class MCSPlayerPosition(MCSPlayPacket):
    fields = [
        ("X", MCPDouble, None),
        ("Y", MCPDouble, None),
        ("Z", MCPDouble, None),
        ("OnGround", MCPBoolean, MCPBoolean(True))
    ]
    packet_id = 0x11


class MCSPlayerPositionAndRotation(MCSPlayPacket):
    fields = [
        ("X", MCPDouble, None),
        ("Y", MCPDouble, None),
        ("Z", MCPDouble, None),
        ("Yaw", MCPFloat, None),
        ("Pitch", MCPFloat, None),
        ("OnGround", MCPBoolean, MCPBoolean(True))
    ]
    packet_id = 0x12


class MCSPongPlay(MCSPlayPacket):
    fields = [("ID", MCPInt, None)]
    packet_id = 0x1D


# 已实现 39 个包
'''
packets = {
    # State 0   MCS(2/2)    MCC(0/0)
    (0, 0x00, 0): MCSHandshake,
    (0, 0xFE, 0): MCSLegacyServerListPing,

    # State 1   MCS(2/2)    MCC(2/2)
    (1, 0x00, 0): MCSRequestStatus,
    (1, 0x01, 0): MCSPingStatus,

    (1, 0x00, 1): MCCResponseStatus,
    (1, 0x01, 1): MCCPongStatus,

    # State 2   MCS(3/3)    MCC(5/5)
    (2, 0x00, 0): MCSLoginStart,
    (2, 0x01, 0): MCSEncryptionResponse,
    (2, 0x02, 0): MCSLoginPluginResponse,

    (2, 0x00, 1): MCCDisconnectLogin,
    (2, 0x01, 1): MCCEncryptionRequest,
    (2, 0x02, 1): MCCLoginSuccess,
    (2, 0x03, 1): MCCSetCompression,
    (2, 0x04, 1): MCCLoginPluginRequest,

    # State 3   MCS(10/48)    MCC(12/104)
    (3, 0x00, 0): MCSTeleportConfirm,
    (3, 0x02, 0): MCSSetDifficulty,
    (3, 0x03, 0): MCSChatMessage,
    (3, 0x04, 0): MCSClientStatus,
    (3, 0x05, 0): MCSClientSettings,
    (3, 0x0A, 0): MCSPluginMessage,
    (3, 0x0F, 0): MCSKeepAlive,
    (3, 0x11, 0): MCSPlayerPosition,
    (3, 0x12, 0): MCSPlayerPositionAndRotation,
    (3, 0x1D, 0): MCSPongPlay,

    (3, 0x0E, 1): MCCServerDifficulty,
    (3, 0x0F, 1): MCCChatMessage,
    (3, 0x12, 1): MCCDeclareCommands,
    (3, 0x18, 1): MCCPluginMessage,
    (3, 0x1A, 1): MCCDisconnectPlay,
    (3, 0x1D, 1): MCCUnloadChunk,
    (3, 0x21, 1): MCCKeepAlive,
    (3, 0x22, 1): MCCChunkDataAndUpdateLight,
    (3, 0x25, 1): MCCUpdateLight,
    (3, 0x26, 1): MCCJoinGame,
    (3, 0x2D, 1): MCCOpenBook,
    (3, 0x30, 1): MCCPingPlay,
    (3, 0x48, 1): MCCHeldItemChange,
    (3, 0x59, 1): MCCTimeUpdate,
}
'''
# packets: dict[tuple[int, int, int], type[MCPacket] | None]
# {(状态, 数据包ID, 数据包接收方): 数据包类, ...}
# 数据包接收方: 0表示服务端接收(C->S), 1表示客户端接收(S->C)

# 数据包类命名规则: MC + 数据包接收方(S/C) + 数据包在mcwiki中的名称 + 状态名(可选, 在数据包名称有歧义时需加), 使用双驼峰命名法
# 数据包字段命名规则: 使用mcwiki中的字段名(可略作修改), 使用双驼峰命名法, 只能使用[A-Za-z_]内的字符
# 数据包字段匹配规则: 忽略空白字符, 大小写不敏感


__all__ = [
    'MCCResponseStatus',
    'MCCPongStatus',
    'MCCDisconnectLogin',
    'MCCEncryptionRequest',
    'MCCLoginSuccess',
    'MCCSetCompression',
    'MCCLoginPluginRequest',
    'MCCServerDifficulty',
    'MCCChatMessage',
    'MCCDeclareCommands',
    'MCCPluginMessage',
    'MCCDisconnectPlay',
    'MCCUnloadChunk',
    'MCCChangeGameState',
    'MCCKeepAlive',
    'MCCChunkDataAndUpdateLight',
    'MCCUpdateLight',
    'MCCJoinGame',
    'MCCOpenBook',
    'MCCPingPlay',
    'MCCHeldItemChange',
    'MCCTimeUpdate',
    'MCSHandshake',
    'MCSLegacyServerListPing',
    'MCSRequestStatus',
    'MCSPingStatus',
    'MCSLoginStart',
    'MCSEncryptionResponse',
    'MCSLoginPluginResponse',
    'MCSTeleportConfirm',
    'MCSSetDifficulty',
    'MCSChatMessage',
    'MCSClientStatus',
    'MCSClientSettings',
    'MCSPluginMessage',
    'MCSKeepAlive',
    'MCSPlayerPosition',
    'MCSPlayerPositionAndRotation',
    'MCSPongPlay',

    'MCPacket',
    'MCCPacket',
    'MCSPacket',
    'MCCStatePacket',
    'MCCLoginPacket',
    'MCCPlayPacket',
    'MCCConfigurationPacket',
    'MCSHandshakePacket',
    'MCSStatePacket',
    'MCSLoginPacket',
    'MCSPlayPacket',
    'MCSConfigurationPacket',
]
