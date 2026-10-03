# Core Module Documentation — ForgeCode

## Overview

The `core/` package contains the foundational infrastructure of ForgeCode.

It provides:

- Runtime configuration management
- Global constants
- Event-driven communication
- Structured exception hierarchy
- Centralized logging system
- Generic component registries

This layer is intentionally framework-agnostic and acts as the backbone of the application.

---

# Module Structure

```text
core/
├── config.py
├── constants.py
├── events.py
├── exceptions.py
├── logger.py
└── registry.py
```

---

# `core/config.py`

## Purpose

Provides centralized runtime configuration using:

- `pydantic-settings`
- environment variables
- optional `.env` file
- typed validation
- cached singleton access

---

# `Settings`

```python
class Settings(BaseSettings)
```

Main runtime configuration object.

Loaded automatically from:

1. Environment variables
2. `.env` file
3. Default values

---

## Core Settings

| Field | Type | Default | Description |
|---|---|---|---|
| `app_name` | `str` | `"ForgeCode"` | Application name |
| `environment` | `Literal["dev","prod","test"]` | `"dev"` | Runtime profile |
| `debug` | `bool` | `True` | Enable debug mode |

---

## Path Settings

| Field | Type | Default |
|---|---|---|
| `project_root` | `Path` | `PROJECT_ROOT` |
| `logs_dir` | `Path` | `PROJECT_ROOT/logs` |
| `workspace_dir` | `Path` | `PROJECT_ROOT/workspace` |

Directories are auto-created if missing.

---

## Model / LLM Settings

| Field | Type | Default |
|---|---|---|
| `default_model` | `str` | `"deepseek-coder"` |
| `model_provider` | `Literal[...]` | `"ollama"` |

Supported providers:

- `ollama`
- `transformers`
- `llama_cpp`
- `vllm`

---

## Runtime Limits

| Field | Type | Default |
|---|---|---|
| `max_tokens` | `int` | `4096` |
| `context_window` | `int` | `16384` |
| `max_concurrent_tasks` | `int` | `4` |

---

## Logging Settings

| Field | Type | Default |
|---|---|---|
| `log_level` | `str` | `"INFO"` |
| `log_json` | `bool` | `False` |
| `log_rotation` | `str` | `"10 MB"` |

---

## Security Settings

| Field | Type | Default |
|---|---|---|
| `sandbox_enabled` | `bool` | `True` |
| `allow_shell_commands` | `bool` | `True` |
| `strict_mode` | `bool` | `False` |

---

## Validators

### `set_debug_from_env`

Automatically enables debug mode in `dev` environment.

```python
@validator("debug", pre=True, always=True)
```

Behavior:

- Explicit `debug` value → preserved
- Otherwise:
  - `dev` → `True`
  - others → `False`

---

### `ensure_paths`

Automatically creates required directories.

```python
@validator("logs_dir", "workspace_dir", pre=True, always=True)
```

---

## Configuration Source

```python
class Config:
    env_file = DEFAULT_ENV_FILE
    env_file_encoding = "utf-8"
    case_sensitive = False
```

Environment variables are case-insensitive.

---

# `get_settings()`

```python
@lru_cache(maxsize=1)
def get_settings() -> Settings
```

Returns a singleton settings instance.

---

## Example

```python
from core.config import get_settings

settings = get_settings()

print(settings.default_model)
```

---

# `core/constants.py`

## Purpose

Contains global immutable constants shared across the system.

---

# Project Paths

| Constant | Description |
|---|---|
| `PROJECT_ROOT` | Root directory of ForgeCode |
| `DEFAULT_ENV_FILE` | `.env` file path |

---

# Directory Constants

| Constant | Description |
|---|---|
| `LOGS_DIR` | Logs folder |
| `PLUGINS_DIR` | Plugins folder |
| `PROMPTS_DIR` | Prompt templates |
| `WORKSPACE_DIR` | Runtime workspace |

---

# Supported Code Extensions

```python
SUPPORTED_CODE_EXTENSIONS
```

Tuple of indexable source code file extensions.

Includes:

- Python
- TypeScript
- JavaScript
- Java
- Go
- Rust
- C/C++
- C#
- PHP
- Ruby
- Swift

---

# Token / Context Limits

| Constant | Value |
|---|---|
| `DEFAULT_MAX_TOKENS` | `4096` |
| `DEFAULT_CONTEXT_WINDOW` | `16384` |

---

# Security Constants

## Dangerous Commands

```python
DANGEROUS_COMMANDS
```

Commands explicitly blocked by sandbox/security systems.

Examples:

```text
rm -rf /
mkfs
fork bombs
```

---

## Sandbox Restrictions

### Whitelist

```python
DEFAULT_SANDBOX_WHITELIST_DIRS
```

Allowed directories:

- `workspace`
- `tests`

### Blacklist

```python
DEFAULT_SANDBOX_BLACKLIST_DIRS
```

Protected directories:

- `/`
- `/etc`
- `/usr`
- `/var`

---

# Runtime Constants

| Constant | Value |
|---|---|
| `APP_NAME` | `"ForgeCode"` |
| `EVENT_QUEUE_SIZE` | `1024` |
| `DEFAULT_LOG_LEVEL` | `"INFO"` |

---

# `core/events.py`

## Purpose

Implements the asynchronous internal event system.

The event bus enables decoupled communication between:

- agents
- tools
- plugins
- memory systems
- LLM providers
- UI components

---

# Architecture

```text
Emitter → EventBus Queue → Dispatcher → Listeners
```

---

# `Event`

```python
@dataclass
class Event
```

Represents a single event.

---

## Fields

| Field | Type | Description |
|---|---|---|
| `type` | `str` | Event identifier |
| `payload` | `Dict[str, Any]` | Event data |

---

## Example

```python
Event(
    type="tool.executed",
    payload={"tool": "shell", "success": True}
)
```

---

# `EventListener`

```python
class EventListener(Protocol)
```

Async callable protocol for listeners.

---

## Signature

```python
async def __call__(event: Event) -> None
```

---

# `EventBus`

```python
class EventBus
```

Central asynchronous publish/subscribe system.

---

## Internal Components

| Attribute | Description |
|---|---|
| `_listeners` | Registered listeners |
| `_queue` | Async event queue |
| `_task` | Dispatcher task |
| `_running` | Runtime state |

---

# `subscribe()`

```python
subscribe(event_type: str, listener: EventListener)
```

Registers a listener.

---

## Example

```python
async def on_tool(event):
    print(event.payload)

event_bus.subscribe("tool.executed", on_tool)
```

---

# `emit()`

```python
async def emit(event_type: str, payload: Dict[str, Any])
```

Queues an event asynchronously.

---

## Example

```python
await event_bus.emit(
    "agent.step",
    {"step": 4}
)
```

---

# `_dispatch()`

Internal dispatcher.

Responsibilities:

- Finds listeners
- Executes listeners
- Handles listener exceptions safely

---

# `_run_loop()`

Background event loop consuming queue events.

Workflow:

```text
Queue.get()
→ dispatch()
→ task_done()
```

---

# `start()`

```python
start()
```

Starts background dispatcher task.

---

# `stop()`

```python
async stop()
```

Gracefully shuts down dispatcher:

1. Waits for queue completion
2. Cancels background task
3. Suppresses cancellation errors

---

# Global Event Bus

```python
event_bus = EventBus()
```

Singleton instance shared across the application.

---

# Event Naming Conventions

Recommended patterns:

| Event | Meaning |
|---|---|
| `tool.executed` | Tool execution completed |
| `agent.step` | Agent performed a step |
| `llm.request` | LLM request sent |
| `llm.response` | LLM response received |
| `memory.write` | Memory updated |

---

# `core/exceptions.py`

## Purpose

Provides a clean exception hierarchy for ForgeCode.

---

# Exception Hierarchy

```text
Exception
└── ForgeCodeError
    ├── ToolExecutionError
    ├── SandboxError
    ├── ContextError
    ├── LLMError
    └── ForgeMemoryError
```

---

# `ForgeCodeError`

Base exception for all application-level errors.

---

# Specialized Exceptions

## `ToolExecutionError`

Raised when a tool fails.

Example:

```python
raise ToolExecutionError("Shell command failed")
```

---

## `SandboxError`

Raised on security or sandbox violations.

---

## `ContextError`

Raised when context construction fails.

---

## `LLMError`

Raised for model/provider failures.

---

## `ForgeMemoryError`

Raised for memory system failures.

---

# `core/logger.py`

## Purpose

Provides centralized logging infrastructure.

Supports:

- Rich console logs
- Rotating file logs
- UI-integrated logs

---

# Logging Architecture

```text
Application
    ↓
LoggerManager
    ↓
├── Rich Console
├── Rotating File
└── UI Log Panel
```

---

# `UILogHandler`

```python
class UILogHandler(logging.Handler)
```

Custom log handler connected to the UI.

---

## Features

### Buffered Startup Logs

Before UI initialization:

```python
_buffer.append(msg)
```

After UI attachment:

```python
flush buffer → UI panel
```

---

## `attach_ui_state()`

```python
attach_ui_state(ui_state)
```

Attaches UI state object and flushes buffered logs.

---

# `LoggerManager`

```python
class LoggerManager
```

Central logging configuration manager.

---

# `configure()`

```python
configure()
```

Configures logging once globally.

---

## Installed Handlers

### Rich Console Handler

Provides:

- colored logs
- tracebacks
- timestamps

---

### Rotating File Handler

Writes logs to:

```text
logs/forgecode.log
```

Rotation:

- 10 MB max
- 5 backups

---

### UI Handler

Streams logs to UI panel.

---

# `_create_rich_handler()`

Returns configured `RichHandler`.

Features:

- rich tracebacks
- timestamps
- markup support

---

# `_create_file_handler()`

Returns rotating file handler.

Format:

```text
timestamp | level | logger | message
```

---

# `get_logger()`

```python
get_logger(name: Optional[str] = None)
```

Returns configured logger.

Auto-configures logging if needed.

---

## Example

```python
from core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)

logger.info("🔍 ForgeCode started")
```

---

# `core/registry.py`

## Purpose

Provides generic registries for dynamic component management.

Used for:

- tools
- agents
- models
- plugins

---

# `Registry`

```python
@dataclass
class Registry(Generic[T])
```

Generic typed registry.

---

# Internal Structure

```python
_items: Dict[str, T]
```

Maps keys to registered objects.

---

# `register()`

```python
register(key, item, overwrite=False)
```

Registers an item.

---

## Behavior

| Condition | Result |
|---|---|
| Key missing | Register |
| Key exists + overwrite=False | Warning |
| Key exists + overwrite=True | Replace |

---

## Example

```python
tool_registry.register("shell", ShellTool())
```

---

# `get()`

```python
get(key)
```

Returns item or `None`.

---

# `require()`

```python
require(key)
```

Returns item or raises `KeyError`.

---

# `unregister()`

```python
unregister(key)
```

Removes item.

---

# `list_keys()`

```python
list_keys()
```

Returns all registry keys.

---

# `clear()`

```python
clear()
```

Removes all items.

---

# Global Registries

## Tool Registry

```python
tool_registry
```

Stores executable tools.

---

## Agent Registry

```python
agent_registry
```

Stores agent implementations.

---

## Model Registry

```python
model_registry
```

Stores LLM providers/backends.

---

## Plugin Registry

```python
plugin_registry
```

Stores plugins/extensions.

---

# Typical Startup Flow

```text
1. Load settings
2. Configure logger
3. Initialize registries
4. Start event bus
5. Load plugins
6. Register tools/models/agents
7. Start runtime
```

---

# Example Integration

```python
from core.logger import LoggerManager
from core.events import event_bus
from core.registry import tool_registry

logger = LoggerManager.get_logger(__name__)

async def on_tool(event):
    logger.info(f"🔍 {event.payload}')

event_bus.subscribe("tool.executed", on_tool)

tool_registry.register("shell", object())

event_bus.start()
```

---

# Design Principles

## Strong Typing

Uses:

- type hints
- generics
- protocols
- dataclasses

---

## Decoupled Architecture

Communication occurs through events and registries.

Benefits:

- extensibility
- plugin support
- modularity
- async scalability

---

## Centralized Infrastructure

Core systems are globally accessible:

- settings
- logger
- event bus
- registries

---

## Runtime Safety

Includes:

- sandbox constants
- structured exceptions
- queue isolation
- listener protection
- rotating logs

---

# Future Extension Ideas

Potential additions:

- Distributed event bus
- Structured JSON logging
- Hot plugin reloading
- Dynamic registry discovery
- Metrics/telemetry
- OpenTelemetry support
- Config profiles inheritance
- Permission-based registries
- Event middleware pipeline

---

# Summary

The `core/` package forms the infrastructure backbone of ForgeCode.

It provides:

- centralized configuration
- immutable constants
- async event orchestration
- structured logging
- component registries
- unified exception handling

This architecture enables ForgeCode to remain:

- modular
- scalable
- extensible
- observable
- maintainable
- async-native
