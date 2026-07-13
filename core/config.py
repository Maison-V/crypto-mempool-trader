import json
import os
from pathlib import Path
from typing import Dict, Any, Union
from dotenv import load_dotenv

load_dotenv()


def load_config(path: Union[str, Path] = "config.yaml") -> Dict[str, Any]:
    p = Path(path)
    if not p.exists():
        return {}

    text = p.read_text()

    if p.suffix in (".yaml", ".yml"):
        try:
            import yaml
            return yaml.safe_load(text) or {}
        except ImportError:
            import re
            cfg = {}
            current = cfg
            stack = []
            for line in text.split("\n"):
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                indent = len(line) - len(line.lstrip())
                while stack and stack[-1][1] >= indent:
                    stack.pop()
                if stripped.endswith(":") or stripped.endswith(":"):
                    key = stripped.rstrip(":").strip()
                    val: Any = {}
                    if stack:
                        parent = stack[-1][0]
                        parent[key] = val
                    else:
                        cfg[key] = val
                    stack.append((val, indent))
                else:
                    if ":" in stripped:
                        k, v = stripped.split(":", 1)
                        k, v = k.strip(), v.strip()
                        if v.startswith("#"):
                            v = v.split("#")[0].strip()
                        if v.startswith("[") and v.endswith("]"):
                            v = [x.strip().strip("\"'") for x in v[1:-1].split(",") if x.strip()]
                        elif v.lower() in ("true", "false"):
                            v = v.lower() == "true"
                        else:
                            try:
                                v = int(v)
                            except ValueError:
                                try:
                                    v = float(v)
                                except ValueError:
                                    v = v.strip("\"'")
                        if stack:
                            stack[-1][0][k] = v
                        else:
                            cfg[k] = v
            return cfg
    elif p.suffix == ".json":
        return json.loads(text) or {}
    return {}


def rpc_url(chain: str) -> str:
    key = f"{chain.upper()}_RPC_URL"
    url = os.getenv(key)
    if not url:
        raise ValueError(f"Missing {key} in .env")
    return url


def ws_url(chain: str) -> str:
    key = f"{chain.upper()}_WS_URL"
    url = os.getenv(key)
    if url:
        return url
    ws = rpc_url(chain).replace("https://", "wss://").replace("http://", "ws://")
    return ws


config = load_config()
BASE_DIR = Path(__file__).resolve().parent.parent
