"""Rebuilds every generated asset and the level. See README.md for the command."""
import importlib
import os
import sys
import time

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from halqavar import level, materials  # noqa: E402

for module in (materials, level):
    importlib.reload(module)

started = time.time()
level.clear_generated()
library, collection = materials.build(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "SourceArt"))
unreal.EditorAssetLibrary.save_directory(materials.ROOT, only_if_is_dirty=False)
level.build(library, collection)
unreal.EditorAssetLibrary.save_directory(materials.ROOT)
unreal.log(f"HALQAVAR_BUILD DONE in {time.time() - started:.0f} s")
