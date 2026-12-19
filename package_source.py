"""Create a portable source archive using an explicit allowlist."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
SOURCES = [
    ".dockerignore",
    ".env.example",
    ".github/workflows/ci.yml",
    ".gitignore",
    ".vscode/extensions.json",
    ".vscode/launch.json",
    ".vscode/settings.json",
    ".vscode/tasks.json",
    "Dockerfile",
    "README.md",
    "pyproject.toml",
    "requirements.txt",
    "replay.py",
    "package_source.py",
    "signaldesk/*.py",
    "signaldesk/static/*.css",
    "signaldesk/static/*.js",
    "signaldesk/static/*.html",
    "signaldesk/static/*.svg",
    "tests/*.py",
    "tests/browser.cjs",
    "playbooks/*.md",
    "docs/reference.md",
    "docs/pilot.md",
    "docs/runbook.md",
    "docs/workbench.png",
    "docs/comparison.png",
    "docs/mobile.png",
    "reports/baseline.json",
    "reports/offline.json",
    "reports/offline.md",
]


def package():
    archive = ROOT / "SignalDesk-source.zip"
    files = []
    for pattern in SOURCES:
        matches = sorted(ROOT.glob(pattern))
        if not matches:
            raise FileNotFoundError(pattern)
        for file in matches:
            if (
                not file.is_file()
                or file.is_symlink()
                or not file.resolve().is_relative_to(ROOT)
            ):
                raise ValueError(file)
            files.append(file)
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as z:
        for file in files:
            z.write(file, Path("SignalDesk") / file.relative_to(ROOT))
    with ZipFile(archive) as z:
        assert z.testzip() is None
        print(archive.name, len(z.namelist()), "files", archive.stat().st_size, "bytes")


if __name__ == "__main__":
    package()
