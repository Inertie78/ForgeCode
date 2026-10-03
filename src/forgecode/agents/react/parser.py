# agents/react/parser.py

import json
from typing import Dict, Any, Tuple, List


class ReactParser:
    """
    Parsing du format ReAct aligné ForgeCode :
    Thought:
    Action:
    ActionInput: { ... }

    - Supporte JSON inline et multi-lignes
    - Tolère variantes ActionInput / Action Input / Action-Input
    - Prend la première occurrence
    - Fallbacks robustes
    """

    # ---------------------------------------------------------
    # Entrée principale
    # ---------------------------------------------------------

    def parse(self, text: str) -> Tuple[str, str, Dict[str, Any]]:
        if not isinstance(text, str) or not text.strip():
            return "", "finish", {}

        lines = text.splitlines()

        thought = self._extract_thought(lines)
        action = self._extract_action(lines)
        action_input = self._extract_action_input(lines)

        return (
            thought or text.strip(),
            action or "finish",
            action_input or {},
        )

    # ---------------------------------------------------------
    # Extractors
    # ---------------------------------------------------------

    def _extract_thought(self, lines: List[str]) -> str:
        collecting = False
        buf = []

        for line in lines:
            low = line.strip().lower()

            if low.startswith("thought:"):
                collecting = True
                buf = [line.split(":", 1)[1].strip()]
                continue

            if collecting:
                # Stop si on atteint Action / ActionInput
                if low.startswith(("action:", "actioninput:", "action input", "action-input")):
                    break
                buf.append(line)

        return "\n".join(buf).strip() if buf else ""

    def _extract_action(self, lines: List[str]) -> str:
        for line in lines:
            low = line.strip().lower()
            if low.startswith("action:"):
                return line.split(":", 1)[1].strip()
        return ""

    # ---------------------------------------------------------
    # ActionInput (refactoré)
    # ---------------------------------------------------------

    def _extract_action_input(self, lines: List[str]) -> Dict[str, Any]:
        start_idx = self._find_action_input_line(lines)
        if start_idx is None:
            return {}

        line = lines[start_idx]

        # CAS 1 : JSON inline
        inline_json = self._extract_inline_json(line)
        if inline_json is not None:
            return inline_json

        # CAS 2 : JSON multi-lignes
        return self._extract_multiline_json(lines, start_idx)

    # ---------------------------------------------------------
    # Sous-fonctions internes
    # ---------------------------------------------------------

    def _find_action_input_line(self, lines: List[str]):
        """Retourne l'index de la ligne ActionInput."""
        for i, line in enumerate(lines):
            low = line.strip().lower()
            if low.startswith(("actioninput:", "action input", "action-input")):
                return i
        return None

    def _extract_inline_json(self, line: str):
        """Extrait JSON inline si présent sur la même ligne."""
        if "{" in line and "}" in line:
            raw = line.split(":", 1)[1].strip()
            try:
                return json.loads(raw)
            except Exception:
                return {}
        return None

    def _extract_multiline_json(self, lines: List[str], start_idx: int):
        """Extrait JSON multi-lignes après ActionInput."""
        json_lines = []

        for line in lines[start_idx + 1:]:
            low = line.strip().lower()
            # Stop si on atteint une nouvelle section
            if low.startswith(("thought:", "action:", "actioninput:",
                               "action input", "action-input")):
                break
            json_lines.append(line)

        raw = "\n".join(json_lines).strip()
        if not raw:
            return {}

        try:
            return json.loads(raw)
        except Exception:
            return {}
