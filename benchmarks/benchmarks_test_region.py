from easyprotolib.gameobjects.region import MCRegion
from easyprotolib.gameobjects.dimension import MCDimension
from easyprotolib.net import MCNetConnect2Server, STATE_PLAY
from timing import *
import gc
import benchmarks_test_head

gc.disable()

world = MCDimension(384, -64)

try:
    with Timing("区域初始化"):
        region = MCRegion("tests/r.0.0.mca", world)
except FileNotFoundError:
    with Timing("区域初始化"):
        region = MCRegion("../tests/r.0.0.mca", world)

chunk = None

with Timing("区域加载") as t:           # 共556个区块
    chunk_number = 0
    for i in region:
        if i is not None:
            chunk_number += 1
            if chunk_number == 1:
                chunk = i
    t.number = chunk_number

print(f"区块数量: {chunk_number}")

assert chunk is not None, "请选择包含完整区块的区域文件作为测试数据, 以进行更多基准测试"
connect = MCNetConnect2Server(STATE_PLAY)

with Timing("区块序列化A"):
    packet = chunk.get_packet_with_light()
    data = connect.pack(packet)

with Timing("修改区块"):
    chunk.set_block((0, 0, 0), 0)

with Timing("区块序列化B"):
    packet = chunk.get_packet_with_light()
    data = connect.pack(packet)
