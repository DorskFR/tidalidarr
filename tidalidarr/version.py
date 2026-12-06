import tomllib
from pathlib import Path

PYPROJECT = Path(__file__).resolve().parent.parent / "pyproject.toml"


def read_version(path: Path = PYPROJECT) -> str:
    with path.open("rb") as file:
        return tomllib.load(file)["project"]["version"]


VERSION = read_version()
