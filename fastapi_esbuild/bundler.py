import json
import mimetypes
import pathlib
import subprocess

from fastapi.templating import Jinja2Templates
from jinja2 import (
    BaseLoader,
    ChoiceLoader,
    Environment,
    FileSystemLoader,
    PrefixLoader,
    nodes,
)
from jinja2.ext import Extension

from fastapi_esbuild.deps import download as download_deps

from . import esbuild
from fastapi import HTTPException, Request, Response

from typing import Any, Callable, Optional
from pydantic import BaseModel, Field

from functools import cache

import tempfile
import shutil


class Metafile(BaseModel):
    class InputFile(BaseModel):
        class ImportItem(BaseModel):
            path: str
            kind: str
            external: Optional[bool] = None
            original: Optional[str] = None
            with_: Optional[dict[str, str]] = Field(default=None, alias="with")

        bytes: int
        imports: list[ImportItem]
        format: Optional[str] = None
        with_: Optional[dict[str, str]] = Field(default=None, alias="with")

    inputs: dict[str, InputFile]

    class OutputFile(BaseModel):
        bytes: int

        class OutputInput(BaseModel):
            bytesInOutput: int

        inputs: dict[str, OutputInput]

        class OutputImport(BaseModel):
            path: str
            kind: str
            external: Optional[bool] = None

        imports: list[OutputImport]
        exports: list[str] = Field(default_factory=list)
        entryPoint: Optional[str] = None
        cssBundle: Optional[str] = None

    outputs: dict[str, OutputFile]


class Config(BaseModel):
    esbuild_version: str = "0.28.1"
    minify: bool
    sourcemap: bool
    build_on_startup: bool = False
    loaders: dict[str, str] = Field(
        default_factory=lambda: {
            ".png": "dataurl",
            ".jpg": "dataurl",
            ".jpeg": "dataurl",
            ".svg": "dataurl",
            ".gif": "dataurl",
            ".webp": "dataurl",
            ".mp3": "dataurl",
            ".module.css": "local-css",
        }
    )
    target: list[str] = Field(
        default_factory=lambda: [
            "chrome111",
            "firefox114",
            "safari16.4",
            "edge111",
        ]
    )


TEMPLATES_DIR = pathlib.Path(__file__).parent / "templates"


class ContextChanger(Extension):
    tags = {"render"}

    def parse(self, parser):
        lineno = next(parser.stream).lineno  # consume "render"

        # First argument: template name
        template_node = parser.parse_expression()

        # Optional second argument: context dict
        if parser.stream.skip_if("name:with"):
            context_node = parser.parse_expression()
        else:
            # default empty dict if not provided
            context_node = nodes.Dict(lineno=lineno)

        return nodes.CallBlock(
            self.call_method("_render_template", [template_node, context_node]),
            [],
            [],
            [],
        ).set_lineno(lineno)

    def _render_template(self, template_name, context, caller):
        # context is fully isolated
        tmpl = self.environment.get_template(template_name)
        return tmpl.render(context)


class Bundler:
    def __init__(
        self,
        config: Config,
        frontend_dir: pathlib.Path,
        user_templates: pathlib.Path | BaseLoader | None = None,
        user_template_ctx: dict[str, Any]
        | Callable[[Request], dict[str, Any]]
        | None = None,
        deps: dict[str, str] | None = None,
        dist_dir: pathlib.Path | None = None,
        esbuild_version: str = "0.28.1",
    ):
        self.user_template_ctx = (
            user_template_ctx
            if callable(user_template_ctx)
            else (lambda _: user_template_ctx if user_template_ctx is not None else {})
        )
        self.templates = Jinja2Templates(
            env=Environment(
                extensions=[ContextChanger],
                loader=ChoiceLoader(
                    [
                        *(
                            [
                                PrefixLoader(
                                    {
                                        "user_templates": (
                                            FileSystemLoader(user_templates)
                                            if isinstance(user_templates, pathlib.Path)
                                            else user_templates
                                        )
                                    }
                                )
                            ]
                            if user_templates is not None
                            else []
                        ),
                        FileSystemLoader(TEMPLATES_DIR),
                    ]
                ),
            )
        )

        self.deps = cache(
            (lambda: deps)
            if deps is not None
            else lambda: json.loads((frontend_dir / "package.json").read_text())[
                "dependencies"
            ]
        )
        self.frontend_dir = frontend_dir
        self.esbuild_version = esbuild_version
        self.dist_dir = (
            pathlib.Path(tempfile.mkdtemp()) if dist_dir is None else dist_dir
        )
        self.tsconfig_path = pathlib.Path(tempfile.mkstemp(".json")[1])
        self.build_files: list[str] = []
        self.config = config
        self.build = cache(self.__build_nocache)

    @property
    def metafile_path(self):
        return self.dist_dir / "meta.json"

    def normalize_dist_path(self, path: str):
        return str((self.frontend_dir / path).resolve().relative_to(self.dist_dir))

    def gen_out_path_map(self, meta: Metafile):
        out_path_map: dict[str, str] = {}
        for out_path, data in meta.outputs.items():
            if data.entryPoint is not None:
                out_path_map[data.entryPoint] = self.normalize_dist_path(out_path)
        return out_path_map

    @property
    def launcher(self):
        return esbuild.EsBuildLauncher(
            auto_install=True, cwd=self.frontend_dir, version=self.esbuild_version
        )

    def __build_nocache(
        self,
    ) -> tuple[Metafile, dict[str, str], dict[str, tuple[bytes, str, list[str]]]]:
        """use the cached function (build)"""
        self.tsconfig_path.write_text(
            json.dumps(
                {
                    "compilerOptions": {
                        "paths": {
                            **{
                                name: [str(path)]
                                for name, path in download_deps(self.deps()).items()
                            },
                            **{
                                f"{name}/*": [str(path / "*")]
                                for name, path in download_deps(self.deps()).items()
                            },
                        }
                    },
                }
            )
        )
        build_args = (
            [str(self.frontend_dir / file) for file in self.build_files]
            + [
                "--bundle",
                f"--outdir={self.dist_dir}",
                *(["--minify"] if self.config.minify else []),
                *(["--sourcemap"] if self.config.sourcemap else []),
                "--entry-names=[name]-[hash]",
                f"--metafile={self.metafile_path}",
                "--format=esm",
                f"--tsconfig={self.tsconfig_path}",
            ]
            + [f"--target={','.join(self.config.target)}"]
            + [
                f"--loader:{ext}={loader_type}"
                for ext, loader_type in self.config.loaders.items()
            ]
        )
        try:
            self.launcher.run(build_args)
        except subprocess.CalledProcessError:
            print(
                f"to reproduce the error, run:\n"
                f"{' '.join([str(arg) for arg in [self.launcher.bin_path, *build_args]])}"
            )
            raise
        meta = Metafile.model_validate_json(self.metafile_path.read_text())

        out_files: dict[str, tuple[bytes, str, list[str]]] = {}

        for out_path, d in meta.outputs.items():
            normalized_path = self.normalize_dist_path(out_path)

            media_type, _ = mimetypes.guess_type(normalized_path)

            out_files[normalized_path] = (
                (self.dist_dir / normalized_path).read_bytes(),
                media_type or "application/octet-stream",
                [self.normalize_dist_path(d.cssBundle)]
                if d.cssBundle is not None
                else [],
            )

        return meta, self.gen_out_path_map(meta), out_files

    def out_path_map(self):
        _, out_path_map, _ = self.build()
        return out_path_map

    def url_from_built_file(self, file: str):
        from utils import url_for  # TODO: remove

        return url_for(self.get_file, path=file)

    def path_for_js(self, file: str):
        return self.url_from_built_file(self.out_path_map()[file])

    def get_file(self, path: str):
        _, _, out_files = self.build()
        if path not in out_files:
            raise HTTPException(status_code=404)

        content, media_type, _ = out_files[path]

        return Response(
            content,
            media_type=media_type,
            headers={"cache-control": "max-age=31536000"},
        )

    def build_header(self, path: str):
        _, out_path_map, out_files = self.build()
        files: set[str] = set()
        files_todo: set[str] = {out_path_map[path]}
        while len(files_todo) > 0:
            file = files_todo.pop()
            files.add(file)
            for dep in out_files[file][2]:
                files_todo.add(dep)
        return [(self.url_from_built_file(file), out_files[file][1]) for file in files]

    def add_build_file(self, file: str):
        self.build_files.append(file)
        self.build.cache_clear()

    def spa_response(self, request: Request, file: str, title: str):
        files = self.build_header(file)

        return self.templates.TemplateResponse(
            request,
            "built.html",
            {
                "files": files,
                "title": title,
                "ctx": self.user_template_ctx(request),
            },
        )

    def reload(self):
        self.build.cache_clear()
        self.deps.cache_clear()

    def startup(self):
        if self.config.build_on_startup:
            self.build()

    def shutdown(self):
        shutil.rmtree(self.dist_dir)
        self.tsconfig_path.unlink(True)
