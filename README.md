# Flow.Launcher.Plugin.Projects

Open the git repositories of your work folders from Flow Launcher in VS Code, Windows Terminal or Git Extensions.

Action keyword: `p`.

## Usage

- `p` lists the most recently used repositories; `p words` filters them by path.
- Enter opens the repository in VS Code. Context menu (Shift+Enter): Windows Terminal, Git Extensions, Explorer, copy path. Only installed tools are shown.

## Settings

Flow Launcher settings > Plugins > Projects.

- `Root folders`: one path per line, searched 3 levels deep (default `~\git`). Dot folders and folders inside a repository are skipped.

## Install

Requires Flow Launcher with Python 3.8+ (Flow can download its own Python). Standard library only, no `pip install`.

```powershell
git clone https://github.com/malys/Flow.Launcher.Plugin.Projects "$env:APPDATA\FlowLauncher\Plugins\Projects"
```

Then restart Flow Launcher.

## Update

Run `git pull` in the plugin folder, then restart Flow Launcher: Flow keeps the plugin running and loads new code only at startup.
Do not use Flow's "Reload Plugin Data": in Flow 2.1.4 it stops the plugins of this type until the next restart.

## Check

```powershell
python main.py --selftest
```

## License

[GPL-3.0-or-later](LICENSE).
