"""Repairs for resin printing of the torso: slits under 0.15 mm, films under 0.4 mm, loose specks. Method and limits: ../../../arm/pieces/a-print/printkit.py
    "$VIPLA_PY" build.py --done <folder>     measure and repair. <folder>: the module assembled from all wanted pieces WITHOUT t-print (tools/assemble.py torso --pieces ... --to <folder>)
    "$VIPLA_PY" build.py --install           afterwards, before the last assemble.py: puts repaired/*.stl into the folders of their owners, old files are kept in before/"""
import pathlib, sys
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parents[2] / "arm/pieces/a-print"))
from printkit import main
if __name__ == "__main__": main("torso", HERE)
