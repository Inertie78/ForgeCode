# agents/autonomous/output_builder.py

class OutputBuilder:
    def build(self, text, timeline, patch_diff, tools_used, last_tool):
        return (
            (text or "")
            + "\n\n---\n[Timeline]\n"
            + "\n".join(timeline)
            + "\n\n---\n[Tools Used]\n"
            + (", ".join(tools_used) or "(none)")
            + f"\nLast Tool: {last_tool or '(none)'}"
            + "\n\n---\n[Patch Diff]\n"
            + (patch_diff or "(no diff)")
        )
