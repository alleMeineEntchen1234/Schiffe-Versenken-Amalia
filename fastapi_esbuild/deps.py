from functools import cache
import json
import pathlib
from typing import Annotated

import httpx
import tarfile
import io

OUT_DIR = pathlib.Path(__file__).parent / "libs"
META_DIR = pathlib.Path(__file__).parent / "meta"


def pkg_folder(package: str, version: str):
    return OUT_DIR / package / version / package


def handle_version(package: str, version: str) -> str:
    import semantic_version

    if version in pkg_meta(package)["dist-tags"].keys():
        version = pkg_meta(package)["dist-tags"][version]

    allowed_versions = []
    for v in map(semantic_version.Version, pkg_meta(package)["versions"].keys()):
        if v in semantic_version.Spec(version):
            allowed_versions.append(v)
    if len(allowed_versions) == 0:
        raise ValueError(f"No version satisfies {version}")

    return str(sorted(allowed_versions)[-1])


@cache
def pkg_meta(package: str) -> dict:
    file = META_DIR / f"{package}.json"
    file.parent.mkdir(exist_ok=True, parents=True)
    if file.exists():
        return json.loads(file.read_text())
    meta_url = f"https://registry.npmjs.org/{package}"
    meta = httpx.get(meta_url).json()
    file.write_text(json.dumps(meta, indent=4))
    return meta


def download(deps: dict[Annotated[str, "package"], Annotated[str, "version"]]):
    subdeps: dict[str, str] = {}
    deps_todo = list(deps.items())
    while len(deps_todo) > 0:
        package, version = deps_todo.pop()
        version = handle_version(package, version)
        assert package not in subdeps or version == subdeps[package], (
            "invalid dependency graph"
        )

        subdeps[package] = version
        for dep_name, dep_version in (
            pkg_meta(package)["versions"][version].get("dependencies", {}).items()
        ):
            deps_todo.append((dep_name, dep_version))

    for package, version in subdeps.items():
        download_single(package, version)

    return {
        package: pkg_folder(package, version) for package, version in subdeps.items()
    }


def download_single(package: str, version: str):
    meta = pkg_meta(package)
    pkg = meta["versions"][version]
    tarball_url = pkg["dist"]["tarball"]
    tgz_data = httpx.get(tarball_url).content
    download_complete_path = pkg_folder(package, version) / "download_complete"
    if (download_complete_path).exists():
        return
    pkg_folder(package, version).mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(tgz_data), mode="r:gz") as tar:
        for member in tar.getmembers():
            member.name = member.name.replace("package/", "", 1)
            tar.extract(member, path=pkg_folder(package, version))
    download_complete_path.touch()
