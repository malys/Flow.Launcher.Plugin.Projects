"""Flow Launcher plugin `Projects`: git repositories under ~/git (keyword `p`).
Enter opens the repository in VS Code. Context menu (Shift+Enter): Windows Terminal, Git Extensions,
Explorer, copy path. Empty query lists the most recently used repositories first.
Standard library only: Flow runs `main.py <JSON-RPC request>` and reads the JSON answer on stdout.
Self-check: `python main.py --selftest`."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata

import cache

DEFAULT_ROOTS = r"~\git"
MAX_DEPTH = 3
LIMIT = 30
NO_WINDOW = subprocess.CREATE_NO_WINDOW


def fold(text):
    """Case and accent insensitive form, for matching."""
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold()) if not unicodedata.combining(c))


def tools():
    """[(label, argv prefix)] of installed tools; the repository path is appended."""
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    code = shutil.which("code")  # ...\Microsoft VS Code\bin\code.cmd
    candidates = [
        ("VS Code", os.path.join(os.path.dirname(os.path.dirname(code)), "Code.exe") if code else "", []),
        ("Windows Terminal", shutil.which("wt") or "", ["-d"]),
        ("Git Extensions", os.path.join(pf, "GitExtensions", "GitExtensions.exe"), ["browse"]),
    ]
    return [(label, [exe] + args) for label, exe, args in candidates if exe and os.path.exists(exe)]


def last_use(path):
    git = os.path.join(path, ".git")
    index = os.path.join(git, "index")
    return os.path.getmtime(index if os.path.exists(index) else git)


def repos(roots):
    """[(path, last use time)] of directories holding `.git`, up to MAX_DEPTH below each root.
    Does not descend into repositories nor dot directories."""
    found = []
    for root in roots:
        stack = [(os.path.expanduser(root), 0)]
        while stack:
            path, depth = stack.pop()
            git = os.path.join(path, ".git")
            if os.path.exists(git):
                found.append((path, last_use(path)))
                continue
            if depth >= MAX_DEPTH:
                continue
            try:
                with os.scandir(path) as entries:
                    stack += [(e.path, depth + 1) for e in entries if e.is_dir() and not e.name.startswith(".")]
            except OSError:
                pass
    return found


def query(text, settings):
    roots = [r for r in ((settings.get("roots") or "").strip() or DEFAULT_ROOTS).splitlines() if r.strip()]
    words = fold(text).split()
    # The folder scan is kept 5 minutes; the last use time stays live, so the order follows your work
    paths = cache.cached("Projects", "\n".join(roots), lambda: [p for p, _ in repos(roots)], ttl=300)
    found = [(p, last_use(p)) for p in paths if all(w in fold(p) for w in words) and os.path.isdir(p)]
    found.sort(key=lambda r: (not words or not fold(os.path.basename(r[0])).startswith(words[0]), -r[1]))
    default = (tools() or [("Explorer", None)])[0][0]
    return [{
        "Title": os.path.basename(path),
        "SubTitle": f"{default} · {path}",
        "IcoPath": path,
        "Score": LIMIT - rank,
        "JsonRPCAction": {"method": "run", "parameters": [0, path]},
        "ContextData": path,
    } for rank, (path, _) in enumerate(found[:LIMIT])]


def context_menu(path):
    menu = [(label, "run", i) for i, (label, _) in enumerate(tools())]
    menu += [("Explorer", "explore", 0), ("Copy path", "copy", 0)]
    return [{"Title": label, "SubTitle": path, "IcoPath": path,
             "JsonRPCAction": {"method": method, "parameters": [arg, path]}} for label, method, arg in menu]


def run(index, path):
    found = tools()
    if index < len(found):
        subprocess.Popen(found[index][1] + [path], creationflags=NO_WINDOW, cwd=path)
    else:
        os.startfile(path)


def selftest():
    cache.ROOT = None  # tests never touch the real cache
    with tempfile.TemporaryDirectory() as root:
        for d in (r"a\repo1\.git", r"a\repo1\nested\.git", r"b\c\repo2\.git", r".hidden\repo3\.git", r"x\y\z\w\deep\.git"):
            os.makedirs(os.path.join(root, d))
        names = sorted(os.path.relpath(p, root) for p, _ in repos([root]))
        assert names == [r"a\repo1", r"b\c\repo2"], names
    assert all(os.path.exists(argv[0]) for _, argv in tools())
    print("selftest ok, tools:", [label for label, _ in tools()])


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
        sys.exit()
    request = json.loads(sys.argv[1])
    method, params = request.get("method"), request.get("parameters") or []
    if method in ("query", "context_menu"):
        answer = query(params[0], request.get("settings") or {}) if method == "query" else context_menu(params[0])
        sys.stdout.buffer.write(json.dumps({"result": answer}).encode("utf-8"))
    elif method == "run":
        run(*params)
    elif method == "explore":
        os.startfile(params[1])
    elif method == "copy":
        subprocess.run(["clip"], input=params[1].encode("utf-16"), creationflags=NO_WINDOW, check=False)
