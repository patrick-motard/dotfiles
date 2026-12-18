# Usage

Notes for myself because I forget a lot.

## Chezmoi

- `edit` = open chezmoi dir in editor
- `ma` = chezmoi apply + source zsh files
- `moi` = chezmoi
- `moicd` = go to chezmoi dir

### Private Orca configuration

The public source ignores `~/.orca` and everything below it, including every
bot home. Chezmoi skips these targets on ordinary `add` and `apply`; its
`--force` flag does not override this ignore. The Git rules also ignore the
corresponding Chezmoi source names during ordinary staging.

These are guardrails, not secret scanning: `git add -f` can stage ignored
files, and Git still stages changes to files already tracked. Different source
repositories, custom bot homes outside `~/.orca`, copies under other names,
and existing Git history are not protected by these rules. Review staged
changes before committing or pushing.

Run `python3 tests/test_orca_exclusions.py` to check the rules with synthetic
files in temporary directories. The test requires Git and Chezmoi.

## Tmux

- `t` = attach to the first sesh/tmux session or create one
- `tmux_uninstall_plugins` = remove TPM-managed plugins

## Neovim

- `v` = open Neovim with a per-process socket for editor integrations
- `vv` = choose a Neovim config from `~/.config/nvim-*`
