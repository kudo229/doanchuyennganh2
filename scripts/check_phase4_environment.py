"""Report readiness without importing/downloading AI models."""
import importlib.util
import json
import platform
import sys

modules = {name:importlib.util.find_spec(name) is not None for name in ("torch", "transformers", "sentencepiece")}
print(json.dumps({"python":platform.python_version(), "executable":sys.executable,
                  "textrank_ready":sys.version_info >= (3, 10), "vit5_dependencies_present":all(modules.values()),
                  "modules":modules, "model_weights_checked":False, "cuda_checked":False}, indent=2))
