# Skills

This directory is the versioned source of truth for personal agent skills.

## Layout

- `shared/` contains personal skills and skills managed with `pnpx skills`. `~/.agents/skills` links to this directory.
- `.skill-lock.json` is the global `pnpx skills` registry. `~/.agents/.skill-lock.json` links to it.
- `THIRD_PARTY.md` records upstream sources and license status.
- `licenses/` contains notices required when the vendored skills are redistributed.
- `audit.sh` checks skill structure and common private-data mistakes before publication.

OpenAI-provided Codex skills remain outside this repository. Personal skills belong here. The personal `tmux` skill lives in `shared/tmux`, with `~/.codex/skills/tmux` linked to it by the installer.

The `remote-testing` skill prepares native iPhone install links, Expo connections, and web previews. It lives in `shared/remote-testing`, with a Codex link managed by the installer.

## Updating shared skills

Use the pinned CLI version so updates behave consistently across machines:

```bash
pnpx skills@1.5.23 list -g --json
pnpx skills@1.5.23 update -g -y
./skills/audit.sh
git diff -- skills
```

`pnpx skills` replaces complete skill directories during updates. Do not keep personal edits inside an upstream-managed skill. Copy it under a new name or maintain a fork instead.

The vendored `ai-seo` skill has one packaging compatibility patch: its repository-relative `../../tools/REGISTRY.md` link points to the upstream GitHub file instead. A full upstream update may overwrite this line; `./skills/audit.sh` will then reject the link for escaping the shared skill root.

## Updating Taste

Use the [upstream packaging script](https://github.com/Leonxlnx/taste-skill/blob/bada7b70eb0c0f0d59ebfeac5c3022d54646b0eb/tools/pack.mjs) with Node 22 or later. Run `node tools/pack.mjs` in the upstream checkout and unpack both ZIP files from `.taste-skill/` into `shared/`. These packages include the current design tools, guides, fonts and licenses. They omit the legacy kit and Claude hook.

The registry tracks the two upstream source trees. After a general skills update, rebuild the compact packages at the new revision and update the attribution.

## Installing the links

Run the repository installer:

```bash
./install.sh
```

The installer preserves a pre-existing real file or directory as `<path>.bak`. It refuses to overwrite an existing backup.
