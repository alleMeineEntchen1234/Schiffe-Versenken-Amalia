import pathlib
import json
from pydantic import BaseModel
from typing import Any


class config(BaseModel):
    class SentryConfig(BaseModel):
        backend_config: dict | None = None
        frontend_url: str | None = None

    sentry: SentryConfig = SentryConfig()

    is_prod: bool = False

    live_reload: bool = False

    build_on_startup: bool = False

    fastapi_options: dict[str, Any] = {}


env_file_path = pathlib.Path(__file__).parent / "env.json"
schema_file_path = pathlib.Path(__file__).parent / "env.generated.schema.json"


def write_schema():
    with open(pathlib.Path(__file__).parent / "env.generated.schema.json", "w") as f:
        json.dump(config.model_json_schema(), f)


def load_env():
    if not schema_file_path.exists():
        write_schema()
    if env_file_path.exists():
        with open(env_file_path, "r") as f:
            d = json.load(f)
    else:
        d = {}

    env = config.model_validate(d)
    should_be_dict = {
        "$schema": str(schema_file_path.relative_to(env_file_path.parent)),
        **env.model_dump(),
    }
    if should_be_dict != d:
        with open(env_file_path, "w") as f:
            json.dump(
                should_be_dict,
                f,
                indent="\t",
            )

    return env


env = load_env()

if __name__ == "__main__":
    write_schema()
