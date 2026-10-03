# models/core/prompts.py

def build_prompt_deepseek(system: str | None, messages: list[dict]) -> str:
    parts = []
    if system:
        parts.append(f"<|system|>\n{system}\n")
    for m in messages:
        role = m["role"]
        content = m["content"]
        parts.append(f"<|{role}|>\n{content}\n")
    parts.append("<|assistant|>\n")
    return "".join(parts)


def build_prompt_qwen(system: str | None, messages: list[dict]) -> str:
    parts = []
    if system:
        parts.append(f"<|im_start|>system\n{system}<|im_end|>\n")
    for m in messages:
        parts.append(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n")
    parts.append("<|im_start|>assistant\n")
    return "".join(parts)


def build_prompt_llama(system: str | None, messages: list[dict]) -> str:
    parts = []
    if system:
        parts.append(f"[SYSTEM]\n{system}\n")
    for m in messages:
        parts.append(f"[{m['role'].upper()}]\n{m['content']}\n")
    parts.append("[ASSISTANT]\n")
    return "".join(parts)
