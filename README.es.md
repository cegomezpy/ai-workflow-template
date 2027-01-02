# Template de flujo: OpenSpec planifica, Superpowers ejecuta

[Read in English](README.md)

Prepara un proyecto, nuevo o ya empezado, para trabajar con Claude Code así:

| Fase | Qué se usa |
|---|---|
| Explorar una idea | `/openspec-explore` |
| Propuesta, specs, diseño y tareas | `/openspec-propose` |
| Implementar | `/openspec-apply-change` + TDD de Superpowers |
| Implementar varios changes sin supervisión | `/run-changes` |
| Verificar y revisar | Superpowers |
| Cerrar | `/openspec-archive-change` |

Solo configura el flujo. No crea código, Docker ni CI.

## Requisitos

- [uv](https://docs.astral.sh/uv/), git y Node.js
- OpenSpec 2.x: `npm install -g @fission-ai/openspec`
- Superpowers en Claude Code: `/plugin install superpowers@claude-plugins-official`

## Proyecto nuevo

```
uvx copier copy --trust gh:cegomezpy/ai-workflow-template mi-proyecto
```

Responde las preguntas y abre Claude Code en `mi-proyecto`. El comando ya crea el repositorio con la rama que elijas (`main` por defecto), instala los skills de OpenSpec, hace el primer commit e instala los hooks de pre-commit. La primera vez tarda unos minutos, porque los descarga.

`--trust` permite que el template ejecute esos pasos, que están en `scripts/setup_project.py`. Si falla alguno, te dice qué comandos faltan. Si la carpeta ya tenía archivos o está dentro de un repositorio, solo crea los archivos del template y no toca git.

## Proyecto ya empezado

Instala el skill una vez por máquina (Windows):

```
git clone https://github.com/cegomezpy/ai-workflow-template.git
cd ai-workflow-template
powershell -ExecutionPolicy Bypass -File install.ps1
```

Después abre Claude Code en tu proyecto y ejecuta:

```
/init-workflow
```

Claude deduce las respuestas de tu código y del historial de git, te enseña qué va a cambiar y espera tu aprobación. Conserva tus reglas, permisos y specs, y no hace commits.

## Ejecutar todos los changes pendientes

Cuando tengas varios changes planificados y con commit hecho:

```
/run-changes sonnet
```

1. Claude te enseña el orden, las ramas y las tareas, y espera tu aprobación.
2. Implementa cada change en una sesión nueva con el modelo que indiques, siguiendo `CLAUDE.md`: TDD, verificación y review. Cada rama sale de la anterior.
3. Si un change no se puede terminar, la cadena se detiene ahí. Se comprueba en el repositorio: tareas completas, todo con commit y specs válidos.
4. Al final te guía en la auditoría, change por change. Nada se archiva, ni se hace push o merge, sin tu aprobación.

Los informes quedan en `.workflow/runs/`, fuera de git. No edites la carpeta mientras se ejecuta.

Las sesiones usan el modo `auto` de Claude Code: editan, ejecutan comandos y hacen commits sin preguntar, y lo que necesitaría tu permiso se deniega. Los bloqueos reducen el riesgo, pero no cubren todas las variantes de un comando. Por eso el skill no se incluye si eliges aprobar cada commit.

## Qué puedes elegir

- **Proyecto:** tecnologías (Django/DRF, React + TypeScript, Python + uv, C++/CMake, otra) y arquitectura.
- **Flujo:** idioma de las respuestas, TDD, code review, arreglos triviales, commits, rama base y pre-commit.
- **Convenciones:** nombres de archivos por tecnología, formato e idioma de los commits, ramas, idioma del código y de los specs, nombres de tests y texto libre.

Con pre-commit, los commits con formato incorrecto y los archivos nuevos mal nombrados se rechazan. Se aceptan siempre los nombres que imponen las herramientas, como `vite.config.ts` o `__init__.py`. En React también se ejecuta el ESLint de tu proyecto; si no tiene configuración, se omite. Las reglas están en `.workflow/conventions.json`. El resto de convenciones son instrucciones para Claude.

## Llevar mejoras del template a un proyecto

Con todo guardado en git, dentro del proyecto:

```
uvx copier update --trust --defaults
```

Conserva tus cambios. Si algo choca, lo marca como un conflicto de git. Copier busca el template en la dirección guardada en `.copier-answers.yml`.

`copier update` toma la última etiqueta de versión. Para publicar una mejora: haz commit, crea una etiqueta y súbelas, por ejemplo `git tag v0.2.0` y `git push origin main v0.2.0`.

## Añadir una tecnología

1. Añádela a `technologies` en `copier.yml`.
2. Crea `includes/tech/<nombre>.md` con sus convenciones y comandos de test y lint.
3. Añade su nombre en `template/openspec/config.yaml.jinja` y, si los necesita, sus entradas en `.gitignore.jinja`, `.pre-commit-config.yaml.jinja` y `.workflow/conventions.json.jinja`.
4. Añade su comando de test a `tests/test_claude_md.py` y ejecuta `uv run pytest`.

## Desarrollo

`uv run pytest` ejecuta todo. `uv run pytest -m "not slow"` omite la prueba que instala los hooks. El diseño está en `docs/design.md`.

Para probar cambios sin publicarlos, usa la ruta absoluta de tu copia en lugar de `gh:cegomezpy/ai-workflow-template`, o `install.ps1 -Source .` para el skill.

## Licencia

[MIT](LICENSE)
