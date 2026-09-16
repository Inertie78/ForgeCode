# models/llama_cpp/prompt_builder.py

class LlamaPromptBuilder:
    """
    Construit un prompt robuste pour llama.cpp
    Compatible avec :
    - system prompt
    - historique multi‑messages
    - format ChatML
    """

    VALID_ROLES = {"system", "user", "assistant"}

    def _sanitize(self, text: str) -> str:
        # Empêche les collisions avec les tokens ChatML
        return text.replace("<|im_start|>", "").replace("<|im_end|>", "")

    def _normalize_role(self, role: str) -> str:
        role = (role or "user").lower()
        return role if role in self.VALID_ROLES else "user"

    def build(self, request):
        parts = []

        # SYSTEM
        if request.system_prompt:
            sys_text = self._sanitize(request.system_prompt)
            parts.append(f"<|im_start|>system\n{sys_text}\n<|im_end|>\n")

        # MESSAGES
        for msg in request.messages:
            role = self._normalize_role(msg.get("role"))
            content = self._sanitize(msg.get("content", ""))

            parts.append(f"<|im_start|>{role}\n{content}\n<|im_end|>\n")

        # ASSISTANT (slot pour la réponse)
        parts.append("<|im_start|>assistant\n")

        return "".join(parts)
