# RIDPy function-tool execution API

RIDPy 3.1 adds a provider-neutral, explicit function-tool execution layer.
It lets an application expose a bounded allowlist of trusted Python functions
to a model or agent, publish their JSON Schema descriptions, validate proposed
arguments, and execute calls without using `eval`, dynamic imports, or
generated Python source.

## Define and execute a tool

```python
from rid.tools import ToolRegistry, ToolSpec

registry = ToolRegistry(max_calls=4)
registry.register(ToolSpec(
    name="web_search",
    description="Search the web for current information.",
    function=my_web_search,
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "minLength": 1, "maxLength": 200}
        },
        "required": ["query"],
        "additionalProperties": False,
    },
))

# Provider-neutral function declaration suitable for a model prompt/API adapter.
tool_definitions = registry.describe()

# A model adapter parses its structured function-call output and passes it here.
result = registry.execute({
    "id": "call-1",
    "type": "function",
    "function": {"name": "web_search", "arguments": '{"query":"RIDPy"}'},
})
if result.ok:
    print(result.output)
else:
    print(result.error)
```

## Security and execution contract

- Only explicitly registered callables can run.
- Arguments must be JSON objects and are validated against the supported JSON
  Schema subset: object properties, required fields, additional-properties
  policy, primitive types, enum, string lengths, numeric bounds, and array
  item schemas.
- Batch dispatch is bounded by `max_calls` and preserves call order.
- Function exceptions become failed `ToolResult` values; schema errors and
  unknown tool names raise typed errors.
- The registry does not use `eval`, execute model-generated source, or
  implicitly import functions.
- Registered functions are trusted application code. Argument validation is
  not a Python sandbox, process isolation, network policy, or execution
  timeout. Applications must implement their own timeouts, credentials,
  rate limits, and side-effect authorization.

The public import path is `rid.tools`; `rid_v3.tools` remains a compatibility re-export for existing V3 users. The web-search implementation is an application integration, not an intrinsic
network capability of the tensor/autodiff runtime. RID-GPT will register a
search adapter as a tool and keep provider credentials outside source control.
