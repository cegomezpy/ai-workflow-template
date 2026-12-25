**React + TypeScript** (in `{{ frontend_dir }}`)
- `strict: true`, no `any`. `interface` for objects, `type` for unions.
- Function components. API calls go through a typed client, not directly in components.
- Interactive elements have accessible labels.
- Tests: `npx vitest run`. One file: `npx vitest run path/to/file.test.tsx`.
- Lint and types: `npx eslint .` and `npx tsc --noEmit`.
