import ast
from pathlib import Path


def test_mcp_server_exposes_required_typed_tool_functions():
    source_path = Path("mcp-servers/alarm-management/server.py")
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    tools = {}
    for node in tree.body:
        if isinstance(node, ast.AsyncFunctionDef) and any(
            isinstance(decorator, ast.Call)
            and isinstance(decorator.func, ast.Attribute)
            and decorator.func.attr == "tool"
            for decorator in node.decorator_list
        ):
            tools[node.name] = node

    required = {
        "search_assets",
        "get_asset_metadata",
        "get_alarms",
        "get_alarm_summary",
        "get_alarm_trends",
        "correlate_alarms",
        "score_alarm_priority",
        "get_operator_recommendations",
    }
    assert required <= tools.keys()
    for name in required:
        function = tools[name]
        assert function.returns is not None, f"{name} should declare its output type"
        for argument in function.args.args:
            if argument.arg != "self":
                assert argument.annotation is not None, f"{name}.{argument.arg} should be typed"


def test_mcp_server_uses_streamable_http_and_api_error_mapping():
    source = Path("mcp-servers/alarm-management/server.py").read_text(encoding="utf-8")
    assert 'mcp.run(transport="streamable-http")' in source
    assert "Alarm Management API request failed" in source
    assert "ALARM_API_TOKEN" in source
