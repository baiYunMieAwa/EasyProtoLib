from easyprotolib.map import MCPacketMap, MCConnectMap
from easyprotolib.data_packet import MCSHandshake, MCCResponseStatus


def test_connect_map_unique_ids():
    ids = [MCConnectMap.get_new_id() for _ in range(10)]
    assert ids == sorted(ids)
    assert len(set(ids)) == 10


def test_packet_map_lookup():
    assert MCPacketMap.get(0, 0x00, 0) == MCSHandshake
    assert MCPacketMap.get(1, 0x00, 1) == MCCResponseStatus
    assert MCPacketMap.get(99, 0x99, 1) is None
    assert MCPacketMap.get(0, 0x00, 1) is None
