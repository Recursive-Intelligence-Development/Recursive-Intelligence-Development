import pytest
from itertools import count

from rid.tools import (
    ToolCall,
    ToolNotFoundError,
    ToolRegistry,
    ToolSpec,
    ToolValidationError,
)


def registry():
    tools = ToolRegistry(max_calls=2)
    tools.register(ToolSpec(
        name="search",
        description="Search for a query.",
        function=lambda query, limit=3: {"query": query, "limit": limit},
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "minLength": 1, "maxLength": 200},
                "limit": {"type": "integer", "minimum": 1, "maximum": 5},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    ))
    return tools


def test_tool_description_is_provider_neutral_function_schema():
    described = registry().describe()
    assert described[0]["type"] == "function"
    assert described[0]["function"]["name"] == "search"
    assert described[0]["function"]["parameters"]["required"] == ["query"]


def test_execute_mapping_and_json_arguments():
    tools = registry()
    result = tools.execute({
        "id": "call-1",
        "type": "function",
        "function": {"name": "search", "arguments": '{"query":"RID","limit":2}'},
    })
    assert result.ok
    assert result.call_id == "call-1"
    assert result.output == {"query": "RID", "limit": 2}


def test_default_argument_is_supported():
    result = registry().execute(ToolCall("search", {"query": "RID"}))
    assert result.output == {"query": "RID", "limit": 3}


@pytest.mark.parametrize("arguments", [
    {"limit": 2},
    {"query": ""},
    {"query": "RID", "limit": 9},
    {"query": "RID", "extra": True},
    ["RID"],
])
def test_invalid_arguments_are_rejected(arguments):
    with pytest.raises(ToolValidationError):
        registry().execute(ToolCall("search", arguments))


def test_invalid_json_is_rejected():
    with pytest.raises(ToolValidationError):
        registry().execute(ToolCall("search", "{bad"))


def test_unknown_tool_is_rejected():
    with pytest.raises(ToolNotFoundError):
        registry().execute(ToolCall("shell", {}))


def test_tool_exception_is_returned_as_failure():
    tools = ToolRegistry()
    tools.register(ToolSpec(
        "broken", lambda: (_ for _ in ()).throw(RuntimeError("offline")),
    ))
    result = tools.execute(ToolCall("broken", {}))
    assert not result.ok
    assert "RuntimeError: offline" == result.error


def test_batch_is_bounded_and_ordered():
    tools = registry()
    results = tools.execute_many([
        ToolCall("search", {"query": "first"}),
        ToolCall("search", {"query": "second"}),
    ])
    assert [item.output["query"] for item in results] == ["first", "second"]
    with pytest.raises(ToolValidationError):
        tools.execute_many([ToolCall("search", {"query": str(i)}) for i in range(3)])
    with pytest.raises(ToolValidationError):
        tools.execute_many(ToolCall("search", {"query": str(i)}) for i in count())


def test_duplicate_registration_is_rejected():
    tools = registry()
    with pytest.raises(ValueError):
        tools.register(ToolSpec("search", lambda query: query))


def test_public_namespace_and_v3_compatibility_reexport():
    from rid import ToolRegistry as PublicRegistry
    from rid_v3.tools import ToolRegistry as CompatibilityRegistry

    assert PublicRegistry is ToolRegistry
    assert CompatibilityRegistry is ToolRegistry
