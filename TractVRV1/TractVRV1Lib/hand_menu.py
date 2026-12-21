import json
import os
import shutil

ACTIONS_FILE = "vtk_openxr_actions.json"
BINDING_FILE = "vtk_openxr_binding_khr_simple_controller.json"
BACKUP_SUFFIX = ".tractvr-original"
CONTROLLER_TYPE = "khr_simple"
MENU_ACTION = "left_menu_click"
TRIGGER_ACTION = "right_trigger_click"
BINDING = {
    "interaction_profile": "/interaction_profiles/khr/simple_controller",
    "bindings": {
        "vtk-actions": {
            "sources": [
                {"path": "/user/hand/left/input/menu", "inputs": {"click": {"output": MENU_ACTION}}},
                {"path": "/user/hand/left/input/select", "inputs": {"click": {"output": MENU_ACTION}}},
                {"path": "/user/hand/right/input/select", "inputs": {"click": {"output": TRIGGER_ACTION}}},
                {"path": "/user/hand/left/input/grip", "inputs": {"pose": {"output": "left_grip_pose"}}},
                {"path": "/user/hand/right/input/grip", "inputs": {"pose": {"output": "right_grip_pose"}}},
                {"path": "/user/hand/left/input/aim", "inputs": {"pose": {"output": "handpose"}}},
                {"path": "/user/hand/left/input/aim", "inputs": {"pose": {"output": "left_aim_pose"}}},
                {"path": "/user/hand/right/input/aim", "inputs": {"pose": {"output": "handpose"}}},
                {"path": "/user/hand/right/input/aim", "inputs": {"pose": {"output": "right_aim_pose"}}},
            ],
        },
    },
}


def xrActionsFolder(vrModulePath):
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(vrModulePath))))
    share = os.path.join(root, "share")
    if not os.path.isdir(share):
        return None
    for version in sorted(os.listdir(share)):
        folder = os.path.join(share, version, "qt-loadable-modules", "VirtualReality", "xr_actions")
        if os.path.isfile(os.path.join(folder, ACTIONS_FILE)):
            return folder
    return None


def install(folder):
    actionsPath = os.path.join(folder, ACTIONS_FILE)
    with open(actionsPath, encoding="utf-8") as f:
        actions = json.load(f)
    names = [a.get("name") for a in actions.get("actions", [])]
    if MENU_ACTION not in names or TRIGGER_ACTION not in names:
        return False
    bindingPath = os.path.join(folder, BINDING_FILE)
    changed = False
    current = None
    if os.path.isfile(bindingPath):
        with open(bindingPath, encoding="utf-8") as f:
            current = json.load(f)
    if current != BINDING:
        with open(bindingPath, "w", encoding="utf-8") as f:
            json.dump(BINDING, f, indent=2)
        changed = True
    defaults = actions.setdefault("default_bindings", [])
    if not any(d.get("binding_url") == BINDING_FILE for d in defaults):
        backup = actionsPath + BACKUP_SUFFIX
        if not os.path.exists(backup):
            shutil.copyfile(actionsPath, backup)
        defaults.append({"binding_url": BINDING_FILE, "controller_type": CONTROLLER_TYPE})
        with open(actionsPath, "w", encoding="utf-8") as f:
            json.dump(actions, f, indent=2)
        changed = True
    return changed
