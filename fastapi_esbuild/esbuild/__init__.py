import os
import pathlib
import shlex
import subprocess
from typing import Union

from .installation import install


class EsBuildLauncher:
    def __init__(
        self,
        auto_install: bool = False,
        bin_path: str | pathlib.Path | None = None,
        cwd: str | pathlib.Path | None = None,
        version: str = "0.12.28",
    ):
        self.auto_install = auto_install
        self.cwd = cwd
        if isinstance(bin_path, str):
            bin_path = pathlib.Path(bin_path)
        self.version = version
        self.bin_path = bin_path or get_bin_path_root() / f"esbuild-{self.version}"

    def run(
        self,
        cli_args: Union[list[str], str],
        cwd: pathlib.Path | None = None,
        env: dict | None = None,
        live_output=False,
    ):
        if self.auto_install and not self.bin_path.exists():
            self.install(self.version)

        if isinstance(cli_args, str):
            cli_args = shlex.split(cli_args)

        cwd_val = cwd or self.cwd or os.getcwd()
        env_val = env if env is not None else None

        if live_output is False:
            output = subprocess.run(
                [str(self.bin_path)] + cli_args,
                cwd=cwd_val,
                env=env_val,
                capture_output=True,
                check=True,
            )
            return output.stdout.decode().strip()
        else:
            output = subprocess.run(
                [str(self.bin_path)] + cli_args,
                cwd=cwd_val,
                env=env_val,
                capture_output=False,
                check=False,
            )
            return output

    def install(self, version="0.12.28"):
        return install(version, self.bin_path)


def get_bin_path_root():
    return pathlib.Path(__file__).parent.resolve() / "bin"
