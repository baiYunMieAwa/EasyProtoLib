from easyprotolib.datatypes import (
    MCPNBT, TAGEnd, TAGByte, TAGShort, TAGInt, TAGLong, TAGFloat, TAGDouble,
    TAGByteArray, TAGString, TAGList, TAGCompound, TAGIntArray, TAGLongArray,
)


def roundtrip(tag):
    data = tag.serialize()
    result, length = MCPNBT.deserialize(data)
    assert length == len(data), f"{tag} 长度解析错误"
    return result


def test_TAGByte():
    result = roundtrip(TAGByte("b", -1))
    assert result[0] == TAGByte and result[1] == "b" and result[2] == -1


def test_TAGShort():
    result = roundtrip(TAGShort("s", -1000))
    assert result[0] == TAGShort and result[2] == -1000


def test_TAGInt():
    result = roundtrip(TAGInt("i", 2147483647))
    assert result[0] == TAGInt and result[2] == 2147483647


def test_TAGLong():
    result = roundtrip(TAGLong("l", -(1 << 63)))
    assert result[0] == TAGLong and result[2] == -(1 << 63)


def test_TAGFloat():
    result = roundtrip(TAGFloat("f", 3.5))
    assert result[0] == TAGFloat and result[2] == 3.5


def test_TAGDouble():
    value = 3.141592653589793
    result = roundtrip(TAGDouble("d", value))
    assert result[0] == TAGDouble and result[2] == value


def test_TAGString():
    result = roundtrip(TAGString("str", "hello 你好 🍎"))
    assert result[0] == TAGString and result[2] == "hello 你好 🍎"


def test_TAGByteArray():
    values = [1, 2, 3, -1, -128, 127]
    result = roundtrip(TAGByteArray("ba", values))
    assert result[0] == TAGByteArray and result[2] == values


def test_TAGIntArray():
    values = [1, -1, 2147483647, -2147483648]
    result = roundtrip(TAGIntArray("ia", values))
    assert result[0] == TAGIntArray and result[2] == values


def test_TAGLongArray():
    values = [1, -1, 1 << 62, -(1 << 62)]
    result = roundtrip(TAGLongArray("la", values))
    assert result[0] == TAGLongArray and result[2] == values


def test_TAGList():
    tag = TAGList("l", [TAGInt("", 1), TAGInt("", 2), TAGInt("", 3)])
    result = roundtrip(tag)
    assert result[0] == TAGList
    assert [t.data for t in result[2]] == [1, 2, 3]


def test_TAGList_empty():
    result = roundtrip(TAGList("l", []))
    assert result[0] == TAGList and result[2] == []


def test_TAGCompound():
    tag = TAGCompound("", [
        TAGInt("i", 5),
        TAGString("s", "hi"),
        TAGByte("b", 3),
    ])
    result = roundtrip(tag)
    assert result[0] == TAGCompound
    assert {t.name: t.data for t in result[2]} == {"i": 5, "s": "hi", "b": 3}


def test_TAGCompound_nested():
    tag = TAGCompound("root", [TAGCompound("sub", [TAGInt("x", 1)])])
    result = roundtrip(tag)
    sub = result[2][0]
    assert sub.name == "sub" and sub.data[0].name == "x" and sub.data[0].data == 1


def test_TAGEnd():
    assert bytes(TAGEnd().serialize()) == b"\x00"
