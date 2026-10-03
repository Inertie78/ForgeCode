# Models Module Documentation — ForgeCode

## Overview

The `models/` package provides the complete abstraction layer for LLM backends in ForgeCode.

It standardizes:

- text completion
- streaming generation
- embeddings
- tool calling
- structured outputs
- backend switching
- model fallback handling

The architecture supports multiple providers through a unified async interface.

---

# Module Structure

```text
models/
├── base.py
├── llama_cpp_model.py
├── model_manager.py
├── ollama_model.py
├── transformers_model.py
└── vllm_model.py
```

---

# Global Architecture

```text
Application
    ↓
ModelManager
    ↓
BaseLLM Interface
    ↓
Backend Implementation
    ├── Ollama
    ├── llama.cpp
    ├── Transformers
    └── vLLM
```

---

# `models/base.py`

## Purpose

Defines:

- common model interfaces
- request/response schemas
- tool calling structures
- embeddings schemas
- backend abstraction layer

This is the foundation of the entire LLM system.

---

# Data Models

---

# `ToolSchema`

```python
class ToolSchema(BaseModel)
```

Describes a callable tool exposed to the LLM.

---

## Fields

| Field | Type | Description |
|---|---|---|
| `name` | `str` | Tool name |
| `description` | `Optional[str]` | Tool description |
| `parameters` | `Dict[str, Any]` | JSON schema parameters |

---

## Example

```python
ToolSchema(
    name="search_web",
    description="Search the internet",
    parameters={
        "query": {"type": "string"}
    }
)
```

---

# `ToolCall`

```python
class ToolCall(BaseModel)
```

Represents a tool invocation requested by the model.

---

## Fields

| Field | Type |
|---|---|
| `name` | `str` |
| `arguments` | `Dict[str, Any]` |

---

# `LLMConfig`

```python
class LLMConfig(BaseModel)
```

Configuration shared across all model backends.

---

# Fields

| Field | Type | Default |
|---|---|---|
| `model_name` | `str` | required |
| `temperature` | `float` | `0.2` |
| `max_tokens` | `int` | `512` |
| `top_p` | `float` | `0.95` |
| `stop` | `Optional[List[str]]` | `None` |
| `extra` | `Dict[str, Any]` | `{}` |

---

# `extra`

Backend-specific parameters.

Examples:

```python
{
    "model_path": "...",
    "n_threads": 8
}
```

---

# `CompletionRequest`

```python
class CompletionRequest(BaseModel)
```

Unified text generation request.

---

# Fields

| Field | Type |
|---|---|
| `system_prompt` | `Optional[str]` |
| `messages` | `List[Dict[str, str]]` |
| `tools` | `Optional[List[ToolSchema]]` |
| `tool_choice` | `Optional[str]` |
| `config` | `LLMConfig` |

---

# Message Format

```python
[
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "..."}
]
```

---

# Tool Choice Modes

| Value | Meaning |
|---|---|
| `"auto"` | Model chooses |
| `"none"` | Disable tools |
| `"tool_name"` | Force tool |

---

# `CompletionResponse`

```python
class CompletionResponse(BaseModel)
```

Standardized generation output.

---

# Fields

| Field | Type |
|---|---|
| `text` | `str` |
| `tool_calls` | `List[ToolCall]` |
| `raw` | `Any` |

---

# `raw`

Contains backend-native response object.

Useful for:

- debugging
- telemetry
- advanced metadata

---

# `EmbeddingsRequest`

```python
class EmbeddingsRequest(BaseModel)
```

Embedding generation request.

---

# Fields

| Field | Type |
|---|---|
| `texts` | `List[str]` |
| `config` | `LLMConfig` |

---

# `EmbeddingsResponse`

```python
class EmbeddingsResponse(BaseModel)
```

Embedding generation response.

---

# Fields

| Field | Type |
|---|---|
| `embeddings` | `List[List[float]]` |
| `raw` | `Any` |

---

# `BaseLLM`

```python
class BaseLLM(abc.ABC)
```

Abstract base class for all LLM backends.

---

# Responsibilities

Defines unified APIs for:

- completion
- streaming
- embeddings
- structured parsing
- tool handling

---

# Constructor

```python
def __init__(self, config: LLMConfig)
```

Stores backend configuration.

---

# Completion API

---

# `complete()`

```python
async def complete(
    request: CompletionRequest
) -> CompletionResponse
```

Non-streaming generation.

Must be implemented by all backends.

---

# `stream_completion()`

```python
async def stream_completion(
    request
) -> AsyncIterator[str]
```

Streaming token/chunk generation.

---

# Embeddings API

---

# `embed()`

```python
async def embed(
    request: EmbeddingsRequest
) -> EmbeddingsResponse
```

Generates vector embeddings.

---

# Structured Outputs

---

# `parse_structured()`

```python
async def parse_structured(
    response,
    model
)
```

Parses model output into a Pydantic model.

---

# Workflow

```text
Response text
    ↓
JSON parse
    ↓
Pydantic validation
```

---

# Example

```python
result = await llm.parse_structured(response, MySchema)
```

---

# Tool Calling

---

# `call_tools()`

```python
async def call_tools(response)
```

Returns tool call metadata.

Execution is delegated elsewhere.

---

# Thread Helper

---

# `_run_in_thread()`

```python
async def _run_in_thread(func, *args, **kwargs)
```

Executes blocking code in executor thread.

Critical for:

- transformers
- llama.cpp
- Ollama sync APIs

---

# `models/ollama_model.py`

## Purpose

Backend wrapper for Ollama.

Supports models such as:

- DeepSeek
- Qwen
- Llama
- Mistral
- Phi

through Ollama runtime.

---

# `OllamaLLM`

```python
class OllamaLLM(BaseLLM)
```

---

# Completion Flow

## `complete()`

Builds Ollama payload:

```python
{
    "model": ...,
    "messages": ...,
    "options": ...
}
```

---

# Supported Parameters

| Parameter | Source |
|---|---|
| `temperature` | config |
| `num_predict` | max_tokens |
| `top_p` | config |

---

# System Prompt Injection

Prepends system message automatically.

---

# Tool Calling Support

Supports Ollama tool calling:

```python
payload["tools"]
payload["tool_choice"]
```

---

# Tool Call Parsing

Extracts:

```python
message["tool_calls"]
```

and converts into `ToolCall` objects.

---

# Streaming

## `stream_completion()`

Uses threaded producer + async queue architecture.

---

# Streaming Architecture

```text
Ollama Stream
    ↓
Thread Producer
    ↓
Async Queue
    ↓
Async Generator
```

---

# Advantages

- non-blocking UI
- async-compatible
- real token streaming

---

# Embeddings

## `embed()`

Uses:

```python
ollama.embeddings()
```

One text at a time.

---

# `models/llama_cpp_model.py`

## Purpose

Backend wrapper for `llama.cpp`.

Supports local GGUF models.

---

# `LlamaCppLLM`

```python
class LlamaCppLLM(BaseLLM)
```

---

# Initialization

Creates local model instance:

```python
Llama(
    model_path=...,
    n_ctx=...,
    n_threads=...
)
```

---

# Config Requirements

## Required

```python
config.extra["model_path"]
```

---

## Optional

```python
config.extra["n_threads"]
```

---

# Prompt Construction

Uses custom prompt format:

```text
[SYSTEM]
[USER]
[ASSISTANT]
```

---

# Completion

Runs blocking llama.cpp calls inside thread executor.

---

# Streaming

Uses:

```python
stream=True
```

then wraps synchronous iterator into async generator.

---

# Embeddings

Uses:

```python
self._llm.embed(text)
```

if embedding support is compiled.

---

# `models/transformers_model.py`

## Purpose

Backend wrapper for HuggingFace Transformers.

Supports:

- CPU inference
- GPU inference
- local HuggingFace models

---

# `TransformersLLM`

```python
class TransformersLLM(BaseLLM)
```

---

# Initialization

Loads:

```python
AutoTokenizer
AutoModelForCausalLM
```

---

# Device Management

Automatically selects:

| Condition | Device |
|---|---|
| CUDA available | GPU |
| Otherwise | CPU |

---

# Precision

| Device | Precision |
|---|---|
| GPU | `float16` |
| CPU | `float32` |

---

# Prompt Format

Uses chat-like tags:

```text
<|system|>
<|user|>
<|assistant|>
```

---

# Completion Flow

```text
Prompt
    ↓
Tokenization
    ↓
generate()
    ↓
decode()
```

---

# Generation Parameters

| Parameter | Used |
|---|---|
| `max_new_tokens` | yes |
| `temperature` | yes |
| `top_p` | yes |
| `do_sample=True` | yes |

---

# Streaming

Transformers lacks native streaming here.

Streaming is simulated via chunk slicing.

---

# Embeddings

Uses hidden states averaging.

---

# Embedding Workflow

```text
Tokenizer
    ↓
Forward pass
    ↓
Last hidden state
    ↓
Mean pooling
```

---

# Output Shape

```text
(batch, embedding_dim)
```

---

# `models/vllm_model.py`

## Purpose

Optional backend wrapper for vLLM.

Optimized for:

- high throughput
- GPU serving
- large-scale inference

---

# Dependency Handling

```python
try:
    from vllm import ...
```

Gracefully handles missing dependency.

---

# `VLLMLLM`

```python
class VLLMLLM(BaseLLM)
```

---

# Initialization

Creates:

```python
LLM(model=config.model_name)
```

---

# Completion

Uses:

```python
self._llm.generate(...)
```

with `SamplingParams`.

---

# Supported Sampling Parameters

| Parameter | Supported |
|---|---|
| `temperature` | yes |
| `max_tokens` | yes |
| `top_p` | yes |

---

# Prompt Format

Uses:

```text
[SYSTEM]
[USER]
[ASSISTANT]
```

---

# Streaming

Currently simulated through chunk slicing.

---

# Embeddings

Not implemented.

Raises:

```python
NotImplementedError
```

---

# `models/model_manager.py`

## Purpose

Central model orchestration layer.

Handles:

- backend registration
- active model switching
- fallback chains
- safe completion execution

---

# Backend Registry

```python
BACKENDS = {
    "ollama": OllamaLLM,
    "llama_cpp": LlamaCppLLM,
    "transformers": TransformersLLM,
    "vllm": VLLMLLM,
}
```

---

# `ModelManager`

```python
class ModelManager
```

---

# Internal State

| Attribute | Description |
|---|---|
| `_models` | Registered models |
| `_current` | Active model |
| `_fallback_order` | Fallback mapping |

---

# `register()`

```python
register(name, backend, config)
```

Creates and stores backend instance.

---

# Workflow

```text
Backend name
    ↓
Lookup backend class
    ↓
Instantiate backend
    ↓
Store model
```

---

# Example

```python
manager.register(
    "deepseek",
    "ollama",
    config
)
```

---

# `set_current()`

Changes active model.

---

# `get_current()`

Returns current active backend instance.

---

# `get()`

Retrieves named model.

---

# Fallback System

## `set_fallback()`

```python
set_fallback(primary, fallback)
```

Defines fallback chain.

---

# Example

```python
manager.set_fallback(
    "deepseek",
    "mistral"
)
```

---

# `safe_complete()`

```python
async def safe_complete(name, request)
```

Executes completion with automatic fallback.

---

# Workflow

```text
Primary model
    ↓
Success → return
    ↓
Failure
    ↓
Fallback model
```

---

# Failure Behavior

| Condition | Result |
|---|---|
| No fallback | Exception raised |
| Fallback exists | Retry on fallback |

---

# Backend Comparison

| Backend | Streaming | Embeddings | Tool Calling | GPU |
|---|---|---|---|---|
| Ollama | Native | Yes | Yes | Optional |
| llama.cpp | Native | Partial | No | Optional |
| Transformers | Simulated | Yes | No | Yes |
| vLLM | Simulated | No | No | Yes |

---

# Typical Usage

---

# Simple Completion

```python
config = LLMConfig(
    model_name="deepseek"
)

model = OllamaLLM(config)

response = await model.complete(
    CompletionRequest(
        messages=[
            {"role": "user", "content": "Hello"}
        ],
        config=config
    )
)
```

---

# Streaming Example

```python
async for token in model.stream_completion(req):
    print(token, end="")
```

---

# Structured Parsing Example

```python
parsed = await model.parse_structured(
    response,
    MySchema
)
```

---

# Embeddings Example

```python
emb = await model.embed(
    EmbeddingsRequest(
        texts=["hello"],
        config=config
    )
)
```

---

# Design Principles

---

# Unified Abstraction

All backends expose identical async APIs.

---

# Backend Independence

Application logic never depends on backend internals.

---

# Async-First

All APIs are asynchronous.

Blocking libraries are isolated in threads.

---

# Extensibility

Adding new backends requires:

1. Inherit `BaseLLM`
2. Implement required methods
3. Register in `BACKENDS`

---

# Structured AI Workflows

Supports:

- tool calling
- JSON parsing
- embeddings
- streaming

---

# Fault Tolerance

Fallback system prevents hard model failures.

---

# Future Improvements

Potential additions:

- OpenAI backend
- Anthropic backend
- Gemini backend
- Native streaming for transformers/vLLM
- Batch completions
- KV-cache reuse
- Prompt caching
- Quantization controls
- Multi-modal support
- Vision models
- Audio transcription
- Parallel inference
- Tool execution engine
- Token usage tracking
- Retry policies
- Circuit breakers
- Automatic load balancing

---

# Typical Runtime Architecture

```text
CLI / Agents
    ↓
ModelManager
    ↓
BaseLLM
    ↓
Selected Backend
    ↓
LLM Runtime
```

---

# Summary

The `models/` package provides a fully modular, backend-agnostic AI inference layer for ForgeCode.

It includes:

- unified async LLM interfaces
- multiple backend implementations
- streaming generation
- embeddings
- structured outputs
- tool calling
- fallback handling
- dynamic model management

The architecture is designed to be:

- extensible
- async-native
- backend-independent
- production-ready
- inference-scalable
- compatible with local and remote models
