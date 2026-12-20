"""Launch an external Colab CLI. On Windows, map only known local operands to WSL."""
from __future__ import annotations

import os
from pathlib import Path, PureWindowsPath
import shutil
import subprocess
import sys


# Option names are scoped to the command that consumes them.
LOCAL = {
    "": {"--config", "--client-oauth-config", "-c"},
    "exec": {"-f", "--file", "--output-image"},
    "repl": {"--output-image"},
    "install": {"-r", "--requirements"},
    "log": {"-o", "--output"},
    "ssh": {"-i", "--identity"},
}
VALUE = {"--auth", "-s", "--session", "--gpu", "--tpu", "--env", "--limit", "-n", "-t", "--type"}
SWITCH = {"--high-mem", "--keep", "--proxy-mode", "--help", "-h", "--version"}
# Index of the local operand. Other positional values belong to the VM or the script.
OPERAND = {"run": 0, "upload": 0, "download": 1}


def to_wsl_path(value: str) -> str:
    """Use the standard drive mount. Leave explicit Linux paths and stdin alone."""
    if value in ("", "-") or value.startswith("/"):
        return value
    if value.startswith("\\\\"):
        raise ValueError("UNC paths require an explicit, accessible WSL mount.")
    path = PureWindowsPath(os.path.abspath(value))
    if not path.is_absolute() or len(path.drive) != 2:
        raise ValueError("Use a drive path or a mounted absolute Linux path.")
    return "/".join(("/mnt", path.drive[0].lower(), *path.parts[1:]))


def translate_args_for_wsl(args: list[str]) -> list[str]:
    """Translate global paths, then the command's own options and local operand."""
    result = args.copy()
    command = ""
    position = 0
    named = True
    i = 0
    while i < len(args):
        word = args[i]
        if named and word == "--":
            if command not in OPERAND:
                break  # e.g. the remote command after ssh --
            named = False
        elif named and word.startswith("-") and word != "-":
            option, eq, value = word.partition("=")
            local = option in LOCAL.get(command, ())
            if local or option in VALUE:
                if eq:
                    if local:
                        result[i] = option + eq + to_wsl_path(value)
                else:
                    i += 1
                    if local and i < len(args):
                        result[i] = to_wsl_path(args[i])
            elif option not in SWITCH and not eq:
                # A new flag may consume a value. Never guess which token is a path.
                break
        elif not command:
            command = word
            if command not in LOCAL and command not in OPERAND:
                break
        elif command in OPERAND:
            if position == OPERAND[command]:
                result[i] = to_wsl_path(word)
            position += 1
            if command == "run" or position == 2:
                break  # run SCRIPT [ARGS...]: everything after SCRIPT is opaque
        i += 1
    return result


def invocation(argv: list[str]) -> list[str]:
    if os.name == "nt":
        distro = os.getenv("COLAB_WSL_DISTRO") or "Ubuntu"
        # Fixed shell code. User input is passed only as separate argv elements.
        return [
            "wsl.exe", "--distribution", distro, "--exec", "bash", "-c",
            'exec "$HOME/.local/bin/colab" "$@"', "colab",
            *translate_args_for_wsl(argv),
        ]
    binary = shutil.which("colab") or str(Path.home() / ".local/bin/colab")
    return [binary, *argv]


def main() -> int:
    try:
        # Inherit all streams, including diagnostics in the original encoding.
        return subprocess.run(invocation(sys.argv[1:]), check=False).returncode
    except ValueError as exc:
        print(f"colab launcher: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"colab launcher: {exc}", file=sys.stderr)
        return 127 if isinstance(exc, FileNotFoundError) else 126


if __name__ == "__main__":
    sys.exit(main())
