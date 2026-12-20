"""Retarget private Legacy Y Black Kyurem battle poses to the DS title rig."""
import json
from pathlib import Path

import linalg
import private_inputs

SOURCE = private_inputs.path("kyurem-legacy.json")
# A DS joint inherits its socket from its parent. The orientations below
# are model-space deltas, so differently oriented bind axes are harmless.
JOINTS = {
    "pelvis": ("Waist", None), "chest": ("Spine2", "pelvis"),
    "neck": ("Neck1", "chest"), "neck2": ("Neck3", "neck"),
    "head": ("Head", "neck2"), "jaw": ("Jaw", "head"),
    "tail": ("Tail3", "pelvis"),
}
for side in ("l", "r"):
    for part, source, parent in (
        ("shoulder", "Shoulder", "chest"), ("dicip", "Arm", "shoulder"),
        ("forearm", "ForeArm", "dicip"), ("fing", "Hand", "forearm"),
        ("thumb", "HandSub", "forearm"), ("wing", "Feeler3", "shoulder"),
        ("thigh", "Thigh", "pelvis"), ("shin", "Leg", "thigh"), ("foot", "Foot", "shin"),
    ):
        JOINTS[side + "_" + part] = (side.upper() + source,
                                    parent if parent in ("chest", "pelvis") else side + "_" + parent)


def load():
    if not SOURCE.is_file():
        return None
    tracks = json.loads(SOURCE.read_text())
    for source, _ in JOINTS.values():
        if len(tracks[source]) != 161 or tracks[source][0] != tracks[source][-1]:
            raise ValueError(f"Expected a closed 160-frame Legacy Y track for {source}")
    return tracks


def retarget(tracks, frame):
    rotations = {}
    # Both clips start at the same neutral pose. Remove bind orientation
    # before applying animation, and keep the DS body anchored to its mark.
    for joint, (source, _) in JOINTS.items():
        keys = tracks[source]
        i = int(frame)
        a, b = keys[i], keys[min(i + 1, 160)]
        t = frame - i
        if linalg.dot(a, b) < 0:
            b = [-x for x in b]
        q = linalg.normalize([x + t * (y - x) for x, y in zip(a, b)])
        base = linalg.normalize(keys[0])
        delta = linalg.quat_mul(q, [-base[0], -base[1], -base[2], base[3]])
        rotations[joint] = linalg.quat_matrix(delta)

    def pose(name, matrix):
        parent = JOINTS[name][1]
        # The model stack has already applied the parent's delta.
        rotation = rotations[name]
        if parent:
            rotation = linalg.mul(rotation, linalg.transpose(rotations[parent]))
        basis = linalg.mul(rotation, linalg.upper3(matrix))
        return [row + [matrix[i][3]] for i, row in enumerate(basis)] + [matrix[3]]
    return pose
