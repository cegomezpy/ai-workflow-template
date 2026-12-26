# Diseño: template de flujo OpenSpec + Superpowers

Fecha: 2026-12-24. Estado: aprobado (v3: un solo comando y `/run-changes`).

## Objetivo
Preparar cualquier proyecto, nuevo o ya empezado, para trabajar así: **OpenSpec planifica** (explorar, specs, diseño, tareas) y **Superpowers ejecuta** (TDD, debugging, verificación, review). El usuario elige tecnologías, opciones del flujo y convenciones.

- **No es objetivo:** generar código base, Docker o CI, ni actualizar todos los proyectos a la vez.
- **Sería un fracaso si:** sobrescribe trabajo existente, hace demasiadas preguntas, o deja un `CLAUDE.md` genérico que haya que reescribir a mano.

## Enfoques
- **A. Copier + skill `/init-workflow` (propuesto).** Copier pregunta y genera; el skill combina el resultado en proyectos ya empezados. Una sola fuente de templates, y `copier update` lleva mejoras a proyectos creados.
- **B. Cookiecutter o template de GitHub.** Más simple, pero solo para proyectos nuevos y sin actualizaciones.
- **C. Solo un skill de Claude.** Flexible, pero el resultado varía entre ejecuciones y siempre depende de Claude.
- **D. Plugin de Claude Code.** Más mantenimiento; posible evolución.

## Contenido de este repo
```
copier.yml                    preguntas, valores por defecto y validaciones
template/                     CLAUDE.md, openspec/config.yaml, .claude/settings.json,
                              .claude/commands/git/, .pre-commit-config.yaml, .gitignore
  (bloques por tecnología)    Django/DRF, React + TS, Python + uv, C++/CMake
skills/init-workflow/SKILL.md combina el template en proyectos ya empezados
scripts/setup_project.py       deja listo un proyecto nuevo (lo ejecuta Copier)
install.ps1                   instala el skill en ~/.claude/skills/
tests/                        genera combinaciones y comprueba el resultado
README.md
```

## Preguntas: flujo
| Pregunta | Opciones (por defecto en negrita) |
|---|---|
| Tecnologías (varias) | Django/DRF, React + TS, Python + uv, C++/CMake, otra |
| Arquitectura | **simple**, hexagonal/DDD |
| Idioma de las respuestas | **español**, inglés |
| TDD | **estricto**, solo en lógica de negocio |
| Code review | **antes de archivar**, solo cuando se pida |
| Arreglos triviales sin OpenSpec | **sí**, no |
| Commits de Claude | **libres en la rama del change**, siempre preguntar |
| Rama base | **main**, develop, otra |
| pre-commit | **sí**, no |

Fijo, no se pregunta: OpenSpec planifica, Superpowers ejecuta, se verifica antes de decir "hecho", y ni push ni merge sin aprobación.

## Preguntas: convenciones
Primero una sola: **¿usar las convenciones recomendadas?** (sí por defecto). Solo si responde "no" aparecen las demás:

| Convención | Opciones (por defecto en negrita) |
|---|---|
| Archivos, por tecnología | **la habitual**: Python `snake_case`, React `kebab-case`, C++ `snake_case`; o `PascalCase`, `camelCase`, otra |
| Commits | **Conventional Commits**, con ticket (`ABC-123: ...`), libre, formato propio |
| Idioma de los commits | **inglés**, español |
| Ramas | **`feat/nombre`**, `feature/nombre`, con ticket, formato propio |
| Idioma de código y comentarios | **inglés**, español |
| Idioma de specs y docs | **inglés**, español |
| Nombres de tests | **la habitual de cada tecnología**, formato propio |
| Otras | texto libre, se copia tal cual a `CLAUDE.md` |

Las convenciones de nombres dentro del código (variables, clases) siguen el estándar de cada lenguaje; para cambiarlas se usa "Otras".

### Dónde se guardan y cómo se hacen cumplir
- Todas van a la sección `Conventions` de `CLAUDE.md`.
- Las que afectan a la planificación (idioma de specs) van también a `openspec/config.yaml`.
- `/git:commit` usa el formato de commit elegido.
- Con pre-commit activado, un hook `commit-msg` rechaza los commits con formato incorrecto, y otro revisa los nombres de archivos nuevos. Un formato propio de commit pide una descripción y, si se quiere comprobar, una expresión regular. Para nombres de archivos propios la expresión es obligatoria. Se aceptan siempre los nombres que imponen las herramientas.
- Las de texto libre son instrucciones para Claude, no se comprueban.

## Proyecto nuevo
Un solo comando: `copier copy --trust`. Después de las preguntas, Copier ejecuta `scripts/setup_project.py`: `git init`, `openspec init`, primer commit y hooks. Las respuestas quedan en `.copier-answers.yml`.

- Si falla un paso, explica cuáles faltan y termina con 0, porque Copier borra el proyecto cuando una tarea falla.
- No toca git si la carpeta ya tenía archivos o está dentro de un repositorio.
- Los hooks se instalan después del primer commit, porque el formato elegido puede exigir un ticket.
- No se repite en `copier update`, y `/init-workflow` lo omite con `--skip-tasks`.
- **Descartado:** un comando propio instalable. Es más corto, pero hay que instalarlo y mantenerlo en cada máquina.

## Ejecutar los changes pendientes: `/run-changes`
El skill propone orden, ramas y modelo, espera la aprobación y lanza `.workflow/run_changes.py`, que abre una sesión `claude -p` nueva por change.

- **En cadena (elegido):** cada rama sale de la anterior. Un change puede apoyarse en otro y no hay conflictos entre ellos; se auditan en orden y un fallo detiene los siguientes. **Descartado:** ramas independientes desde la rama base.
- **Un script lleva la cadena, no Claude:** el orden, las ramas y las comprobaciones son siempre iguales. No se fía de lo que dice la sesión: mira rama, commits, tareas y `openspec validate`.
- **Permisos:** `--permission-mode auto --permission-prompts none`. Las reglas `ask` (`push`, `merge`) se deniegan. No se usa `bypassPermissions`.
- **No se incluye** si cada commit necesita aprobación, porque la cadena no podría avanzar.
- **La auditoría es del usuario:** archivar, push y merge esperan su visto bueno.

## Proyecto ya empezado: `/init-workflow`
1. Comprueba git, Copier, OpenSpec y Superpowers. Si falta algo, lo dice y se detiene.
2. Deduce las respuestas: stack y tests por los archivos, y convenciones por el historial de git y los nombres existentes. Pregunta solo lo dudoso.
3. Genera el template en una carpeta temporal y muestra qué creará y qué modificará. Espera el visto bueno.
4. Combina, ejecuta `openspec init` o `openspec update`, y valida. No hace commit.

| Archivo | Si ya existe |
|---|---|
| `CLAUDE.md` (raíz o `.claude/`) | Se edita donde esté: añade o actualiza flujo y convenciones, conserva el resto. Si algo se contradice, pregunta |
| `openspec/config.yaml` | Añade solo lo que falte |
| `openspec/specs`, `openspec/changes` | No se tocan |
| `.claude/settings.json`, `.gitignore` | Se combinan, sin quitar nada |
| `.pre-commit-config.yaml`, `commands/git/*` | Se conservan los propios; solo añade los que falten |

Los archivos existentes no se renombran: la convención se aplica a los nuevos.

## Hallazgos comprobados (OpenSpec 2.2.0)
- `openspec init` sobre un proyecto con `CLAUDE.md`, `config.yaml`, specs, `settings.json` y comandos propios dejó todos esos archivos intactos.
- Instala skills y ya no crea comandos `/opsx:*`. Se invocan como `/openspec-explore`, `/openspec-propose`, `/openspec-apply-change`, `/openspec-update-change`, `/openspec-sync-specs` y `/openspec-archive-change`. El template usa estos nombres.
- También crea una copia de los skills en `.agents/skills/`.

- `openspec update` sobre una copia de los archivos de un proyecto real borra los seis comandos `/opsx:*`, actualiza los skills de 1.13.2 a 2.2.0 y conserva `/git:*` y `config.yaml`.
- Copier 9.19.2 funciona en Windows con `uvx copier`: selección múltiple, archivos opcionales y bloques por tecnología. `copier update` conservó una línea añadida a mano en `CLAUDE.md`.

## Resultado de las pruebas (2026-12-25)
- **Proyecto nuevo:** los pasos del README funcionan, y el primer commit pasa todos los hooks.
- **Proyecto de ejemplo con reglas propias:** no se perdió ninguna regla, permiso ni entrada. Repetir el skill no duplica nada.
- **`copier update` en un proyecto combinado:** añade lo nuevo y marca conflicto solo en las líneas que el proyecto había personalizado.
- **Copia de un proyecto real:** dedujo bien stack, `develop`, commits y ramas. Se combinaron `openspec/config.yaml` y `.gitignore`, y `openspec validate` siguió en 63 de 63.
- **Sin comprobar:** la combinación de `.claude/CLAUDE.md`, `.claude/settings.json` y `.pre-commit-config.yaml` en un proyecto real. Claude Code pide permiso para escribir en esas rutas y las sesiones de prueba, no interactivas, no podían mostrarlo.

## Decisiones mías, corrígelas si no encajan
- El template configura el flujo; no crea código base.
- `settings.json` deniega leer `.env` y credenciales, y también `--no-verify`. `git push` y `git merge` piden confirmación. Los patrones de Bash reducen el riesgo, pero no cubren todas las variantes de un comando.
- Se empieza con las cuatro tecnologías que ya se usan; "otra" deja huecos marcados en `CLAUDE.md`.

## Cómo se prueba
1. Proyecto nuevo con valores por defecto, con cada tecnología y con convenciones personalizadas.
2. Los hooks aceptan un commit y un archivo correctos y rechazan los incorrectos.
3. Proyecto de ejemplo con `CLAUDE.md` y `settings.json` propios: no se pierde nada.
4. Copia de un proyecto real (sin `.env` ni datos): conserva sus reglas y specs, y deduce bien sus convenciones.
5. Ejecutarlo dos veces no duplica nada.
