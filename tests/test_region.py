from easyprotolib.gameobjects.region import MCRegion
from easyprotolib.gameobjects.dimension import MCDimension


def test_region_init():
    world = MCDimension(384, -64)
    MCRegion("tests/r.0.0.mca", world)
