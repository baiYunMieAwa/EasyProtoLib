import pytest

from easyprotolib.gameobjects import (
    MCCommandRoot, MCCommandNode, MCCommandLiteralNode,
    MCCommandIntNode, MCCommandStringNode,
    MCCommandGraph,
)
from easyprotolib.datatypes import MCPCommandGraph


def test_simple_literal():
    root = MCCommandRoot()
    root.add_child(MCCommandLiteralNode("test"))
    data = MCCommandGraph(root).get_graph().serialize()
    assert len(data) > 0


def test_node_with_args():
    root = MCCommandRoot()
    cmd = MCCommandLiteralNode("count")
    cmd.add_child(MCCommandIntNode("num", min=0, max=100))
    root.add_child(cmd)
    data = MCCommandGraph(root).get_graph().serialize()
    assert len(data) > 0
    # 反序列化不抛错
    MCPCommandGraph.deserialize(data)


def test_string_node():
    root = MCCommandRoot()
    cmd = MCCommandLiteralNode("eval")
    cmd.add_child(MCCommandStringNode("code", mode=1))
    root.add_child(cmd)
    data = MCCommandGraph(root).get_graph().serialize()
    assert len(data) > 0


def test_root_cannot_be_child():
    root = MCCommandRoot()
    with pytest.raises(ValueError):
        root.add_child(MCCommandNode("", 0))   # 根节点不能作为子节点
