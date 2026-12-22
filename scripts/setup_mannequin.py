"""Copies the engine's animated mannequin into the project. Epic's files are not kept in this repository, so run this once per clone:

  python scripts/setup_mannequin.py ["C:/Program Files/Epic Games/UE_5.8"]
"""
import pathlib
import shutil
import sys

engine = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Epic Games/UE_5.8")
# absolute(), not resolve(): resolving a mapped drive can bring back a path too long for Windows.
source = engine / "Templates/TemplateResources/High/Characters/Content/Mannequins"
target = pathlib.Path(__file__).absolute().parent.parent / "Content/Characters/Mannequins"
if not source.is_dir():
    sys.exit(f"Mannequin not found in {source}. Pass your engine folder as the first argument.")
shutil.copytree(source, target, dirs_exist_ok=True)
print(f"Copied the mannequin to {target}")
