import pytest
from ast import literal_eval
from easyprotolib.datatypes import MCPObject, MCPBoolean, MCPByte, MCPUnsignedByte, MCPShort, MCPUnsignedShort, MCPInt, MCPLong
from easyprotolib.datatypes import (
    MCPVarInt, MCPVarLong, MCPFloat, MCPDouble, MCPString, MCPIdentifier,
    MCPPosition, MCPJSONTextComponent, MCPUUID, MCPBaseBytearray,
    MCPVarBaseBytearray, MCPAngle,
)
import uuid


def load_test_cases(name: str) -> list[tuple[..., bytearray]]:
    with open(f"tests/{name}", "r", encoding="utf-8") as f:
        return [(i[0], bytearray(i[1])) for i in literal_eval(f.read())]


mc_boolean_tests = \
[
    (True,  bytearray(b'\x01')),
    (False, bytearray(b'\x00')),
]

mc_byte_tests = load_test_cases("mc_byte_cases.py")[:256]
mc_unsignedbyte_tests = load_test_cases("mc_unsignedbyte_cases.py")[:256]
mc_short_tests = load_test_cases("mc_short_cases.py")[:256]
mc_unsignedshort_tests = load_test_cases("mc_unsignedshort_cases.py")[:256]
mc_int_tests = load_test_cases("mc_int_cases.py")[:256]
mc_long_tests = load_test_cases("mc_long_cases.py")[:256]


def _test_MCObject(mc_object: type[MCPObject], data, expected: bytearray):
    actual1 = mc_object(data).serialize()
    actual2 = mc_object.fast_serialize(data)
    parsed_data = mc_object.deserialize(actual1)

    assert actual1 == expected
    assert actual2 == expected
    assert parsed_data == (data, len(actual1))


@pytest.mark.parametrize("data, expected", mc_boolean_tests)
def test_MCBoolean(data: bool, expected: bytearray):
    _test_MCObject(MCPBoolean, data, expected)


@pytest.mark.parametrize("data, expected", mc_byte_tests)
def test_MCByte(data: int, expected: bytearray):
    _test_MCObject(MCPByte, data, expected)

@pytest.mark.parametrize("data, expected", mc_unsignedbyte_tests)
def test_MCUnsignedByte(data: int, expected: bytearray):
    _test_MCObject(MCPUnsignedByte, data, expected)

@pytest.mark.parametrize("data, expected", mc_short_tests)
def test_MCShort(data: int, expected: bytearray):
    _test_MCObject(MCPShort, data, expected)

@pytest.mark.parametrize("data, expected", mc_unsignedshort_tests)
def test_MCUnsignedShort(data: int, expected: bytearray):
    _test_MCObject(MCPUnsignedShort, data, expected)

@pytest.mark.parametrize("data, expected", mc_int_tests)
def test_MCInt(data: int, expected: bytearray):
    _test_MCObject(MCPInt, data, expected)

@pytest.mark.parametrize("data, expected", mc_long_tests)
def test_MCLong(data: int, expected: bytearray):
    _test_MCObject(MCPLong, data, expected)


_VARINT_CASES = [
    0, 1, 2, 127, 128, 255, 256, 16383, 16384, 2097151, 2097152,
    2147483647, -1, -2, -128, -2147483648,
]


@pytest.mark.parametrize("value", _VARINT_CASES)
def test_MCPVarInt(value):
    obj = MCPVarInt(value)
    actual = obj.serialize()
    expected = MCPVarInt.fast_serialize(value)
    parsed, length = MCPVarInt.deserialize(actual)
    assert actual == expected
    assert parsed == value
    assert length == len(actual)
    assert MCPVarInt.get_length(actual) == len(actual)


_VARLONG_CASES = [
    0, 1, 127, 128, 9223372036854775807, -1, -9223372036854775808,
]


@pytest.mark.parametrize("value", _VARLONG_CASES)
def test_MCPVarLong(value):
    actual = MCPVarLong.fast_serialize(value)
    parsed, length = MCPVarLong.deserialize(actual)
    assert parsed == value
    assert length == len(actual)
    assert MCPVarLong.get_length(actual) == len(actual)
    assert MCPVarLong(value).serialize() == actual


@pytest.mark.parametrize("value", [0.0, 1.0, -1.0, 0.5, 1234.5678, -2.5e10])
def test_MCPFloat(value):
    actual = MCPFloat.fast_serialize(value)
    assert len(actual) == 4
    parsed, length = MCPFloat.deserialize(actual)
    assert length == 4
    # 精度问题，比较二次序列化
    assert MCPFloat.fast_serialize(parsed) == actual
    assert MCPFloat(value).serialize() == actual


@pytest.mark.parametrize("value", [0.0, 1.0, -1.0, 0.5, 1234.5678, -2.5e10, 3.141592653589793])
def test_MCPDouble(value):
    actual = MCPDouble.fast_serialize(value)
    assert len(actual) == 8
    parsed, length = MCPDouble.deserialize(actual)
    assert parsed == value
    assert length == 8


@pytest.mark.parametrize("value", ["", "a", "hello", "你好", "a" * 100, "多字节字符串🍎"])
def test_MCPString(value):
    actual = MCPString.fast_serialize(value)
    parsed, length = MCPString.deserialize(actual)
    assert parsed == value
    assert length == len(actual)
    assert MCPString.get_length(actual) == len(actual)
    assert MCPString(value).serialize() == actual


def test_MCPIdentifier():
    assert MCPIdentifier("stone").data == "minecraft:stone"
    assert MCPIdentifier("foo:bar").data == "foo:bar"
    with pytest.raises(ValueError):
        MCPIdentifier("a:b:c")


@pytest.mark.parametrize("pos", [(0, 0, 0), (1, 2, 3), (-1, -2, -3), (100000, 255, -100000)])
def test_MCPPosition(pos: tuple[int, int, int]):
    obj = MCPPosition(pos)
    actual = obj.serialize()
    assert len(actual) == 8
    parsed, length = MCPPosition.deserialize(actual)
    assert parsed == pos
    assert length == 8


def test_MCPJSONTextComponent_dict():
    obj = MCPJSONTextComponent({"text": "hi", "color": "red"})
    actual = obj.serialize()
    parsed, length = MCPJSONTextComponent.deserialize(actual)
    assert parsed == {"text": "hi", "color": "red"}
    assert length == len(actual)


def test_MCPJSONTextComponent_str():
    obj = MCPJSONTextComponent('hi"there')
    actual = obj.serialize()
    parsed, length = MCPJSONTextComponent.deserialize(actual)
    assert parsed == 'hi"there'
    assert length == len(actual)


@pytest.mark.parametrize("value", [
    "00000000-0000-0000-0000-000000000000",
    "12345678-1234-5678-1234-567812345678",
])
def test_MCPUUID(value):
    expected = uuid.UUID(value)
    actual = MCPUUID(value).serialize()
    assert len(actual) == 16
    parsed, length = MCPUUID.deserialize(actual)
    assert parsed == expected
    assert length == 16
    assert MCPUUID.fast_serialize(value) == actual


@pytest.mark.parametrize("value", [b"", b"abc", bytes(range(256))])
def test_MCPBaseBytearray(value):
    actual = MCPBaseBytearray(value).serialize()
    assert bytes(actual) == value
    parsed, length = MCPBaseBytearray.deserialize(actual)
    assert bytes(parsed) == value
    assert length == len(value)


@pytest.mark.parametrize("value", [b"", b"abc", bytes(range(256))])
def test_MCPVarBaseBytearray(value):
    actual = MCPVarBaseBytearray(value).serialize()
    assert MCPVarBaseBytearray.fast_serialize(value) == actual
    parsed, length = MCPVarBaseBytearray.deserialize(actual)
    assert bytes(parsed) == value
    assert length == len(actual)
    assert MCPVarBaseBytearray.get_length(actual) == len(actual)


@pytest.mark.parametrize("deg", [0, 45, 90, 180, 270, 359])
def test_MCPAngle(deg):
    actual = MCPAngle.fast_serialize(deg)
    assert len(actual) == 1
    parsed, length = MCPAngle.deserialize(actual)
    assert abs(parsed - deg) <= MCPAngle(1).data if False else abs(parsed - deg) < 1.5
    assert length == 1
