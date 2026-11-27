# -*- coding: utf-8 -*-
"""MCP server for headless OpenFOAM MRF simulations of the Zipline Y-prop."""
import json
import math
import os
import re
import shutil
import struct
import subprocess

from mcp.server.fastmcp import FastMCP

BASE = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade"
SRC_CASE = os.path.join(BASE, "OF_case")
SRC_STL = os.path.join(BASE, "Zipline_QuietBlade_v13.stl")
CONTAINER = "ofprop"
MOUNT = "/mnt/case"
BASH = "source /usr/lib/openfoam/openfoam2012/etc/bashrc >/dev/null 2>&1; "
mcp = FastMCP("openfoam")


def docker(cmd, timeout=900):
    r = subprocess.run(["docker", "exec", CONTAINER, "sh", "-c", BASH + cmd],
                       capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
    return {"rc": r.returncode, "out": (r.stdout or "")[-4000:], "err": (r.stderr or "")[-2000:]}


def case_dir(name):
    return os.path.join(BASE, "OF_case_" + name)


def container_case(name):
    return MOUNT + "/OF_case_" + name


def set_omega(name, rpm):
    p = os.path.join(case_dir(name), "constant/MRFProperties")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"omega\s+[0-9eE.+-]+;", "omega     %.4f;" % (rpm * 2 * math.pi / 60), s)
    open(p, "w", encoding="utf-8").write(s)


def set_control(name, start, end):
    p = os.path.join(case_dir(name), "system/controlDict")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"startFrom\s+\w+;", "startFrom %s;" % start, s)
    s = re.sub(r"endTime\s+[0-9.]+;", "endTime %d;" % end, s)
    open(p, "w", encoding="utf-8").write(s)


def variant_stl(name, paddle_scale, paddle_dz):
    """Transform counterweight region (x < -15 mm) of the prop STL."""
    data = open(SRC_STL, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    out = bytearray((SRC_STL + " " * 20).encode("ascii")[:80].ljust(80) + struct.pack("<I", n))
    axis_z = 12.0
    for i in range(n):
        o = 84 + i * 50
        normal = data[o:o + 12]
        verts = []
        for j in range(3):
            x, y, z = struct.unpack("<3f", data[o + 12 + j * 12:o + 24 + j * 12])
            if x < -15.0:
                y = y * paddle_scale
                z = axis_z + (z - axis_z) * paddle_scale + paddle_dz
            verts.append((x * 0.001, y * 0.001, z * 0.001))
        out += normal
        for v in verts:
            out += struct.pack("<3f", *v)
        out += data[o + 48:o + 50]
    dst = os.path.join(case_dir(name), "constant/triSurface/prop.stl")
    open(dst, "wb").write(bytes(out))


@mcp.tool()
def status() -> str:
    """Docker/OpenFOAM availability."""
    r = docker("echo READY")
    return json.dumps({"container": CONTAINER, "docker_ok": r["rc"] == 0,
                       "out": r["out"].strip(), "base_case": os.path.isdir(SRC_CASE)})


@mcp.tool()
def make_case(name: str, paddle_scale: float = 1.0, paddle_dz_mm: float = 0.0,
              rpm: float = 3700.0) -> str:
    """Create a fresh MRF case from the base case, optionally reshaping the counterweight."""
    dst = case_dir(name)
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(SRC_CASE, dst, ignore=shutil.ignore_patterns("postProcessing", "log.*",
                                                                 "constant/polyMesh"))
    for t in os.listdir(dst):
        if t.isdigit() and t != "0":
            shutil.rmtree(os.path.join(dst, t), ignore_errors=True)
    for d in ("0", "constant/triSurface", "system"):
        os.makedirs(os.path.join(dst, d), exist_ok=True)
    for f in ("U", "p", "k", "epsilon", "nut"):
        shutil.copy(os.path.join(SRC_CASE, "0", f), os.path.join(dst, "0", f))
    for f in ("transportProperties", "turbulenceProperties", "MRFProperties"):
        shutil.copy(os.path.join(SRC_CASE, "constant", f), os.path.join(dst, "constant", f))
    for f in ("blockMeshDict", "snappyHexMeshDict", "controlDict", "fvSchemes", "fvSolution",
              "sampleDict", "forces", "topoSetDict"):
        src = os.path.join(SRC_CASE, "system", f)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(dst, "system", f))
    variant_stl(name, paddle_scale, paddle_dz_mm)
    set_omega(name, rpm)
    set_control(name, "startTime", 100)
    return json.dumps({"case": dst, "container": container_case(name),
                       "paddle_scale": paddle_scale, "paddle_dz_mm": paddle_dz_mm, "rpm": rpm})


@mcp.tool()
def mesh(name: str) -> str:
    """Run blockMesh + snappyHexMesh + topoSet for a case."""
    c = container_case(name)
    r = docker("cd %s && rm -rf constant/polyMesh && blockMesh > log.blockMesh 2>&1 && "
               "snappyHexMesh -overwrite > log.snappy 2>&1 && topoSet > log.topoSet 2>&1 && "
               "echo MESH_OK" % c)
    return json.dumps({"ok": "MESH_OK" in r["out"], "out": r["out"][-1200:], "err": r["err"][-500:]})


@mcp.tool()
def solve(name: str, rpm: float = 3700.0, ramp: bool = True) -> str:
    """Run simpleFoam: optional low-RPM ramp then target RPM."""
    c = container_case(name)
    logs = []
    if ramp:
        set_omega(name, 100)
        set_control(name, "startTime", 100)
        r = docker("cd %s && simpleFoam > log.ramp 2>&1 && echo RAMP_OK" % c)
        logs.append(r["out"][-600:])
        if "RAMP_OK" not in r["out"]:
            return json.dumps({"ok": False, "stage": "ramp", "logs": logs})
    set_omega(name, rpm)
    set_control(name, "latestTime", 350)
    r = docker("cd %s && simpleFoam > log.solve 2>&1 && echo SOLVE_OK" % c)
    logs.append(r["out"][-800:])
    return json.dumps({"ok": "SOLVE_OK" in r["out"], "rpm": rpm, "logs": logs})


@mcp.tool()
def forces(name: str) -> str:
    """Compute and parse pressure/viscous force on the prop patch."""
    c = container_case(name)
    r = docker("cd %s && simpleFoam -postProcess -func forces -latestTime > log.forces 2>&1 && echo FORCE_OK" % c)
    f = os.path.join(case_dir(name), "postProcessing/forces")
    last = None
    if os.path.isdir(f):
        for root, _, files in os.walk(f):
            for fn in files:
                if fn.endswith("force.dat"):
                    lines = [l for l in open(os.path.join(root, fn), encoding="utf-8", errors="replace")
                             if l.strip() and not l.startswith("#")]
                    if lines:
                        last = lines[-1]
    if not last:
        return json.dumps({"ok": False, "out": r["out"][-600:]})
    nums = re.findall(r"[-+]?\d+\.\d+[eE][-+]?\d+|[-+]?\d+\.\d+", last)
    fx, fy, fz = map(float, nums[0:3])
    return json.dumps({"ok": True, "Fx": fx, "Fy": fy, "Fz": fz,
                       "thrust_N": abs(fz), "thrust_gf": round(abs(fz) / 9.80665 * 1000, 1)})


@mcp.tool()
def sample(name: str) -> str:
    """Sample flow field and report axial velocity extrema and center reverse-flow metric."""
    c = container_case(name)
    r = docker("cd %s && postProcess -func sampleDict -latestTime > log.sample 2>&1 && echo SAMPLE_OK" % c)
    base = os.path.join(case_dir(name), "postProcessing/sampleDict")
    if not os.path.isdir(base):
        return json.dumps({"ok": False, "out": r["out"][-600:]})
    found = {}
    for root, _, files in os.walk(base):
        for fn in files:
            found[fn] = os.path.join(root, fn)
    out = {}
    if "wakeAxis_U.xy" in found:
        d = [l.split() for l in open(found["wakeAxis_U.xy"], encoding="utf-8") if l.strip()]
        uz = [float(x[3]) for x in d]
        out["wakeAxis_Uz_max"] = round(max(uz), 3)
        out["wakeAxis_Uz_min"] = round(min(uz), 3)
    if "radialBelow_U.xy" in found:
        d = [l.split() for l in open(found["radialBelow_U.xy"], encoding="utf-8") if l.strip()]
        xs = [float(x[0]) - 0.3 for x in d]
        uz = [float(x[3]) for x in d]
        center = [u for x, u in zip(xs, uz) if abs(x) < 0.03]
        out["center_Uz_below"] = round(sum(center) / len(center), 3)
        out["radial_Uz_max"] = round(max(uz), 3)
    return json.dumps({"ok": True, **out})


@mcp.tool()
def run_case(name: str, paddle_scale: float = 1.0, paddle_dz_mm: float = 0.0,
             rpm: float = 3700.0) -> str:
    """Full pipeline: make_case -> mesh -> solve -> forces -> sample."""
    out = {"name": name, "make": json.loads(make_case(name, paddle_scale, paddle_dz_mm, rpm))}
    out["mesh"] = json.loads(mesh(name))
    if not out["mesh"]["ok"]:
        return json.dumps(out)
    out["solve"] = json.loads(solve(name, rpm, ramp=True))
    if not out["solve"]["ok"]:
        return json.dumps(out)
    out["forces"] = json.loads(forces(name))
    out["sample"] = json.loads(sample(name))
    return json.dumps(out)


@mcp.tool()
def sweep(scales: str = "[1.0,0.8,0.6]", dzs: str = "[0,3,6]", rpm: float = 3700.0) -> str:
    """Sweep counterweight scale (y/z) and Z-shift in mm; returns thrust and center-flow table."""
    rows = []
    for sc in json.loads(scales):
        for dz in json.loads(dzs):
            nm = "s%s_z%s" % (str(sc).replace(".", "p"), str(dz).replace("-", "m").replace(".", "p"))
            try:
                r = json.loads(run_case(nm, float(sc), float(dz), rpm))
                f = r.get("forces", {})
                s = r.get("sample", {})
                rows.append({"scale": sc, "dz_mm": dz,
                             "thrust_N": f.get("thrust_N"), "center_Uz": s.get("center_Uz_below"),
                             "radial_Uz_max": s.get("radial_Uz_max"), "ok": f.get("ok", False)})
            except Exception as e:
                rows.append({"scale": sc, "dz_mm": dz, "error": str(e)[:160]})
    rows.sort(key=lambda r: (r.get("thrust_N") or 0), reverse=True)
    return json.dumps(rows)


if __name__ == "__main__":
    mcp.run(transport="stdio")
