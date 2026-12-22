set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command"]

python := env_var_or_default("SKILLS_SYNC_PYTHON", if os_family() == "windows" { "python" } else { "python3" })

# Reconcile this source checkout; Git refresh is a separate operation.
[unix]
sync *args:
    {{quote(python)}} "{{justfile_directory()}}/scripts/sync_skills.py" --collection "{{justfile_directory()}}" {{args}}

# Reconcile this source checkout; Git refresh is a separate operation.
[windows]
sync *args:
    & "{{python}}" "{{justfile_directory()}}/scripts/sync_skills.py" --collection "{{justfile_directory()}}" {{args}}; exit $LASTEXITCODE

[unix]
sync-dry-run *args:
    {{quote(python)}} "{{justfile_directory()}}/scripts/sync_skills.py" --collection "{{justfile_directory()}}" --dry-run {{args}}

[windows]
sync-dry-run *args:
    & "{{python}}" "{{justfile_directory()}}/scripts/sync_skills.py" --collection "{{justfile_directory()}}" --dry-run {{args}}; exit $LASTEXITCODE

# List global skills available to the two intended agents.
[unix]
list:
    npx --yes skills@1.7.0 list --global --agent claude-code --agent codex

# List global skills available to the two intended agents.
[windows]
list:
    npx --yes skills@1.7.0 list --global --agent claude-code --agent codex; exit $LASTEXITCODE

# Explicit user removal; applies to these agents, regardless of collection ownership.
[unix]
remove name:
    npx --yes skills@1.7.0 remove {{quote(name)}} --global --agent claude-code codex --yes

# Explicit user removal; applies to these agents, regardless of collection ownership.
[windows]
remove name:
    npx --yes skills@1.7.0 remove "{{name}}" --global --agent claude-code codex --yes; exit $LASTEXITCODE

[unix]
test:
    {{quote(python)}} -m unittest discover -s tests -v

[windows]
test:
    & "{{python}}" -m unittest discover -s tests -v; exit $LASTEXITCODE

# Regenerate light and dark README diagrams with Archify (override with ARCHIFY=/path/to/archify).
[unix]
readme-diagrams:
    "{{justfile_directory()}}/scripts/build_readme_diagrams.sh"
