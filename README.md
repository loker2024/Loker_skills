# Loker Skills

Custom Codex skills live in `~/.codex/skills`. Keep system-managed `.system/`, temporary files and local credentials out of Git.

Before an authorized sync, verify the remote and inspect both sides of the branch. If they diverge, protect local changes and reconcile the differences before pushing. Never force-push over remote work.

```sh
cd "$HOME/.codex/skills"
git remote -v
git fetch origin
git status -sb
git log --left-right --oneline HEAD...origin/main
```

Stage only the intended paths with `git add -- <paths>`. Check `git diff --cached --stat` and `git diff --cached --check` before committing. Push with `git push origin main` and compare `git rev-parse HEAD` with `git ls-remote origin refs/heads/main`.
