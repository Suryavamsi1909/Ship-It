from pathlib import Path


class WorkspaceFS:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def resolve(self, relative: str) -> Path:
        target = (self.root / relative).resolve()
        if target != self.root and self.root not in target.parents:
            raise PermissionError("Path is outside the project workspace.")
        return target

    def write(self, relative: str, content: str) -> str:
        path = self.resolve(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return relative.replace("\\", "/")

    def read(self, relative: str) -> str:
        path = self.resolve(relative)
        if not path.is_file():
            raise FileNotFoundError(relative)
        return path.read_text(encoding="utf-8", errors="replace")

    def list_files(self) -> list[dict]:
        files = []
        for path in sorted(self.root.rglob("*")):
            if not path.is_file():
                continue
            if any(part in {".git", "__pycache__", ".pytest_cache", "node_modules"} for part in path.parts):
                continue
            files.append({"path": path.relative_to(self.root).as_posix(), "bytes": path.stat().st_size})
        return files
