import pytest

from easyprotolib.net import (
    MCNetConnect2Server, MCNetConnect2Client,
    STATE_HANDSHAKE, STATE_STATE, STATE_PLAY, SIDE_CLIENT,
)
from easyprotolib.data_packet import (
    MCSHandshake, MCCResponseStatus, MCCKeepAlive, MCCChatMessage,
)
from easyprotolib.err import MCPacketNotFound


def test_connect_default_state():
    c = MCNetConnect2Server()
    assert c.state == STATE_HANDSHAKE
    assert c.direction == SIDE_CLIENT
    assert c.compression_threshold == -1


def test_connect_set_state():
    c = MCNetConnect2Server()
    c.set_state(STATE_PLAY)
    assert c.state == STATE_PLAY


def test_pack_unpack_handshake():
    sender = MCNetConnect2Server()
    receiver = MCNetConnect2Client()
    packet = MCSHandshake(ProtocolVersion=758, ServerAddress="localhost", NextState=2)
    data = sender.pack(packet)
    result = receiver._unpack(data)
    assert result["packet"] == MCSHandshake
    assert result["length"] == len(data)
    assert result["result"]["ProtocolVersion"] == 758
    assert result["result"]["ServerAddress"] == "localhost"
    assert result["result"]["ServerPort"] == 25565   # 默认值
    assert result["result"]["NextState"] == 2


def test_pack_with_snake_case():
    sender = MCNetConnect2Server()
    receiver = MCNetConnect2Client()
    packet = MCSHandshake(protocol_version=758, server_address="a", next_state=1)
    data = sender.pack(packet)
    assert receiver._unpack(data)["result"]["ProtocolVersion"] == 758


def test_pack_unpack_status():
    sender = MCNetConnect2Client(STATE_STATE)
    receiver = MCNetConnect2Server(STATE_STATE)
    packet = MCCResponseStatus(Response={"version": {"name": "1.18.2", "protocol": 758}})
    data = sender.pack(packet)
    result = receiver._unpack(data)
    assert result["packet"] == MCCResponseStatus
    assert result["result"]["Response"]["version"]["protocol"] == 758


def test_pack_unpack_keepalive():
    sender = MCNetConnect2Client(STATE_PLAY)
    receiver = MCNetConnect2Server(STATE_PLAY)
    packet = MCCKeepAlive(ID=1234567890123)
    data = sender.pack(packet)
    result = receiver._unpack(data)
    assert result["packet"] == MCCKeepAlive
    assert result["result"]["ID"] == 1234567890123


def test_pack_compression_small():
    sender = MCNetConnect2Client(STATE_PLAY)
    sender.set_compression(100)
    sender._debug = True
    receiver = MCNetConnect2Server(STATE_PLAY)
    receiver.set_compression(100)
    packet = MCCKeepAlive(ID=1)
    data = sender.pack(packet)
    result = receiver._unpack(data)
    assert result["packet"] == MCCKeepAlive
    assert result["result"]["ID"] == 1


def test_pack_compression_large():
    sender = MCNetConnect2Client(STATE_PLAY)
    sender.set_compression(10)
    sender._debug = True
    receiver = MCNetConnect2Server(STATE_PLAY)
    receiver.set_compression(10)
    packet = MCCChatMessage(Data={"text": "x" * 1000})
    data = sender.pack(packet)
    result = receiver._unpack(data)
    assert result["packet"] == MCCChatMessage
    assert result["result"]["Data"]["text"] == "x" * 1000


def test_unpack_incomplete():
    c = MCNetConnect2Client(STATE_PLAY)
    assert c._unpack(b"") is None
    # 长度字节标称 10，但只给了 3 字节
    assert c._unpack(b"\x0a\x00\x00") is None


def test_unpack_unknown_packet():
    c = MCNetConnect2Server()   # handshake 状态下，没有 S2C 包
    with pytest.raises(MCPacketNotFound):
        c._unpack(b"\x01\x00")


def test_add_data_buffering():
    sender = MCNetConnect2Client(STATE_PLAY)
    receiver = MCNetConnect2Server(STATE_PLAY)
    pkt = MCCKeepAlive(ID=42)
    data = sender.pack(pkt)
    half = len(data) // 2
    receiver.add_data(data[:half])
    assert receiver.packets == []
    receiver.add_data(data[half:])
    assert len(receiver.packets) == 1
    assert receiver.packets[0]["result"]["ID"] == 42
