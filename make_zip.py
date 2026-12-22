import zipfile
from pathlib import Path

project = Path(__file__).resolve().parent
output = project / "cafesoore-deploy.zip"
main_file = project / "main.py"

main_content = """import os
import subprocess
import sys

if __name__ == "__main__":
    subprocess.run(
        [sys.executable, "manage.py", "migrate", "--noinput"],
        check=True,
    )

    os.execvp(
        "gunicorn",
        [
            "gunicorn",
            "config.wsgi:application",
            "--bind",
            "0.0.0.0:8000",
            "--workers",
            "2",
        ],
    )
"""

main_file.write_text(main_content, encoding="utf-8")
print("main.py اصلاح شد (حذف رگومانهای دردسرساز gunicorn)")

include = [
    "config",
    "orders",
    "templates",
    "static",
    "main.py",
    "manage.py",
    "liara.json",
    "requirements.txt",
]

exclude_dirs = {
    "__pycache__",
    ".git",
    ".vscode",
    ".idea",
    ".pytest_cache",
    "venv",
    ".venv",
    "env",
}

exclude_suffixes = {
    ".pyc",
    ".pyo",
    ".pyd",
    ".sqlite3-journal",
    ".bak",
}

if output.exists():
    output.unlink()

with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as z:
    for item in include:
        source = project / item
        if not source.exists():
            raise FileNotFoundError(f"Required item not found: {source}")
        if source.is_file():
            z.write(source, source.name)
            continue
        for path in source.rglob("*"):
            if not path.is_file():
                continue
            relative_path = path.relative_to(project)
            relative_parts = relative_path.parts
            if any(part in exclude_dirs for part in relative_parts):
                continue
            if path.suffix.lower() in exclude_suffixes:
                continue
            if path.name.startswith("."):
                continue
            z.write(path, relative_path.as_posix())

with zipfile.ZipFile(output, "r") as z:
    names = set(z.namelist())

print(f"ZIP Ready: {output}")
print(f"Size: {output.stat().st_size} bytes")
print(f"main.py in ZIP: {'main.py' in names}")
