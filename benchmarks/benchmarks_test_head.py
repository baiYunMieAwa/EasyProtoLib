import types
import json

from easyprotolib.gameobjects import MCBlock, IS_AIR, IS_FULL_BLOCK, MCBiome, MCID

try:
    with open("tests/blocks.json", "r") as f:
        data: dict[str, dict[str, list | dict]] = json.loads(f.read())
except FileNotFoundError:
    with open("../tests/blocks.json", "r") as f:
        data: dict[str, dict[str, list | dict]] = json.loads(f.read())

for block in data:
    def exec_body(namespace):
        namespace["mcid"] = block
        states = data[block]["states"]
        if len(states) == 1:
            namespace["protocol_id"] = states[0]["id"]
        else:
            namespace["protocol_data"] = states
        if "_air" in block or block == "minecraft:air":
            namespace["block_type"] = IS_AIR
        else:
            namespace["block_type"] = IS_FULL_BLOCK

    MyClass = types.new_class(
        block.split(":")[1].title().replace("_", ""),
        bases=(MCBlock,),
        exec_body=exec_body,  # 用来填充 namespace
    )


class WindsweptForest(MCBiome):
    protocol_id = 0
    mcid = MCID("minecraft:windswept_forest")


class DripstoneCaves(MCBiome):
    protocol_id = 1
    mcid = MCID("minecraft:dripstone_caves")


class BirchForest(MCBiome):
    protocol_id = 2
    mcid = MCID("minecraft:birch_forest")


class LushCaves(MCBiome):
    protocol_id = 3
    mcid = MCID("minecraft:lush_caves")


class River(MCBiome):
    protocol_id = 4
    mcid = MCID("minecraft:river")


class OldGrowthBirchForest(MCBiome):
    protocol_id = 5
    mcid = MCID("minecraft:old_growth_birch_forest")


class SparseJungle(MCBiome):
    protocol_id = 6
    mcid = MCID("minecraft:sparse_jungle")


class Jungle(MCBiome):
    protocol_id = 7
    mcid = MCID("minecraft:jungle")


class Swamp(MCBiome):
    protocol_id = 8
    mcid = MCID("minecraft:swamp")


class Plains(MCBiome):
    protocol_id = 9
    mcid = MCID("minecraft:plains")
