"""Harbor environment that is only a temporary folder on this computer. No container, no extra machine.

Enough for this test: the model is asked by the Harbor agent itself, and the folder only holds the case file
and the answer. Nothing that the model writes is ever run. It gives no isolation, so do not use it for tasks
where a model runs commands.
"""
import asyncio
import os
import re
import shutil
import tempfile
from pathlib import Path

from harbor.environments.base import BaseEnvironment, ExecResult
from harbor.environments.capabilities import EnvironmentCapabilities

TOP = r"(?:app|logs|tests|solution|installed-agent)"
INSIDE = re.compile(rf"(?<![\w./-])/({TOP})(?![\w-])")
ABSOLUTE = re.compile(r"(?<![\w./<-])/[A-Za-z][^\s'\";|&)]*")
SYSTEM = ("/bin/", "/usr/bin/", "/dev/null")


class FolderEnvironment(BaseEnvironment):
    _root = None

    @staticmethod
    def type() -> str:
        return "folder"

    @property
    def capabilities(self) -> EnvironmentCapabilities:
        return EnvironmentCapabilities()

    def _validate_definition(self):
        if not (self.environment_dir / "data/case.json").exists():
            raise FileNotFoundError("data/case.json")

    def _path(self, path) -> Path:
        p = (self._root / str(path).lstrip("/")).resolve()
        if not p.is_relative_to(self._root):
            raise ValueError(f"outside the folder: {path}")
        return p

    def _text(self, s: str) -> str:
        return INSIDE.sub(lambda m: f"{self._root}/{m.group(1)}", s)

    async def start(self, force_build: bool) -> None:
        self._root = Path(tempfile.mkdtemp(prefix="deals-test-")).resolve()
        for d in ("app/data", "app/output", "logs/agent", "logs/verifier", "logs/artifacts", "tests"):
            (self._root / d).mkdir(parents=True)
        shutil.copyfile(self.environment_dir / "data/case.json", self._root / "app/data/case.json")

    async def stop(self, delete: bool):
        if delete and self._root:
            shutil.rmtree(self._root)
            self._root = None

    def _put(self, source: Path, target: Path):
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        if source.suffix == ".sh":
            target.write_text(self._text(source.read_text()))

    async def upload_file(self, source_path, target_path: str):
        self._put(Path(source_path), self._path(target_path))

    async def upload_dir(self, source_dir, target_dir: str):
        for f in Path(source_dir).rglob("*"):
            if f.is_file():
                self._put(f, self._path(target_dir) / f.relative_to(source_dir))

    async def download_file(self, source_path: str, target_path):
        Path(target_path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self._path(source_path), target_path)

    async def download_dir(self, source_dir: str, target_dir):
        shutil.copytree(self._path(source_dir), target_dir, dirs_exist_ok=True)

    async def exec(self, command, cwd=None, env=None, timeout_sec=None, user=None) -> ExecResult:
        mapped = self._text(command)
        for p in ABSOLUTE.findall(mapped):
            if not p.startswith((str(self._root), *SYSTEM)):
                raise ValueError(f"outside the folder: {p}")
        clean = {"PATH": os.environ["PATH"], "HOME": str(self._root), **(self._merge_env(env) or {})}
        proc = await asyncio.create_subprocess_exec(
            "bash", "-c", mapped, cwd=self._path(cwd or "/app"), env=clean,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        try:
            out, err = await asyncio.wait_for(proc.communicate(), timeout_sec)
        except TimeoutError:
            proc.kill()
            raise
        return ExecResult(stdout=out.decode(), stderr=err.decode(), return_code=proc.returncode)
