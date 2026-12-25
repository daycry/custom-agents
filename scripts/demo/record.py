"""Record the sample terminal session with VHS and publish both local files."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

# Los programas externos se buscan solo en las carpetas absolutas del PATH.
vars(os).setdefault("_entorno_del_usuario", {
    k: os.environ.get(k) for k in ("PATH", "NoDefaultCurrentDirectoryInExePath")})
os.environ.update(NoDefaultCurrentDirectoryInExePath="1", PATH=os.pathsep.join(d for d in (
    e.strip('"') if os.name == "nt" else e for e in os.environ.get("PATH", os.defpath).split(os.pathsep))
    if os.path.isabs(d)) or os.sep)


DEMO = Path(__file__).resolve().parent
ROOT = DEMO.parent.parent
TAPE = ROOT / "docs/demo/demo.tape"
OUTPUT_DIR = ROOT / "dist/demo"
STEM = "custom-agents-demo"
PACKAGES = {
    "vhs": "charmbracelet.vhs",
    "ttyd": "tsl0922.ttyd",
    "ffmpeg": "Gyan.FFmpeg.Essentials",
}
HELPERS = ("agent-kits/shared/ledger-lint.py",
           "skills/roadmap-dashboard/scripts/build_dashboard.py")


def tool_path():
    extra = os.environ.get("DEMO_TOOLS_PATH", "").split(os.pathsep)
    return os.pathsep.join(str(Path(directory).absolute())
                           for directory in [*extra, *os.get_exec_path()] if directory)


def install_hint(tool):
    if os.name == "nt":
        return f"winget install --id {PACKAGES[tool]} -e"
    if sys.platform == "darwin":
        return "brew install vhs"  # The formula includes ttyd and ffmpeg.
    return f"brew install vhs or install {tool} using your distribution's packages"


def stage_windows_bash(fixture, path):
    ttyd = shutil.which("ttyd.exe", path=path)
    if ttyd is None:
        return path

    # CreateProcessW can find the WSL bash.exe in System32 before Git Bash.
    # Launch ttyd beside Git Bash so its application directory wins that lookup.
    for directory in map(Path, path.split(os.pathsep)):
        for bin_dir in (directory, directory.parent / "usr/bin"):
            bash = bin_dir / "bash.exe"
            if bash.is_file() and (bin_dir / "msys-2.0.dll").is_file():
                shutil.copy2(bash, fixture / bash.name)
                shutil.copy2(ttyd, fixture / "ttyd.exe")
                return os.pathsep.join((str(fixture), str(bin_dir), path))
    return path


def publish(staging):
    mp4 = staging / f"{STEM}.mp4"
    gif = staging / f"{STEM}.gif"
    if not mp4.is_file() or not gif.is_file():
        raise ValueError("VHS must produce both an MP4 and a GIF")
    if not 100_000 < mp4.stat().st_size < 20_000_000:
        raise ValueError("MP4 must be larger than 100 KB and smaller than 20 MB")
    if gif.stat().st_size == 0:
        raise ValueError("VHS produced an empty GIF")

    # Serialize publishers. Closing the handle releases the OS lock on both platforms.
    with (OUTPUT_DIR / ".record.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

        final_gif = OUTPUT_DIR / gif.name
        backup = staging / "previous.gif"
        if final_gif.exists():
            shutil.copy2(final_gif, backup)
        gif.replace(final_gif)
        try:
            mp4.replace(OUTPUT_DIR / mp4.name)
        except OSError:
            if backup.exists():
                backup.replace(final_gif)
            else:
                final_gif.unlink()
            raise


def record(vhs, path):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    # Keeping staging on the destination filesystem makes each rename atomic.
    with TemporaryDirectory(prefix=".record-", dir=OUTPUT_DIR) as temporary:
        staging = Path(temporary)
        fixture = staging / "fixture"
        home = staging / "home"
        shutil.copytree(DEMO / "fixture", fixture)
        home.mkdir()
        for helper in HELPERS:
            shutil.copyfile(ROOT / helper, fixture / Path(helper).name)

        if os.name == "nt":
            path = stage_windows_bash(fixture, path)
        # Keep the caller's profile available to the browser. The tape uses
        # DEMO_HOME to isolate the shell while recording is hidden.
        env = {**os.environ, "PATH": path, "DEMO_HOME": home.as_posix(), "PS1": "> ",
               "DEMO_PYTHON": Path(sys.executable).as_posix(), "PYTHONIOENCODING": "utf-8",
               "VHS_PUBLISH": "false"}
        env.pop("PROMPT_COMMAND", None)
        subprocess.run(
            [vhs, str(TAPE), "-o", f"../{STEM}.mp4", "-o", f"../{STEM}.gif"],
            cwd=fixture, env=env, stdin=subprocess.DEVNULL, check=True,
        )
        publish(staging)


def main():
    path = tool_path()
    tools = {name: shutil.which(name, path=path) for name in PACKAGES}
    missing = [name for name, executable in tools.items() if not executable]
    if missing:
        for tool in missing:
            print(f"Missing {tool}. Install it with {install_hint(tool)}.", file=sys.stderr)
        return 2
    try:
        record(tools["vhs"], path)
    except subprocess.CalledProcessError as error:
        print(f"VHS recording failed with exit {error.returncode}.", file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f"Could not save the demo recording: {error}", file=sys.stderr)
        return 1
    print(f"Created dist/demo/{STEM}.mp4 and dist/demo/{STEM}.gif")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
