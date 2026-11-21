from easyprotolib.gameobjects.region import MCRegion
from easyprotolib.gameobjects.world import MCWorld
from timing import *
import gc

gc.disable()


world = MCWorld(384, -64)

with Timing("加载区域") as t:           # 共556个区块
    region = MCRegion("r.0.0.mca", world)
    chunk_number = 0
    for i in region:
        if i is not None:
            chunk_number += 1
    t.number = chunk_number

print(f"区块数量: {chunk_number}")
