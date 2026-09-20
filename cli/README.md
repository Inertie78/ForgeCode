# CLI Module Documentation — ForgeCode

## Overview

The `cli/` package provides the complete terminal user interface for ForgeCode.

It includes:

- Interactive chat loop
- Slash command system
- Rich terminal rendering
- Streaming token display
- UI panels
- Scrollable logs/chat
- Console abstraction layer

The architecture is designed to be:

- async-native
- terminal-compatible
- modular
- renderer-driven
- state-oriented

---

# Module Structure

```text
cli/
├── app.py
├── commands.py
├── console.py
├── panels.py
├── renderer.py
└── streaming.py
```

---

# Global CLI Architecture

```text
User Input
    ↓
smart_input()
    ↓
CommandRouter OR Chat Flow
    ↓
ChatRenderer
    ↓
Rich Layout
    ↓
Terminal UI
```

---

# `cli/app.py`

## Purpose

Main CLI entrypoint.

Responsibilities:

- bootstraps the terminal app
- initializes UI state
- manages async chat loop
- handles slash commands
- handles streaming rendering
- connects logs to UI

---

# UTF-8 Configuration

```python
sys.stdin.reconfigure(encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")
```

Ensures proper Unicode handling:

- accents
- emojis
- UTF-8 prompts
- Rich rendering

---

# Typer Application

```python
app = typer.Typer(add_completion=False)
```

CLI framework entrypoint.

---

# `fake_token_stream()`

```python
async def fake_token_stream(message: str)
```

Fake streaming generator used for testing.

---

## Behavior

Streams characters one-by-one:

```python
yield ch
await asyncio.sleep(0.01)
```

Useful for:

- UI testing
- streaming simulation
- renderer debugging

---

# `smart_input()`

```python
async def smart_input(prompt="> ")
```

Advanced terminal input handler.

---

# Features

## Single-line Commands

Slash commands are returned immediately.

Example:

```text
/help
/reset
```

---

## Multiline Input

Uses trailing backslash:

```text
Hello \
world
```

Becomes:

```text
Hello
world
```

---

## ESC Sequence Filtering

Ignores terminal escape sequences:

```python
if line.startswith("\x1b"):
```

Prevents issues from:

- arrow keys
- mouse wheel
- terminal controls

---

# `interactive_chat()`

```python
async def interactive_chat(auto: bool = False)
```

Main async runtime loop.

---

# Initialization Flow

## 1. Load Settings

```python
settings = get_settings()
```

---

## 2. Create Console

```python
console = ForgeConsole.create()
```

---

## 3. Create Renderers

```python
renderer = ChatRenderer(console)
stream_renderer = StreamRenderer(renderer)
```

---

## 4. Create Command Context

```python
ctx = CLIContext(...)
router = CommandRouter(ctx)
```

---

## 5. Create UI State

```python
ui_state = UIState(...)
```

Contains all panel state.

---

## 6. Attach Logs to UI

```python
UILogHandler.attach_ui_state(ui_state)
```

Enables live log panel updates.

---

# Main Chat Loop

## Loop Lifecycle

```text
Render UI
    ↓
Read Input
    ↓
Handle Commands OR Chat
    ↓
Stream Assistant Response
    ↓
Re-render UI
```

---

# Command Flow

If input starts with `/`:

```python
await router.handle(user_input)
```

---

# Chat Flow

## User Message

```python
renderer.render_user_message(user_input)
```

---

## Assistant Streaming

```python
await stream_renderer.render_stream(token_stream)
```

---

# Error Handling

## KeyboardInterrupt

Graceful exit.

---

## Generic Exceptions

```python
logger.exception(...)
console.error(...)
```

---

# Typer Command

```python
@app.command()
def chat(auto: bool = False)
```

CLI entrypoint.

Launches:

```python
asyncio.run(interactive_chat())
```

---

# `cli/commands.py`

## Purpose

Implements the slash command router.

Handles:

- command parsing
- dispatching
- scrolling
- file operations
- exports
- session controls

---

# `CLIContext`

```python
@dataclass
class CLIContext
```

Shared context object.

---

## Fields

| Field | Type |
|---|---|
| `console` | `ForgeConsole` |
| `renderer` | `ChatRenderer` |

---

# `CommandRouter`

```python
class CommandRouter
```

Central slash command dispatcher.

---

# Internal Registry

```python
self._commands: Dict[str, SlashHandler]
```

Maps commands to handlers.

---

# Supported Commands

## General Commands

| Command | Description |
|---|---|
| `/help` | Show help |
| `/reset` | Reset session |
| `/clear` | Clear UI |
| `/exit` | Exit ForgeCode |

---

## Chat Commands

| Command | Description |
|---|---|
| `/clearchat` | Clear chat history |
| `/savechat` | Save chat to file |

---

## File Commands

| Command | Description |
|---|---|
| `/loadfile` | Load file into context |
| `/files` | List loaded files |

---

## AI Commands

| Command | Description |
|---|---|
| `/context` | Context inspection |
| `/models` | Model listing |
| `/memory` | Memory inspection |
| `/plan` | Planning mode |
| `/run` | Execute task |

---

## Chat Scroll Commands

| Command | Description |
|---|---|
| `/up` | Scroll up |
| `/down` | Scroll down |
| `/pageup` | Fast scroll up |
| `/pagedown` | Fast scroll down |
| `/bottom` | Jump to latest |

---

## Logs Commands

| Command | Description |
|---|---|
| `/clearlogs` | Clear logs |
| `/exportlogs` | Export logs |
| `/logup` | Scroll logs up |
| `/logdown` | Scroll logs down |
| `/logpageup` | Fast log scroll up |
| `/logpagedown` | Fast log scroll down |

---

# `handle()`

```python
async def handle(text: str)
```

Parses command and dispatches handler.

---

# Workflow

```text
Input
    ↓
Split command + args
    ↓
Lookup handler
    ↓
Execute async handler
```

---

# Unknown Commands

Displays warning:

```python
Unknown command: /xyz
```

---

# Help System

## `_help()`

Adds help text directly into chat messages.

No redraw occurs immediately.

---

# Session Management

## `_reset()`

Clears:

- messages
- scroll state

---

## `_clearchat()`

Clears only chat history.

---

## `_clear()`

Clears:

- terminal
- renderer messages
- scroll state

---

# Logs Management

## `_clearlogs()`

Clears log panel state.

---

## `_exportlogs()`

Exports logs to timestamped file:

```text
logs_YYYY-MM-DD_HH-MM-SS.txt
```

---

# Chat Saving

## `_savechat()`

Exports chat transcript.

Format:

```text
USER:
Hello

ASSISTANT:
Hi
```

---

# File Loading

## `_loadfile()`

Loads a file into context.

---

## Workflow

```text
Read file
    ↓
Update UI context
    ↓
Increase token estimate
    ↓
Append message
```

---

# Scroll System

## Chat Scroll

Uses:

```python
renderer.chat_scroll
```

---

## Logs Scroll

Uses:

```python
ui.logs.scroll
```

---

# `cli/console.py`

## Purpose

High-level wrapper around Rich console.

Provides simplified APIs for:

- styled messages
- panels
- markdown
- tables
- prompts

---

# Theme System

```python
DEFAULT_THEME = Theme({...})
```

---

# Built-in Styles

| Style | Color |
|---|---|
| `info` | cyan |
| `warning` | yellow |
| `error` | bold red |
| `success` | green |
| `system` | magenta |
| `user` | bold white |
| `assistant` | bold cyan |

---

# `ForgeConsole`

```python
@dataclass
class ForgeConsole
```

Thin abstraction over `rich.console.Console`.

---

# `create()`

```python
ForgeConsole.create()
```

Factory method creating themed console.

---

# Message Helpers

## `info()`

```python
ℹ message
```

---

## `success()`

```python
✔ message
```

---

## `warning()`

```python
⚠ message
```

---

## `error()`

```python
✖ message
```

---

## `system()`

Styled system messages.

---

# Chat Rendering Helpers

## `user_message()`

Displays user panel.

---

## `assistant_message()`

Displays assistant panel.

---

# Rich Rendering Helpers

## `markdown()`

Renders Markdown.

---

## `panel()`

Generic panel helper.

---

## `table()`

Creates Rich tables dynamically.

---

# Terminal Helpers

## `clear()`

Clears terminal screen.

---

## `rule()`

Draws separator rule.

---

## `prompt()`

Rich prompt input wrapper.

---

# `cli/panels.py`

## Purpose

Defines:

- UI state dataclasses
- panel rendering functions

Used by `renderer.py`.

---

# Data Models

---

# `ContextPanelData`

```python
@dataclass
class ContextPanelData
```

Tracks:

- loaded files
- token usage
- context window

---

# `MemoryPanelData`

Tracks memory usage.

---

# `ToolsPanelData`

Tracks:

- used tools
- last executed tool

---

# `ModelPanelData`

Tracks model configuration.

---

# `StatusPanelData`

Tracks runtime state:

- active agent
- current step
- mode
- branch

---

# `LogsPanelData`

Tracks:

- logs
- scroll offset

---

# Panel Builders

Each builder returns a Rich `Panel`.

---

# `build_context_panel()`

Displays:

- file count
- token usage
- context window
- loaded files

---

# `build_memory_panel()`

Displays memory stats.

---

# `build_tools_panel()`

Displays:

- tools used
- last tool
- execution mode

---

# `build_model_panel()`

Displays:

- model
- provider
- temperature
- max tokens

---

# `build_status_panel()`

Displays runtime execution state.

---

# `build_logs_panel()`

Implements scrollable logs panel.

---

# Scroll Logic

## Constants

```python
MAX_VISIBLE = 5
```

---

## Workflow

```text
Clamp scroll
    ↓
Compute visible slice
    ↓
Render visible lines
```

---

# `cli/renderer.py`

## Purpose

Core UI renderer.

Responsible for:

- layout generation
- message rendering
- streaming updates
- chat scrolling
- side panels

---

# `UIState`

```python
@dataclass
class UIState
```

Centralized renderer state container.

---

# Fields

| Field | Description |
|---|---|
| `context` | Context panel |
| `memory` | Memory panel |
| `tools` | Tools panel |
| `model` | Model panel |
| `status` | Status panel |
| `logs` | Logs panel |

---

# `ChatRenderer`

```python
class ChatRenderer
```

Main terminal UI renderer.

---

# Internal State

| Attribute | Description |
|---|---|
| `messages` | Chat history |
| `streaming_index` | Active streaming message |
| `chat_scroll` | Chat scroll offset |
| `render_lock` | Prevent recursive renders |

---

# Public API

---

# `render_layout()`

```python
render_layout(state)
```

Updates UI state and redraws layout.

---

# `render_user_message()`

Adds user message to history.

---

# Streaming API

---

# `start_stream_message()`

Creates empty assistant message placeholder.

---

# `update_stream_message()`

Updates streamed content incrementally.

---

# `end_stream_message()`

Finalizes streamed response.

---

# Drawing System

## `_draw()`

Core render method.

---

# Responsibilities

```text
Prevent recursive renders
    ↓
Clear terminal
    ↓
Build layout
    ↓
Print layout
```

---

# Terminal Clearing

Uses:

```python
os.system("clear")
```

Cross-platform note:

```python
# os.system("cls")  # Windows
```

---

# Layout System

## `_build_layout_with_messages()`

Creates root Rich layout.

---

# Layout Structure

```text
+-------------------+-------------+
|                   | Context     |
|                   | Memory      |
|       Chat        | Tools       |
|                   | Model       |
|                   | Status      |
|                   | Logs        |
+-------------------+-------------+
```

---

# Chat Panel

## `_build_chat_panel()`

Responsible for:

- wrapping messages
- scroll slicing
- visible window rendering

---

# Dynamic Sizing

Uses terminal dimensions:

```python
terminal_width
terminal_height
```

---

# Wrapping Logic

Uses:

```python
textwrap.wrap(...)
```

Supports:

- multiline messages
- long lines
- streaming updates

---

# Scroll Logic

```python
max_scroll = total_lines - max_visible_lines
```

---

# Side Panels

## `_build_side_panels()`

Builds stacked side layout.

---

# Included Panels

```text
Context
Memory
Tools
Model
Status
Logs
```

---

# `cli/streaming.py`

## Purpose

Streaming token renderer.

Separates streaming logic from UI rendering.

---

# `StreamRenderer`

```python
class StreamRenderer
```

Consumes async token streams.

---

# `render_stream()`

```python
async def render_stream(token_stream)
```

---

# Workflow

```text
Start assistant message
    ↓
Receive token
    ↓
Append token
    ↓
Update renderer
    ↓
Finalize message
```

---

# Design Principles

---

# State-Driven Rendering

Renderer depends entirely on state objects.

Benefits:

- predictability
- easy testing
- modular UI updates

---

# Async-First Architecture

Everything supports:

- streaming
- async commands
- future agents/tools

---

# Renderer Isolation

Streaming logic separated from rendering logic.

---

# Terminal Compatibility

Avoids problematic Rich Live rendering.

Uses:

```python
os.system("clear")
```

instead.

---

# Scrollable Interfaces

Both chat and logs support independent scrolling.

---

# Extensibility

The CLI is designed for future:

- multi-agent panels
- live tool execution
- syntax highlighting
- file trees
- token meters
- realtime telemetry
- streaming markdown
- split chats
- Vim bindings

---

# Typical Runtime Flow

```text
Start CLI
    ↓
Initialize UI state
    ↓
Attach logger
    ↓
Render layout
    ↓
Wait for input
    ↓
Handle command OR chat
    ↓
Stream assistant output
    ↓
Update renderer
    ↓
Loop
```

---

# Example Usage

```bash
python -m cli.app chat
```

---

# Example Interaction

```text
> Hello ForgeCode

ForgeCode:
Hello human.
```

---

# Current Limitations

| Limitation | Notes |
|---|---|
| No Live rendering | Full redraw approach |
| No markdown streaming | Plain text stream |
| No mouse support | Keyboard only |
| No Windows clear auto-detect | Manual switch needed |
| No persistence layer | In-memory only |
| No async background tasks UI | Planned |

---

# Future Improvements

Potential additions:

- Rich Live rendering
- Diff-based redraw
- Virtualized chat rendering
- Searchable logs
- Persistent sessions
- Markdown streaming
- Tool execution panels
- Syntax-highlighted code blocks
- Keyboard shortcuts
- Mouse scrolling
- File explorer
- Tabs/workspaces
- Real token counting
- Status indicators
- Async notifications

---

# Summary

The `cli/` package provides the complete interactive terminal experience of ForgeCode.

It includes:

- async chat loop
- slash commands
- rich layouts
- streaming rendering
- state-driven UI
- scrollable chat/logs
- modular panel system

The architecture is intentionally:

- modular
- async-native
- renderer-centric
- extensible
- terminal-safe
- state-oriented




👉 Souhaites‑tu maintenant :
A) Ajouter un panneau “File Explorer” (workspace)
B) Ajouter un panneau “Context Files Viewer”
C) Ajouter un panneau “Memory Viewer”
D) Ajouter un panneau “Tool Inspector”
E) Ajouter un panneau “Agent Graph” (diagramme dynamique)
