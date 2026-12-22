"""Adds the play layer to an already built level, without rebuilding the city. build_city.py must have run once before."""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from halqavar import play_level  # noqa: E402

play_level.build(play_level.saved_city_materials())
unreal.log("HALQAVAR_BUILD PLAY DONE")
