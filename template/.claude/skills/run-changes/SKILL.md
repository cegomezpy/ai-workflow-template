---
name: run-changes
description: Use when the user wants to implement all pending OpenSpec changes unattended, each in a new session with a chosen model, and audit them at the end.
argument-hint: "[model] [change ...]"
disable-model-invocation: true
---

# Run changes

Implement the planned OpenSpec changes one after another, each in a new Claude Code session, and then guide the user's audit. Do not implement anything in this session. Speak the user's language.

Arguments, both optional: the model (`sonnet`, `opus`, `haiku` or a full model name) and the changes to run. `$ARGUMENTS`

## 1. Prepare the plan

1. Run `git status --short`, `git branch --show-current` and `openspec list --json`. Stop if there are uncommitted changes: the proposals must be committed on the current branch, because the first change starts from it.
2. Take the changes the user named, or every active change with unfinished tasks. Leave out those with no tasks, and say that their planning is not finished.
3. Read each proposal and its unfinished tasks. Order the changes so that each one comes after those it builds on.
4. Name a branch for each change with the format in CLAUDE.md. To continue a change that was stopped, use its existing branch, and check that branch out first.
5. Point out the tasks that need the user, such as a deployment, a credential or a manual check. The chain stops at the change that contains one.

If the user gave no model, ask which one.

Show a table with the order, change, branch and tasks left, plus the model. Say that:

- each branch starts from the previous one, and the chain stops at the first unfinished change;
- the sessions edit files, run commands and commit without asking; push and merge stay blocked;
- the user should not edit this folder while it runs.

Start only after the user approves the table.

## 2. Run

From the repository root, as a background command:

```
uv run --no-project python .workflow/run_changes.py --model <model> <change>=<branch> <change>=<branch>
```

It can take hours. Wait for it to finish; do not poll, and do not touch the repository. If it prints `Not started`, explain the reason and stop.

## 3. Guide the audit

Read the report whose path the command printed. The status of each change was checked in the repository; the text below it is what the session claims. Give the user, per change and in order:

- finished, stopped or not started, and the reason;
- what was built, and the decisions that the specs did not cover;
- denied commands and open review findings;
- the `git diff` command for that change, and what to check by hand.

Do not approve anything on the user's behalf. End your turn and wait for their audit.

## 4. After the audit

- Corrections are commits on the last branch of the chain, following the same workflow.
- Stopped change: solve the cause with the user, then run this skill again with the remaining changes.
- When the user approves the whole chain, archive its changes in order with `/openspec-archive-change` on the last branch. If they approve only the first ones, do it on the branch of the last approved change.
- Merging that branch brings the approved changes together. Push and merge need the user's explicit approval.
