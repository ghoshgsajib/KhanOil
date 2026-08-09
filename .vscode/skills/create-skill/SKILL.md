# Create-Skill

Related skill: `agent-customization` — follow its template and principles.

## Purpose
Provide a reusable, workspace-scoped skill that captures how to extract a workflow from a conversation and produce a `SKILL.md` describing it.

## When to run
- After a multi-step conversation that established a repeatable workflow or debugging pattern.
- When a user asks to formalize a process into a shareable skill.

## Inputs
- Conversation history or a summary of steps taken.
- Desired scope: `workspace` or `personal` (ask if unspecified).

## Step-by-step process
1. Read the conversation and identify the step-by-step process being followed.
2. Extract decision points and branching logic (where the workflow forks).
3. Identify quality criteria and completion checks (how to know the workflow succeeded).
4. Draft a concise `SKILL.md` including: purpose, scope, steps, decisions, checks, examples.
5. Save the `SKILL.md` under a sensible path (recommended: `.vscode/skills/<skill-name>/SKILL.md`).
6. Highlight ambiguous or missing parts and prepare 2–3 clarifying questions.
7. Iterate: update the skill after user answers clarifications.

## Decision points
- Is the skill workspace-scoped or user-scoped? (affects where to save and what assumptions are safe)
- Is the workflow fully automated or requires manual approvals? (affects completion checks)
- Are there external dependencies or secrets? (call these out and avoid storing secrets)

## Quality criteria / Completion checks
- Each step in the workflow maps to a clear action and expected result.
- Branching logic is documented with conditions that trigger each branch.
- Example prompts and expected outputs are provided.
- The file path and invocation instructions are present.

## Iteration guidance
- After saving, ask the user for missing details and update the skill.
- Keep the skill concise (one to two pages max) and practical — prefer clear checklists.

## Example prompts to try
- "Create a `SKILL.md` that documents the bug triage workflow we followed." 
- "Generate a workspace-scoped skill for running tests and deploying to staging." 

## Recommended file location
`.vscode/skills/create-skill/SKILL.md`

## Clarifying questions (ask after draft)
1. Should this skill be usable by other repos or specific to this workspace?
2. Do you want example automation commands (scripts/Makefile) included?
3. Are there any security or permission constraints to document?

---
Small, focused skill template produced from the conversation. Iterate if you want expanded examples or automation snippets.
