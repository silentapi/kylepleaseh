"""Neutral test stage: floor, cyclorama backdrop. Used by rig/animation fixtures, not films."""
CODE_DEPS = ["lib/build.py"]
from lib.build import box_mesh, mat, obj


def build(params, seed):
    floor = box_mesh("stage.floor", (params.get("width", 14), params.get("depth", 14), 0.1), (0, 0, -0.05))
    floor.materials.append(mat("stage.floor", params.get("floor_color", (0.32, 0.24, 0.18)), 0.45))
    obj("stage.floor", floor)
    back = box_mesh("stage.back", (params.get("width", 14), 0.2, 8), (0, params.get("back_y", 5), 4))
    back.materials.append(mat("stage.back", params.get("back_color", (0.55, 0.62, 0.70)), 0.9))
    obj("stage.back", back)
    # floor grid markers every meter so foot slip is visible in renders
    if params.get("grid", True):
        gm = mat("stage.grid", (0.9, 0.9, 0.9), 0.5)
        for i in range(-6, 7):
            m = box_mesh(f"stage.grid{i}", (0.02, 12, 0.004), (i, 0, 0.002))
            m.materials.append(gm)
            obj(f"stage.grid{i}", m)
