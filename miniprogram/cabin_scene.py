"""Export the desktop cutaways and figure mesh for the phone renderer."""

from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "DormCampusSchedule.alp"
FIGURE = ROOT / "3d" / "liftforecast-resident.dae"
COLLADA = {"d": "http://www.collada.org/2005/11/COLLADASchema"}


def values(element, *fields):
    return [float(element.findtext(field)) for field in fields]


def read_resident_mesh(scale):
    root = ET.parse(FIGURE)
    colors = {
        effect.attrib["id"]: [float(component) for component in
                              effect.findtext(".//d:diffuse/d:color", namespaces=COLLADA).split()[:3]]
        for effect in root.findall(".//d:effect", COLLADA)
    }
    meshes = []
    for mesh in root.findall(".//d:geometry/d:mesh", COLLADA):
        sources = {
            source.attrib["id"]: list(map(float, source.findtext("d:float_array", namespaces=COLLADA).split()))
            for source in mesh.findall("d:source", COLLADA)
        }
        # The native figure uses YZX axis order, with its feet at local Z=0.
        positions = sources[mesh.find("d:vertices/d:input", COLLADA).attrib["source"][1:]]
        for triangles in mesh.findall("d:triangles", COLLADA):
            inputs = {item.attrib["semantic"]: item.attrib for item in triangles.findall("d:input", COLLADA)}
            normals = sources[inputs["NORMAL"]["source"][1:]]
            stride = 1 + max(int(item["offset"]) for item in inputs.values())
            vertex_offset = int(inputs["VERTEX"]["offset"])
            normal_offset = int(inputs["NORMAL"]["offset"])
            pairs = list(map(int, triangles.findtext("d:p", namespaces=COLLADA).split()))
            vertices, indices, seen = [], [], {}
            for i in range(0, len(pairs), stride):
                key = (pairs[i + vertex_offset], pairs[i + normal_offset])
                if key not in seen:
                    seen[key] = len(vertices) // 6
                    p, n = (index * 3 for index in key)
                    vertices.extend(round(positions[p + axis] * scale, 4) for axis in (2, 0, 1))
                    vertices.extend(normals[n + axis] for axis in (2, 0, 1))
                indices.append(seen[key])
            name = triangles.attrib["material"]
            meshes.append({"shirt": name == "shirt", "color": colors[name + "-effect"],
                           "vertices": vertices, "indices": indices})
    return meshes


@lru_cache(maxsize=1)
def read_scene(_model_version, _figure_version):
    root = ET.parse(MODEL)
    main = root.find(".//ActiveObjectClass[Name='Main']")
    level = main.find("Presentation/Level[Name='interfaceLevel']")
    shapes = {n.findtext("Name"): n for n in level.find("Presentation")}
    elevation = float(level.findtext("Z"))
    cabins = {}
    for car in "ABC":
        group = shapes["cabinDisplay" + car]
        origin = values(group, "X", "Y", "Z")
        origin[2] += elevation
        camera = shapes["cabinCamera" + car]
        window = shapes["cabinWindow" + car]
        boxes = []
        for part in group.findall("Presentation/Rectangle"):
            part_name = part.findtext("Name")
            boxes.append({
                "size": values(part, "Width", "Height", "ZHeight"),
                "position": values(part, "X", "Y", "Z"),
                "topColor": int(part.findtext("FillColor")) & 0xFFFFFF,
                "sideColor": int(part.findtext("LineColor") or part.findtext("FillColor")) & 0xFFFFFF,
                "door": part_name in (f"showCabin{car}DoorLeft", f"showCabin{car}DoorRight"),
            })
        cabins[car] = {
            "eye": [position - base for position, base in zip(values(camera, "X", "Y", "Z"), origin)],
            "angles": values(camera, "RotationX", "RotationZ"),
            "far": float(window.findtext("FarClippingDistance")),
            "boxes": boxes,
        }
    figure = root.find(".//ActiveObjectClass[Name='Student']//Figure3D[Name='residentFigure']")
    return {"version": 1, "cabins": cabins, "figure": read_resident_mesh(float(figure.findtext("Scale")))}


def cabin_scene():
    return read_scene(MODEL.stat().st_mtime_ns, FIGURE.stat().st_mtime_ns)
