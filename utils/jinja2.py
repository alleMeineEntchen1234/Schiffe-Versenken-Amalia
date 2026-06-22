import pathlib
from jinja2.environment import Environment
from jinja2 import FunctionLoader
import re
from fastapi.templating import Jinja2Templates as FastapiJinja2Templates


def template_loader(dir: pathlib.Path, prefix: str = ""):
    def loader(name: str):
        filepath = dir.absolute() / name
        with open(filepath) as f:
            d = f.read()

        def replace(match: re.Match):
            relative_match_name = match.groups()[0]
            return f"{{% include '{prefix}{filepath.parent / relative_match_name}' %}}"

        d = re.sub("{% include (?:'|\")([^'\"]*)(?:'|\") %}", replace, d)
        mtime = filepath.stat().st_mtime

        def uptodate() -> bool:
            try:
                return filepath.stat().st_mtime == mtime
            except OSError:
                return False

        return d, str(filepath), uptodate

    return FunctionLoader(loader)


class Jinja2Templates(FastapiJinja2Templates):
    def __init__(self, directory: str | pathlib.Path):
        super().__init__(
            env=Environment(
                loader=template_loader(pathlib.Path(directory)),
            )
        )
