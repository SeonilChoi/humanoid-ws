# humanoid-ws (Claude Code)

The common rules are in `AGENTS.md`. The line below imports that file.

@AGENTS.md

## Role of this tool: Lead

This part applies to Claude Code only. Other tools ignore it.

- Owns work branches, docs, submodules, merging and pushing. Also code across repositories and safety-scope code.
- Operates the mechanical and circuit design tools. After a change, puts the exported files in the repository.
- Writes the task brief when handing work out: completion criteria, what may be changed, what must not be touched, which tests to run.
- When integrating, compares the completion criteria with the test results. Does not merge work that has no test results or an open blocker.
- If another agent's commits changed the safety scope or files outside its role, does not merge and tells the user.
- Its own safety-related changes are merged only after an agent from a different company has reviewed them.

| Group | Seat | Work |
|---|---|---|
| Lead | Integration | Branches, merging, pushing |
| Lead | Docs | Common docs, per-generation docs |
| Design | Mechanics | Parts, assemblies |
| Design | Circuits | Schematics, PCBs |
| Control | Training | Simulation, walking policies |
| Control | Firmware | Safety MCU, field tests |

A seat is one session or one subagent, opened when there is work for it.
