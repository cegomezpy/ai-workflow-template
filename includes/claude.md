# {{ project_name }}
{%- if project_description %}

{{ project_description }}
{%- endif %}

## Language
- Respond in {{ response_language }}.
- Code, comments, identifiers and file names are written in {{ code_language }}.
- OpenSpec artifacts and technical docs are written in {{ docs_language }}.{% if docs_language != 'English' %} Keep the OpenSpec section headings and the words SHALL and MUST in English: `openspec validate` needs them.{% endif %}

## Stack
{%- for technology in technologies %}

{% filter trim %}{% include 'includes/tech/' ~ technology ~ '.md' %}{% endfilter %}
{%- else %}

- TODO(init-workflow): describe the stack and its test and lint commands.
{%- endfor %}

## Architecture
{%- if architecture == 'hexagonal' %}
Hexagonal (ports and adapters). The domain has no dependencies on frameworks or infrastructure.

| Layer | Contains | May depend on |
|---|---|---|
| `domain` | entities, business rules, ports (interfaces), exceptions | nothing |
| `application` | use cases, DTOs | `domain` |
| `infrastructure` | database, external APIs, port implementations | `domain`, `application` |
| `presentation` | HTTP, CLI or UI entry points | `application`; it wires in the infrastructure |

- Every business operation is a use case, never logic in views or database models.
- Tasks follow the layer order: domain, application, infrastructure, presentation.
{%- else %}
- Choose the simplest design that works. Do not add interfaces, factories or layers "just in case".
- Keep business rules in plain functions or classes, separate from I/O.
{%- endif %}

## Workflow: OpenSpec plans, Superpowers executes

| Phase | Use |
|---|---|
| Brainstorm, explore | `/openspec-explore` |
| Proposal, specs, design, tasks | `/openspec-propose`, `/openspec-update-change` |
| Implement | `/openspec-apply-change` with `superpowers:test-driven-development` {% if tdd == 'strict' %}for every task{% else %}for business logic; other code needs tests, in any order{% endif %} |
| Bugs during implementation | `superpowers:systematic-debugging` |
| Before saying "done" | `superpowers:verification-before-completion` |
{%- if commit_policy != 'always_ask' %}
| Implement all pending changes unattended | `/run-changes`, started only by the user |
{%- endif %}
{%- if code_review == 'before_archive' %}
| Before archiving | `superpowers:requesting-code-review` |
{%- endif %}
| Close | `/openspec-archive-change`, only after the user confirms |

- Every feature or behavior change starts as an OpenSpec change. The user reviews it before implementation.
- Do NOT use superpowers `brainstorming`, `writing-plans` or `executing-plans` unless the user asks for them by name.
- Specs and plans live only in `openspec/`, never in `docs/superpowers/`.
- Check off a task only after its verification commands pass. If the code diverges from the specs, update the change.
{%- if trivial_fixes_skip_openspec %}
- Trivial fixes (typos, config tweaks) may skip OpenSpec, but not testing or verification.
{%- endif %}

## Conventions
{%- if 'django' in technologies or 'python' in technologies %}
- Python file names: {% if file_naming_python == 'custom' %}match `{{ file_naming_python_regex }}`{% else %}`{{ file_naming_python }}`{% endif %}.
{%- endif %}
{%- if 'react' in technologies %}
- React and TypeScript file names: {% if file_naming_react == 'custom' %}match `{{ file_naming_react_regex }}`{% else %}`{{ file_naming_react }}`{% endif %}.
{%- endif %}
{%- if 'cpp' in technologies %}
- C++ file names: {% if file_naming_cpp == 'custom' %}match `{{ file_naming_cpp_regex }}`{% else %}`{{ file_naming_cpp }}`{% endif %}.
{%- endif %}
- Names inside the code follow the standard of each language and are explicit: no `data`, `info` or `temp`.
- Tests: {{ test_naming or 'named and placed as is standard for each technology' }}.
{%- if other_conventions %}

{{ other_conventions.strip() }}
{%- endif %}

## Git
- Branch from `{{ base_branch }}`, one branch per OpenSpec change. Branch names: {% if branch_style == 'ticket' %}`ABC-123-short-description`{% elif branch_style == 'custom' %}{{ branch_format }}{% elif branch_style == 'feature/name' %}`feature/`, `bugfix/`, `chore/` + short description{% else %}`feat/`, `fix/`, `refactor/`, `chore/`, `docs/`, `test/` + short description{% endif %}.
- Commit messages, in {{ commit_language }}: {% if commit_style == 'conventional' %}Conventional Commits, imperative, lowercase after the colon, no trailing period, first line up to 72 characters{% elif commit_style == 'ticket' %}ticket first, as in `ABC-123: add login`{% elif commit_style == 'custom' %}{{ commit_format or 'match `' ~ commit_regex ~ '`' }}{% else %}short and descriptive{% endif %}. The body explains the why.
{%- if commit_policy == 'free_on_change_branch' %}
- Commit on the change's branch without asking, one commit per task or task group.
{%- else %}
- Ask before every commit.
{%- endif %}
- Never push, and never merge into `{{ base_branch }}`, without the user's explicit approval.
- Never use `--no-verify`. If a hook fails, fix the cause.

## Security
- Never read or commit `.env`, credentials or private keys. If a value matters, ask the user.
- Secrets live in environment variables. Document them, without values, in `.env.example`.
