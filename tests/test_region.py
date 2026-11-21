from easyprotolib.gameobjects.region import MCRegion
from easyprotolib.gameobjects.world import MCWorld


def test_region_init():
    world = MCWorld(384, -64)
    MCRegion("tests/r.0.0.mca", world)
