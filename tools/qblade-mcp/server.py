# -*- coding: utf-8 -*-
"""MCP server for Autodesk... no — for QBlade CE via its SIL ctypes library.

Run: python server.py
Add to opencode MCP config as a stdio server.
"""
import contextlib
import json
import os
import subprocess
import sys
from typing import Any

from mcp.server.fastmcp import FastMCP

QROOT = os.environ.get("QBLADE_ROOT", r"D:\Programs\QBladeCE_2.0.9.7")
DLL = os.path.join(QROOT, "QBladeCE_2.0.9.7.dll")
SIL_DIR = os.path.join(QROOT, "SIL_Interface")
sys.path.insert(0, SIL_DIR)
os.environ["PATH"] = QROOT + ";" + os.environ.get("PATH", "")

mcp = FastMCP("qblade")
_QB: Any = None


@contextlib.contextmanager
def silence_c_stdout():
    """QBlade's C++ layer writes banners directly to fd 1; keep MCP stdio clean."""
    sys.stdout.flush()
    saved = os.dup(1)
    try:
        os.dup2(2, 1)
        yield
    finally:
        sys.stdout.flush()
        os.dup2(saved, 1)
        os.close(saved)


def _get_qb():
    global _QB
    if _QB is None:
        from QBladeLibrary import QBladeLibrary
        with silence_c_stdout():
            _QB = QBladeLibrary(DLL)
    return _QB


def _call(fn, *args):
    with silence_c_stdout():
        return fn(*args)


@mcp.tool()
def status() -> str:
    """Connection status and QBlade root path."""
    return json.dumps({"connected": _QB is not None, "root": QROOT, "dll": DLL,
                       "dll_exists": os.path.exists(DLL)}, ensure_ascii=False)


@mcp.tool()
def create_instance(threads: int = 1, group: int = 32) -> str:
    """Create a QBlade SIL instance (call before loading anything)."""
    global _QB
    q = _get_qb()
    with silence_c_stdout():
        ok = q.createInstance(int(threads), int(group))
    return json.dumps({"created": bool(ok)})


@mcp.tool()
def load_project(path: str) -> str:
    """Load a .qpr project into the SIL instance."""
    q = _get_qb()
    with silence_c_stdout():
        r = q.loadProject(path.encode("utf-8"))
    return json.dumps({"result": r, "path": path})


@mcp.tool()
def load_sim_definition(path: str) -> str:
    """Load a .sim ASCII simulation definition."""
    q = _get_qb()
    with silence_c_stdout():
        r = q.loadSimDefinition(path.encode("utf-8"))
    return json.dumps({"result": r, "path": path})


@mcp.tool()
def initialize_simulation() -> str:
    """Initialize the loaded simulation (ramp-up)."""
    q = _get_qb()
    with silence_c_stdout():
        r = q.initializeSimulation()
    return json.dumps({"result": r})


@mcp.tool()
def set_rpm(rpm: float, turbine: int = 0) -> str:
    """Prescribe rotor speed in RPM for turbine index."""
    q = _get_qb()
    with silence_c_stdout():
        q.setRPM_at_num(float(rpm), int(turbine))
    return json.dumps({"rpm": rpm, "turbine": turbine})


@mcp.tool()
def set_rpm_prescribe_type(prescribe_type: int, turbine: int = 0) -> str:
    """0 = ramp-up, 1 = whole simulation, 2 = not prescribed."""
    q = _get_qb()
    with silence_c_stdout():
        q.setRPMPrescribeType_at_num(int(prescribe_type), int(turbine))
    return json.dumps({"type": prescribe_type, "turbine": turbine})


@mcp.tool()
def advance_steps(n: int = 100) -> str:
    """Advance the simulation by n timesteps; returns success and last step."""
    q = _get_qb()
    last = -1
    with silence_c_stdout():
        for i in range(int(n)):
            if not q.advanceTurbineSimulation():
                return json.dumps({"ok": False, "failed_at": i})
            last = i
    return json.dumps({"ok": True, "steps": last + 1})


@mcp.tool()
def run_full_simulation() -> str:
    """Run the whole loaded simulation inside QBlade."""
    q = _get_qb()
    with silence_c_stdout():
        ok = q.runFullSimulation()
    return json.dumps({"ok": bool(ok)})


@mcp.tool()
def get_custom_data(name: str, coord: float = 0.5, turbine: int = 0) -> str:
    """Read a named simulation variable (e.g. 'Rotational Speed [rpm]')."""
    q = _get_qb()
    with silence_c_stdout():
        value = q.getCustomData_at_num(name.encode("utf-8"), float(coord), int(turbine))
    return json.dumps({"name": name, "coord": coord, "turbine": turbine, "value": value})


@mcp.tool()
def get_turbine_operation(turbine: int = 0) -> str:
    """Read the 41-value turbine operation array."""
    from ctypes import c_double
    q = _get_qb()
    data = (c_double * 41)(0)
    with silence_c_stdout():
        q.getTurbineOperation_at_num(data, int(turbine))
    return json.dumps({"turbine": turbine, "values": list(data)})


@mcp.tool()
def get_tower_bottom_loads(turbine: int = 0) -> str:
    """Read the 6-component tower bottom load array."""
    from ctypes import c_double
    q = _get_qb()
    data = (c_double * 6)(0)
    with silence_c_stdout():
        q.getTowerBottomLoads_at_num(data, int(turbine))
    return json.dumps({"turbine": turbine, "values": list(data)})


@mcp.tool()
def store_project(path: str) -> str:
    """Save the current simulation state as a .qpr (openable in the GUI)."""
    q = _get_qb()
    with silence_c_stdout():
        q.storeProject(path.encode("utf-8"))
    return json.dumps({"path": path})


@mcp.tool()
def export_results(directory: str, name: str) -> str:
    """Export results to ASCII in directory/name.txt."""
    q = _get_qb()
    with silence_c_stdout():
        q.exportResults(0, directory.encode("utf-8"), name.encode("utf-8"), b"")
    return json.dumps({"directory": directory, "name": name})


@mcp.tool()
def open_in_gui(path: str, gui_exe: str | None = None) -> str:
    """Launch the QBlade GUI and open the given .qpr project for viewing."""
    exe = gui_exe or os.path.join(QROOT, "QBladeCE_2.0.9.7.exe")
    if not os.path.exists(exe):
        return json.dumps({"opened": False, "error": "QBlade exe not found", "exe": exe})
    if path and not os.path.exists(path):
        return json.dumps({"opened": False, "error": "project file not found", "path": path})
    args = [exe] + ([path] if path else [])
    proc = subprocess.Popen(args, cwd=QROOT, close_fds=True)
    return json.dumps({"opened": True, "pid": proc.pid, "path": path, "exe": exe})


@mcp.tool()
def store_project_and_open(path: str, gui_exe: str | None = None) -> str:
    """Save the current SIL project to .qpr and open it in the QBlade GUI."""
    saved = json.loads(store_project(path))
    opened = json.loads(open_in_gui(path, gui_exe))
    return json.dumps({"saved": saved, "opened": opened})


@mcp.tool()
def save_gui_project(path: str | None = None) -> str:
    """Save the open GUI project (Ctrl+S; optionally Save-As to path)."""
    import ctypes
    import time

    procs = [p for p in os.popen('tasklist /FI "IMAGENAME eq QBladeCE_2.0.9.7.exe" /FO CSV /NH').read().splitlines()
             if p.startswith('"')]
    if not procs:
        return json.dumps({"saved": False, "error": "QBlade GUI not running"})
    kernel32 = ctypes.windll.kernel32
    user32 = ctypes.windll.user32
    hwnd = user32.FindWindowW(None, "QBlade CE v2.0.9.7b_beta windows")
    if not hwnd:
        return json.dumps({"saved": False, "error": "QBlade window not found"})
    fg = user32.GetForegroundWindow()
    tfg = user32.GetWindowThreadProcessId(fg, None)
    tcur = kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(tcur, tfg, True)
    user32.SetForegroundWindow(hwnd)
    user32.BringWindowToTop(hwnd)
    user32.AttachThreadInput(tcur, tfg, False)
    time.sleep(0.4)
    ws = __import__("win32com.client", fromlist=["Dispatch"]).Dispatch("WScript.Shell")
    if path:
        ws.SendKeys("^+s")
        time.sleep(0.8)
        ws.SendKeys(path)
        time.sleep(0.3)
        ws.SendKeys("{ENTER}")
    else:
        ws.SendKeys("^s")
    time.sleep(1.2)
    return json.dumps({"saved": True, "path": path, "hwnd": hwnd})


@mcp.tool()
def unload() -> str:
    """Close the QBlade instance and unload the library."""
    global _QB
    if _QB is not None:
        with silence_c_stdout():
            _QB.unload()
        _QB = None
    return json.dumps({"unloaded": True})


if __name__ == "__main__":
    mcp.run(transport="stdio")
