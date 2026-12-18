set windows-shell := ["cmd.exe", "/c"]

python := env_var_or_default("SKILLS_SYNC_PYTHON", if os_family() == "windows" { "python" } else { "python3" })

# Reconcile this source checkout; Git refresh is a separate operation.
[unix]
sync *args:
    {{quote(python)}} "{{justfile_directory()}}/scripts/sync_skills.py" --collection "{{justfile_directory()}}" {{args}}

# Reconcile this source checkout; Git refresh is a separate operation.
[windows]
sync *args:
    call "{{python}}" "{{justfile_directory()}}/scripts/sync_skills.py" --collection "{{justfile_directory()}}" {{args}}

[unix]
sync-dry-run *args:
    {{quote(python)}} "{{justfile_directory()}}/scripts/sync_skills.py" --collection "{{justfile_directory()}}" --dry-run {{args}}

[windows]
sync-dry-run *args:
    call "{{python}}" "{{justfile_directory()}}/scripts/sync_skills.py" --collection "{{justfile_directory()}}" --dry-run {{args}}

# List global skills available to the two intended agents.
list:
    npx --yes skills@1.7.0 list --global --agent claude-code --agent codex

# Explicit user removal; applies to these agents, regardless of collection ownership.
[unix]
remove name:
    npx --yes skills@1.7.0 remove {{quote(name)}} --global --agent claude-code codex --yes

# Explicit user removal; applies to these agents, regardless of collection ownership.
[windows]
remove name:
    call npx --yes skills@1.7.0 remove "{{name}}" --global --agent claude-code codex --yes

[unix]
test:
    {{quote(python)}} -m unittest discover -s tests -v

[windows]
test:
    call "{{python}}" -m unittest discover -s tests -v
