# PropBot – Claude Code kit (Phase 1, about 40%)

1. Create an empty project folder (for example `propbot/`) and run `git init` in it.
2. Copy everything from this kit into that folder, keeping the structure:
   `CLAUDE.md` and `PROMPT.md` in the root, `docs/` beside them.
3. Put your OpenAI API key in `.env` later (Claude Code will create `.env.example`). Never commit `.env`.
4. Open Claude Code in the project folder and paste the whole of `PROMPT.md` as the first message.
5. Claude Code works through all milestones (M0 to M9) on its own. It reviews its own work after each one,
   commits, and writes progress to docs/implementation/progress.md. If a session ends midway, open a new one and
   say "continue from docs/implementation/progress.md": CLAUDE.md is read automatically.

What you still have to supply (Claude Code lists it under "Waiting for team data" in progress.md):
- real client format patterns (PTCL, OGDCL, Zong, Telenor) from your sample RFPs,
- the specification CSV/JSON of the OEM models you want in the internal database,
- the labelled benchmark set (at least 20 RFPs) for QUA-1 to QUA-3.
