"""
Loads a module of the source reward straight from disk as a private copy.
The running app imported that reward at 09:30 and never reloads it (no
hot-reload), so a plain import_module would hand back the pre-edit code.
"""

import importlib
import importlib.util
import os

SOURCE_REWARD = "ersal-mojadad-gozareshat-nahaei-mehr-3nafar"
_REWARDS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name):
    package = f"Rewards.{SOURCE_REWARD}"
    importlib.import_module(package)
    spec = importlib.util.spec_from_file_location(
        f"{package}._excel_fresh_{name}", os.path.join(_REWARDS_DIR, SOURCE_REWARD, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    module.__package__ = package
    spec.loader.exec_module(module)
    return module
