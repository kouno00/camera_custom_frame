bl_info = {
    "name": "Camera Custom Frame",
    "author": "T. Kouno",
    "version": (1, 8, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar (N-Panel) > Custom Frame",
    "description": "Create and save layered custom camera-view guide frames and animation pegbar taps invariant to direct Focal Length changes while tracking Camera View pan, zoom, and overscan",
    "category": "Camera",
}

import bpy
import gpu
import json
import math
import numpy as np
import blf
import os
from bpy.app.handlers import persistent
from bpy.types import (
    PropertyGroup,
    UIList,
    Operator,
    Panel,
)
from bpy.props import (
    StringProperty,
    FloatProperty,
    FloatVectorProperty,
    IntProperty,
    BoolProperty,
    EnumProperty,
    CollectionProperty,
    PointerProperty,
)
from bpy_extras.view3d_utils import location_3d_to_region_2d
from gpu_extras.batch import batch_for_shader


# ---------------------------------------------------------------------------
# Bilingual Translations (English & Japanese)
# ---------------------------------------------------------------------------

translations_dict = {
    "ja_JP": {
        ("*", "Camera Custom Frame"): "カメラカスタムフレーム",
        ("*", "Custom Frame"): "カスタムフレーム",
        ("*", "Enable Custom Frame Gizmo"): "カスタムフレーム表示を有効化",
        ("*", "Show or hide custom camera frames in Camera View"): "カメラ視点でカスタムフレームを表示/非表示にします",
        ("*", "Base Resolution"): "基準解像度",
        ("*", "Lock Base Resolution"): "基準解像度をロック",
        ("*", "Lock Base Resolution to prevent accidental changes"): "基準解像度が誤って変更されないようにロックします",
        ("*", "Resolution Preset"): "解像度プリセット",
        ("*", "Select base resolution from Blender Output Properties Format presets"): "出力プロパティのフォーマットの解像度プリセットから基準解像度を選択します",
        ("*", "Base Resolution X"): "基準解像度 X",
        ("*", "Base horizontal resolution in pixels (100% reference without overscan)"): "基準となる横解像度 (px)（オーバースキャン前の100%基準）",
        ("*", "Base Resolution Y"): "基準解像度 Y",
        ("*", "Camera Frame Border"): "カメラフレーム枠",
        ("*", "Show Camera Frame Border"): "カメラフレーム枠を表示",
        ("*", "Draw a colored border around the entire active camera frame in Camera View"): "カメラ視点の全体カメラフレーム外周に任意の色の枠を表示します",
        ("*", "Border Color"): "枠の色",
        ("*", "Border Line Width"): "枠の線幅",
        ("*", "Base vertical resolution in pixels (100% reference without overscan)"): "基準となる縦解像度 (px)（オーバースキャン前の100%基準）",
        ("*", "Use Current Scene Resolution"): "現在のシーン解像度を取得",
        ("*", "Set Base Resolution from current Output Properties resolution"): "現在の出力プロパティの解像度を基準解像度に設定します",
        ("*", "Base resolution updated from scene"): "現在のシーン解像度を基準解像度に設定しました",
        ("*", "Custom Frame Layers"): "カスタムフレームレイヤー",
        ("*", "Layer Name"): "レイヤー名",
        ("*", "Add Layer"): "レイヤー追加",
        ("*", "Add a new custom frame layer (with frame and pegbar tap)"): "フレームとタップを含む新しいカスタムフレームレイヤーを追加します",
        ("*", "Remove Layer"): "レイヤー削除",
        ("*", "Remove selected custom frame layer"): "選択中のカスタムフレームレイヤーを削除します",
        ("*", "Duplicate Layer"): "レイヤー複製",
        ("*", "Duplicate selected custom frame layer"): "選択中のカスタムフレームレイヤーを複製します",
        ("*", "Move Layer"): "レイヤーを移動",
        ("*", "Move selected custom frame layer up or down"): "選択中のカスタムフレームレイヤーを上下に移動します",
        ("*", "Reset All"): "全てをリセット",
        ("*", "Reset All Parameters?"): "全てのパラメーターをリセットしますか？",
        ("*", "All layers, frames, tap settings, and camera lock will be reset to defaults."): "全てのレイヤー・フレーム・タップ設定・カメラロックが初期値に戻ります。",
        ("*", "Base Resolution will be preserved."): "（※ 基準解像度は維持されます）",
        ("*", "Reset internal parameters (layers, custom frame adjustment, frames, tap settings, and camera lock reference) to defaults while keeping Base Resolution"): "基準解像度を維持したまま、その他の内部パラメーター（レイヤー・カスタムフレーム調整・フレーム・タップ設定・カメラ基準ロック）を初期値にリセットします",
        ("*", "All internal parameters have been reset"): "内部パラメーターを全てリセットしました",
        ("*", "Custom Frame Adjustment"): "カスタムフレーム調整",
        ("*", "Selected Custom Frame Adjustment"): "選択カスタムフレーム調整",
        ("*", "Selected Custom Frame"): "選択カスタムフレーム",
        ("*", "Frame & Tap Detail Settings"): "フレーム・タップ詳細設定",
        ("*", "[Fine-tune: SHIFT + Drag]"): "【微調整はSHIFT+ドラッグ】",
        ("*", "Scale (%)"): "大きさ (%)",
        ("*", "Uniformly scale both the pegbar tap and all custom frames in the active layer together"): "選択中レイヤーの作画用タップとすべてのカスタムフレームの大きさを調整します",
        ("*", "Move both the pegbar tap and all custom frames in the active layer horizontally together"): "選択中レイヤーの作画用タップとすべてのカスタムフレームの横位置を移動します",
        ("*", "Move both the pegbar tap and all custom frames in the active layer vertically together"): "選択中レイヤーの作画用タップとすべてのカスタムフレームの縦位置を移動します",
        ("*", "Reset Custom Frame Adjustment"): "位置・大きさをリセット",
        ("*", "Reset selected custom frame position to (0%, 0%) and scale to 100%"): "選択カスタムフレームの位置を(0%, 0%)、大きさを100%にリセットします",
        ("*", "Tap Settings"): "タップ設定",
        ("*", "Add Frame"): "フレーム追加",
        ("*", "Remove Frame"): "フレーム削除",
        ("*", "Duplicate Frame"): "フレーム複製",
        ("*", "Move Frame Up"): "上へ移動",
        ("*", "Move Frame Down"): "下へ移動",
        ("*", "Frame Name"): "フレーム名",
        ("*", "Visible"): "表示",
        ("*", "Line Color"): "線の色",
        ("*", "Line Width"): "線の幅",
        ("*", "Line Opacity (%)"): "ライン透明度 (%)",
        ("*", "Opacity of the custom frame lines"): "カスタムフレームのラインの不透明度を調整します",
        ("*", "Width (%)"): "幅 (%)",
        ("*", "Height (%)"): "高さ (%)",
        ("*", "Position X (%)"): "位置 X (%)",
        ("*", "Position Y (%)"): "位置 Y (%)",
        ("*", "Overscan / Sensor Lock"): "オーバースキャン・センサー固定",
        ("*", "Keep Fixed on Overscan / Sensor Change"): "オーバースキャン・センサー変更時に位置と大きさを固定",
        ("*", "Keep custom frame and pegbar tap invariant when changing Focal Length, Overscan (Sensor Size / Resolution), or Shift, while following Camera View pan & zoom"): "カメラの焦点距離やオーバースキャン（センサーサイズ・解像度・シフト）を変更しても位置と大きさを変えず、カメラビューのパン・ズームには正確に追従します",
        ("*", "Lock Current Camera Frame"): "現在のカメラ枠を基準にロック",
        ("*", "Capture current camera overscan/sensor parameters so subsequent Overscan changes do not move or resize the custom frame"): "現在のセンサーサイズ・解像度・シフトを基準として記録し、以後のオーバースキャン変更でカスタムフレームやタップが動かないようにします",
        ("*", "Update Base to Current"): "ロック基準を現在のカメラに更新",
        ("*", "Base Lock Active"): "基準ロック中",
        ("*", "Base Not Captured (Auto-captured on draw)"): "基準未取得 (描画時に自動取得)",
        ("*", "Center Crosshair"): "中心クロスヘア",
        ("*", "Frame Center"): "フレームセンター",
        ("*", "Rule of Thirds"): "三分割ガイド",
        ("*", "Diagonal Guides"): "対角線ガイド",
        ("*", "Frame Settings"): "フレーム設定",
        ("*", "Guides"): "補助ガイド",
        ("*", "Animation Pegbar Tap"): "アニメーション作画用タップ",
        ("*", "Show Animation Pegbar Tap"): "作画用タップを表示",
        ("*", "Display 3-hole anime pegbar registration marks (left slot, center circle, right slot) in Camera View"): "カメラ視点に3穴式のアニメーション作画用タップ（左右長穴・中央丸穴）を表示します",
        ("*", "Tap Color"): "タップの色",
        ("*", "Tap Hole Color"): "タップ穴の色",
        ("*", "Tap Opacity (%)"): "タップ透明度 (%)",
        ("*", "Overall opacity of the animation pegbar tap"): "作画用タップ全体の不透明度を調整します",
        ("*", "Tap Scale (%)"): "タップ大きさ (%)",
        ("*", "Tap Spacing (%)"): "タップ間隔 (%)",
        ("*", "Tap Position X (%)"): "タップ位置 X (%)",
        ("*", "Tap Position Y (%)"): "タップ位置 Y (%)",
        ("*", "Reset Tap Transform"): "タップ位置・大きさをリセット",
        ("*", "Presets & Storage"): "プリセット・保存",
        ("*", "Save Preset"): "プリセット保存",
        ("*", "Load Preset"): "プリセット読込",
        ("*", "Load selected preset into the active Custom Frame Layer and apply its Base Resolution (keeping layer position and scale)"): "選択中のプリセットをカスタムフレームレイヤーで選択したレイヤーに適用し、プリセットの基準解像度を反映します（選択中レイヤーの位置と大きさは維持されます）",
        ("*", "Export JSON"): "JSON書き出し",
        ("*", "Import JSON"): "JSON読み込み",
        ("*", "Preset Name"): "プリセット名",
        ("*", "Move Preset"): "プリセットを移動",
        ("*", "Move selected custom frame preset up or down"): "選択中のプリセットを上下に移動します",
        ("*", "Delete Preset"): "プリセット削除",
        ("*", "Auto-Load Saved Preset on Startup"): "起動時に保存済みプリセットを自動読込",
        ("*", "Automatically load presets and restore the active preset when Blender starts or opens a new file"): "Blenderの再起動時や新規ファイル作成時に保存したプリセットを自動で読み込みます",
        ("*", "Reset Frame Transform"): "位置・大きさをリセット",
        ("*", "No active camera in scene"): "シーンにアクティブカメラがありません",
        ("*", "Camera base parameters locked"): "現在のカメラ状態を基準としてロックしました",
        ("*", "Preset saved (auto-loads on restart)"): "プリセットを保存しました（次回起動時に自動読込されます）",
        ("*", "Preset loaded"): "プリセットを読み込みました",
        ("*", "Custom frames exported"): "カスタムフレームを書き出しました",
        ("*", "Custom frames imported"): "カスタムフレームを読み込みました",
        ("*", "Render Custom Frame"): "カスタムフレームをレンダリング",
        ("*", "Render only the current visible custom frames and pegbar taps at the Output Properties resolution and save as an image"): "現在の表示中のカスタムフレームと作画用タップのみを出力プロパティの解像度で画像として書き出します",
        ("*", "Output Resolution"): "出力解像度",
        ("*", "Image Format"): "画像フォーマット",
        ("*", "No visible custom frames or pegbar taps to render"): "レンダリング対象の表示中カスタムフレームまたはタップがありません",
        ("*", "Custom frame image rendered"): "カスタムフレームを画像として書き出しました",
    }
}


# ---------------------------------------------------------------------------
# Blender Output Format Resolution Presets Reader
# ---------------------------------------------------------------------------

class _DummyRenderSettings:
    def __init__(self):
        self.resolution_x = 1920
        self.resolution_y = 1080
        self.resolution_percentage = 100
        self.pixel_aspect_x = 1.0
        self.pixel_aspect_y = 1.0


class _DummyScene:
    def __init__(self):
        self.render = _DummyRenderSettings()


class _DummyContext:
    def __init__(self):
        self.scene = _DummyScene()


class _DummyBpy:
    def __init__(self):
        self.context = _DummyContext()


def _parse_render_preset_file(filepath):
    """Safely evaluate a Blender presets/render/*.py file (including user presets with `import bpy`)."""
    dummy_bpy = _DummyBpy()

    def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "bpy":
            return dummy_bpy
        raise ImportError(f"Blocked import in preset parser: {name}")

    safe_builtins = {
        "__import__": _safe_import,
        "True": True,
        "False": False,
        "None": None,
        "int": int,
        "float": float,
        "round": round,
    }
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            src = f.read()
        exec(src, {"__builtins__": safe_builtins, "bpy": dummy_bpy}, {})
        r = dummy_bpy.context.scene.render
        res_x = max(1, int(round(r.resolution_x)))
        res_y = max(1, int(round(r.resolution_y)))
        asp_x = max(1e-4, float(r.pixel_aspect_x))
        asp_y = max(1e-4, float(r.pixel_aspect_y))
        return res_x, res_y, asp_x, asp_y
    except Exception:
        return None


_cached_render_presets = []
_cached_render_enum_items = [("CUSTOM", "Custom", "Custom base resolution", 0)]


def scan_blender_render_presets():
    """Scan all Blender Output Properties -> Format -> Resolution Presets directories (built-in & user)."""
    global _cached_render_presets, _cached_render_enum_items

    found = {}
    preset_dirs = []
    try:
        preset_dirs.extend(bpy.utils.preset_paths("render"))
    except Exception:
        pass
    try:
        user_render_dir = bpy.utils.user_resource('SCRIPTS', path="presets/render", create=False)
        if user_render_dir and user_render_dir not in preset_dirs:
            preset_dirs.append(user_render_dir)
    except Exception:
        pass

    for pdir in preset_dirs:
        if not os.path.isdir(pdir):
            continue
        try:
            filenames = sorted(os.listdir(pdir))
        except Exception:
            continue
        for fname in filenames:
            if not fname.endswith(".py") or fname.startswith("_"):
                continue
            fpath = os.path.join(pdir, fname)
            if not os.path.isfile(fpath):
                continue
            parsed = _parse_render_preset_file(fpath)
            if parsed is None:
                continue
            key = os.path.splitext(fname)[0]
            label = bpy.path.display_name(fname)
            found[key] = {
                "key": key,
                "label": label,
                "filepath": fpath,
                "res_x": parsed[0],
                "res_y": parsed[1],
                "asp_x": parsed[2],
                "asp_y": parsed[3],
            }

    presets_list = sorted(found.values(), key=lambda d: d["label"].lower())
    _cached_render_presets = presets_list

    enum_items = [
        ("CUSTOM", "Custom", "Custom base resolution", 0),
    ]
    for idx, p in enumerate(presets_list):
        desc = f"{p['label']} ({p['res_x']} x {p['res_y']})"
        enum_items.append((p["key"], f"{p['label']} ({p['res_x']}x{p['res_y']})", desc, idx + 1))

    _cached_render_enum_items = enum_items
    return _cached_render_enum_items


def get_render_preset_enum_items(self, context):
    scan_blender_render_presets()
    return _cached_render_enum_items


def find_render_preset_by_key(key):
    if not _cached_render_presets:
        scan_blender_render_presets()
    for p in _cached_render_presets:
        if p["key"] == key:
            return p
    return None


def match_render_preset_key(res_x, res_y, asp_x=1.0, asp_y=1.0):
    if not _cached_render_presets:
        scan_blender_render_presets()
    for p in _cached_render_presets:
        if (
            p["res_x"] == res_x
            and p["res_y"] == res_y
            and abs(p["asp_x"] - asp_x) < 1e-3
            and abs(p["asp_y"] - asp_y) < 1e-3
        ):
            return p["key"]
    return "CUSTOM"


# ---------------------------------------------------------------------------
# Persistent Preset Storage Utilities (Survives Blender Restart)
# ---------------------------------------------------------------------------

def get_preset_storage_filepath():
    """Return persistent config path for saved presets across Blender sessions."""
    try:
        config_dir = bpy.utils.user_resource('CONFIG', path="camera_custom_frame", create=True)
        if config_dir:
            return os.path.join(config_dir, "presets.json")
    except Exception:
        pass
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "ccf_presets.json")


def save_presets_to_disk(settings):
    """Write all scene presets and active preset name to disk so they auto-load on restart."""
    filepath = get_preset_storage_filepath()
    presets_list = []
    for p in settings.presets:
        try:
            parsed = json.loads(p.data_json)
        except Exception:
            parsed = {}
        if isinstance(parsed, dict):
            parsed.pop("group", None)
            if isinstance(parsed.get("layers"), list):
                for l_entry in parsed["layers"]:
                    if isinstance(l_entry, dict):
                        l_entry.pop("group", None)
        presets_list.append({
            "name": p.name,
            "data": parsed,
        })

    active_name = ""
    if 0 <= settings.active_preset_index < len(settings.presets):
        active_name = settings.presets[settings.active_preset_index].name

    disk_payload = {
        "version": 6,
        "auto_load_on_startup": bool(settings.auto_load_on_startup),
        "active_preset_name": active_name,
        "presets": presets_list,
    }

    try:
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(disk_payload, f, indent=2, ensure_ascii=False)
    except Exception as exc:
        print(f"[Camera Custom Frame] Failed to save presets to disk: {exc}")


def apply_preset_payload(settings, loaded):
    """Apply a deserialized preset payload (layers or legacy single-layer frames/tap/group, and base resolution)."""
    if isinstance(loaded, dict):
        if "layers" in loaded and isinstance(loaded.get("layers"), list):
            deserialize_layers(settings, loaded.get("layers", []), loaded.get("active_layer_index", 0))
        else:
            # Backward compatibility with v5 single-layer presets
            settings.layers.clear()
            layer = settings.layers.add()
            layer.name = "Frame_01"
            layer.visible = True
            deserialize_frames(layer, loaded.get("frames", []))
            deserialize_tap(layer, loaded.get("tap"))
            deserialize_group(layer, loaded.get("group"))
            ensure_default_frame(layer)
            settings.active_layer_index = 0
        deserialize_base_res(settings, loaded.get("base_resolution"))
        deserialize_camera_frame_border(settings, loaded.get("camera_frame_border"))
    elif isinstance(loaded, list):
        settings.layers.clear()
        layer = settings.layers.add()
        layer.name = "Frame_01"
        layer.visible = True
        deserialize_frames(layer, loaded)
        ensure_default_frame(layer)
        settings.active_layer_index = 0
    ensure_default_layer(settings)
    settings.has_scene_frame_data = True


def _extract_preset_layer_template(loaded):
    """Extract frame & tap template data from a deserialized preset payload."""
    if isinstance(loaded, dict):
        if "layers" in loaded and isinstance(loaded.get("layers"), list):
            layers_list = [e for e in loaded.get("layers", []) if isinstance(e, dict)]
            if layers_list:
                src_idx = int(loaded.get("active_layer_index", 0))
                if not (0 <= src_idx < len(layers_list)):
                    src_idx = 0
                src_entry = layers_list[src_idx]
                return {
                    "frames": src_entry.get("frames") if isinstance(src_entry.get("frames"), list) else None,
                    "tap": src_entry.get("tap") if isinstance(src_entry.get("tap"), dict) else None,
                }
        return {
            "frames": loaded.get("frames") if isinstance(loaded.get("frames"), list) else None,
            "tap": loaded.get("tap") if isinstance(loaded.get("tap"), dict) else None,
        }
    if isinstance(loaded, list):
        return {"frames": loaded, "tap": None}
    return {"frames": None, "tap": None}


def apply_selected_preset_to_layer(settings, layer):
    """If a preset is currently selected in Presets & Storage, apply its frames & tap to layer."""
    if settings is None or layer is None:
        return False
    p_idx = int(getattr(settings, "active_preset_index", -1))
    if not (0 <= p_idx < len(settings.presets)):
        return False
    preset = settings.presets[p_idx]
    try:
        loaded = json.loads(preset.data_json)
    except Exception:
        return False
    tpl = _extract_preset_layer_template(loaded)
    applied = False
    if tpl["frames"] is not None:
        deserialize_frames(layer, tpl["frames"])
        ensure_default_frame(layer)
        applied = True
    if tpl["tap"] is not None:
        deserialize_tap(layer, tpl["tap"])
        applied = True
    return applied


def apply_preset_to_active_layer(settings, loaded):
    """
    Apply a deserialized preset payload ONLY to the currently selected layer in
    Custom Frame Layers, preserving that layer's position (group_pos_x_pct, group_pos_y_pct),
    scale (group_scale_pct), name, and visibility, while applying the preset's
    Base Resolution when present.
    """
    ensure_default_layer(settings)
    target_layer = get_active_layer(settings)
    if target_layer is None:
        return

    # Preserve current layer transform, name, and visibility
    saved_name = target_layer.name
    saved_visible = target_layer.visible
    saved_pos_x = target_layer.group_pos_x_pct
    saved_pos_y = target_layer.group_pos_y_pct
    saved_scale = target_layer.group_scale_pct

    if isinstance(loaded, dict):
        if "layers" in loaded and isinstance(loaded.get("layers"), list):
            layers_list = [e for e in loaded.get("layers", []) if isinstance(e, dict)]
            if layers_list:
                src_idx = int(loaded.get("active_layer_index", 0))
                if not (0 <= src_idx < len(layers_list)):
                    src_idx = 0
                src_entry = layers_list[src_idx]
                if "frames" in src_entry and isinstance(src_entry.get("frames"), list):
                    deserialize_frames(target_layer, src_entry.get("frames", []))
                if "tap" in src_entry:
                    deserialize_tap(target_layer, src_entry.get("tap"))
        else:
            if "frames" in loaded and isinstance(loaded.get("frames"), list):
                deserialize_frames(target_layer, loaded.get("frames", []))
            if "tap" in loaded:
                deserialize_tap(target_layer, loaded.get("tap"))
        if "base_resolution" in loaded and isinstance(loaded.get("base_resolution"), dict):
            deserialize_base_res(settings, loaded.get("base_resolution"))
        if "camera_frame_border" in loaded and isinstance(loaded.get("camera_frame_border"), dict):
            deserialize_camera_frame_border(settings, loaded.get("camera_frame_border"))
    elif isinstance(loaded, list):
        deserialize_frames(target_layer, loaded)

    ensure_default_frame(target_layer)

    # Restore preserved layer position, size, name, and visibility
    target_layer.name = saved_name
    target_layer.visible = saved_visible
    target_layer.group_pos_x_pct = saved_pos_x
    target_layer.group_pos_y_pct = saved_pos_y
    target_layer.group_scale_pct = saved_scale


def load_presets_from_disk(settings, apply_active=True):
    """Load saved presets from disk into scene settings and optionally apply the active preset."""
    filepath = get_preset_storage_filepath()
    if not os.path.isfile(filepath):
        return False

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            disk_payload = json.load(f)
    except Exception as exc:
        print(f"[Camera Custom Frame] Failed to read presets from disk: {exc}")
        return False

    if not isinstance(disk_payload, dict):
        return False

    presets_list = disk_payload.get("presets", [])
    active_name = disk_payload.get("active_preset_name", "")
    auto_load = disk_payload.get("auto_load_on_startup", True)
    settings.auto_load_on_startup = bool(auto_load)

    settings.presets.clear()
    target_idx = -1
    for idx, entry in enumerate(presets_list):
        if not isinstance(entry, dict):
            continue
        p = settings.presets.add()
        p.name = str(entry.get("name", f"Preset {idx + 1:02d}"))
        raw_data = entry.get("data", {})
        p.data_json = json.dumps(raw_data, ensure_ascii=False)
        if p.name == active_name:
            target_idx = idx

    if len(settings.presets) > 0:
        if target_idx < 0:
            target_idx = len(settings.presets) - 1
        settings.active_preset_index = target_idx
        settings.new_preset_name = settings.presets[target_idx].name

        if apply_active and settings.auto_load_on_startup:
            try:
                active_data = json.loads(settings.presets[target_idx].data_json)
                apply_preset_payload(settings, active_data)
            except Exception as exc:
                print(f"[Camera Custom Frame] Failed to apply active preset on startup: {exc}")
        return True

    return False


# ---------------------------------------------------------------------------
# Camera 2D Projection & Focal-Length-Invariant Reference Box Utilities
# ---------------------------------------------------------------------------

def get_active_camera(context):
    space = context.space_data
    if space and space.type == 'VIEW_3D' and space.use_local_camera and space.camera:
        return space.camera
    return context.scene.camera


def get_render_aspect(scene):
    r = scene.render
    res_x = max(1, r.resolution_x)
    res_y = max(1, r.resolution_y)
    asp_x = max(1e-6, r.pixel_aspect_x)
    asp_y = max(1e-6, r.pixel_aspect_y)
    return (res_x * asp_x) / (res_y * asp_y)


def get_base_resolution_aspect(settings):
    res_x = max(1, settings.base_res_x)
    res_y = max(1, settings.base_res_y)
    asp_x = max(1e-6, settings.base_pixel_aspect_x)
    asp_y = max(1e-6, settings.base_pixel_aspect_y)
    return (res_x * asp_x) / (res_y * asp_y)


def get_camera_effective_sensor(cam_data, aspect):
    """Return (effective_sensor_width, effective_sensor_height) matching Blender's view_frame."""
    sensor_w = max(1e-4, cam_data.sensor_width)
    sensor_h = max(1e-4, cam_data.sensor_height)
    fit = cam_data.sensor_fit

    if fit == 'AUTO':
        if aspect >= 1.0:
            eff_w = sensor_w
            eff_h = sensor_w / aspect
        else:
            eff_h = sensor_w
            eff_w = sensor_w * aspect
    elif fit == 'HORIZONTAL':
        eff_w = sensor_w
        eff_h = sensor_w / aspect
    else:  # 'VERTICAL'
        eff_h = sensor_h
        eff_w = sensor_h * aspect

    return eff_w, eff_h


def get_camera_2d_frame_bounds(context, region, rv3d, cam_obj):
    """Project the live camera view_frame corners into 2D region pixel coordinates."""
    scene = context.scene
    view_frame = cam_obj.data.view_frame(scene=scene)
    mat = cam_obj.matrix_world

    pts_2d = []
    for corner in view_frame:
        world_pt = mat @ corner
        pt_2d = location_3d_to_region_2d(region, rv3d, world_pt)
        if pt_2d is None:
            return None
        pts_2d.append(pt_2d)

    xs = [p.x for p in pts_2d]
    ys = [p.y for p in pts_2d]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)

    if (max_x - min_x) < 1.0 or (max_y - min_y) < 1.0:
        return None

    return min_x, max_x, min_y, max_y


def capture_base_camera_params(context, settings, cam_obj):
    """
    Record current camera shift and optical parameters at the configured Base Resolution
    (100% reference without overscan).
    """
    base_aspect = get_base_resolution_aspect(settings)
    cam_data = cam_obj.data
    base_sw, base_sh = get_camera_effective_sensor(cam_data, base_aspect)

    settings.base_cam_name = cam_obj.name
    settings.base_lens = max(1e-4, cam_data.lens)
    settings.base_sensor_w = base_sw
    settings.base_sensor_h = base_sh
    settings.base_ortho_scale = cam_data.ortho_scale
    settings.base_aspect = base_aspect
    settings.base_shift_x = cam_data.shift_x
    settings.base_shift_y = cam_data.shift_y
    settings.has_base_ref = True


def compute_reference_box_from_camera_rect(scene, cam_obj, settings, layer, cam_cx, cam_cy, cam_w, cam_h):
    """
    Compute the reference camera box (eff_cx, eff_cy, eff_w, eff_h) from a given
    2D camera rectangle (cam_cx, cam_cy, cam_w, cam_h) for a specific layer.
    Used identically for both Viewport 2D overlay and Output Resolution offscreen rendering.
    """
    r = scene.render
    cur_w_px = max(1, r.resolution_x) * max(1e-6, r.pixel_aspect_x)
    cur_h_px = max(1, r.resolution_y) * max(1e-6, r.pixel_aspect_y)

    base_w_px = max(1, settings.base_res_x) * max(1e-6, settings.base_pixel_aspect_x)
    base_h_px = max(1, settings.base_res_y) * max(1e-6, settings.base_pixel_aspect_y)

    rel_scale_x = base_w_px / cur_w_px
    rel_scale_y = base_h_px / cur_h_px

    ref_cx = cam_cx
    ref_cy = cam_cy
    ref_w = cam_w * rel_scale_x
    ref_h = cam_h * rel_scale_y

    if settings.lock_screen_frame and settings.has_base_ref and cam_obj and cam_obj.type == 'CAMERA':
        cur_aspect = get_render_aspect(scene)
        cam_data = cam_obj.data

        if cam_data.type == 'PERSP':
            cur_sw, cur_sh = get_camera_effective_sensor(cam_data, cur_aspect)
            base_sw = max(1e-4, settings.base_sensor_w)
            base_sh = max(1e-4, settings.base_sensor_h)

            cur_max_s = max(cur_sw, cur_sh)
            base_max_s = max(base_sw, base_sh)

            delta_sx = (settings.base_shift_x * base_max_s) - (cam_data.shift_x * cur_max_s)
            delta_sy = (settings.base_shift_y * base_max_s) - (cam_data.shift_y * cur_max_s)

            shift_offset_x = (delta_sx / max(1e-6, cur_sw)) * cam_w
            shift_offset_y = (delta_sy / max(1e-6, cur_sh)) * cam_h

            ref_cx = cam_cx + shift_offset_x
            ref_cy = cam_cy + shift_offset_y

        elif cam_data.type == 'ORTHO':
            cur_ortho = max(1e-4, cam_data.ortho_scale)
            base_ortho = max(1e-4, settings.base_ortho_scale)
            base_aspect = max(1e-6, settings.base_aspect)

            if cur_aspect >= 1.0:
                cur_w = cur_ortho
                cur_h = cur_ortho / cur_aspect
            else:
                cur_h = cur_ortho
                cur_w = cur_ortho * cur_aspect

            if base_aspect >= 1.0:
                base_w = base_ortho
                base_h = base_ortho / base_aspect
            else:
                base_h = base_ortho
                base_w = base_ortho * base_aspect

            cur_max_w = max(cur_w, cur_h)
            base_max_w = max(base_w, base_h)

            delta_x = (settings.base_shift_x * base_max_w) - (cam_data.shift_x * cur_max_w)
            delta_y = (settings.base_shift_y * base_max_w) - (cam_data.shift_y * cur_max_w)

            shift_offset_x = (delta_x / max(1e-6, cur_w)) * cam_w
            shift_offset_y = (delta_y / max(1e-6, cur_h)) * cam_h

            ref_cx = cam_cx + shift_offset_x
            ref_cy = cam_cy + shift_offset_y

    # Apply layer's combined group offset and scale (moves and scales layer's tap & frames together)
    grp_scale = layer.group_scale_pct / 100.0
    eff_cx = ref_cx + ref_w * (layer.group_pos_x_pct / 100.0)
    eff_cy = ref_cy + ref_h * (layer.group_pos_y_pct / 100.0)
    eff_w = ref_w * grp_scale
    eff_h = ref_h * grp_scale

    return eff_cx, eff_cy, eff_w, eff_h


def get_reference_screen_box(context, region, rv3d, cam_obj, settings, layer):
    """
    Compute the reference camera box (ref_cx, ref_cy, ref_w, ref_h) in 2D region pixels
    for a specific layer.
    """
    bounds = get_camera_2d_frame_bounds(context, region, rv3d, cam_obj)
    if bounds is None:
        return None

    min_x, max_x, min_y, max_y = bounds
    cam_w = max_x - min_x
    cam_h = max_y - min_y
    cam_cx = 0.5 * (min_x + max_x)
    cam_cy = 0.5 * (min_y + max_y)

    return compute_reference_box_from_camera_rect(
        context.scene, cam_obj, settings, layer, cam_cx, cam_cy, cam_w, cam_h
    )


def compute_frame_2d_rect_from_ref_box(ref_box, item):
    """Compute 2D rectangle (x0, y0, x1, y1) from a reference box."""
    ref_cx, ref_cy, ref_w, ref_h = ref_box

    rect_w = ref_w * (item.width_pct / 100.0)
    rect_h = ref_h * (item.height_pct / 100.0)
    rect_cx = ref_cx + ref_w * (item.pos_x_pct / 100.0)
    rect_cy = ref_cy + ref_h * (item.pos_y_pct / 100.0)

    x0 = rect_cx - 0.5 * rect_w
    x1 = rect_cx + 0.5 * rect_w
    y0 = rect_cy - 0.5 * rect_h
    y1 = rect_cy + 0.5 * rect_h

    return x0, y0, x1, y1


def compute_frame_2d_rect(context, cam_obj, settings, layer, item):
    """Compute 2D screen-space rectangle (x0, y0, x1, y1) in region pixels."""
    region = context.region
    rv3d = context.space_data.region_3d
    if not region or not rv3d:
        return None

    ref_box = get_reference_screen_box(context, region, rv3d, cam_obj, settings, layer)
    if ref_box is None:
        return None

    return compute_frame_2d_rect_from_ref_box(ref_box, item)


def split_frame_line_vertices(x0, y0, x1, y1, item):
    """Build separate 2D line segment vertex lists for outer border and optional guides."""
    border_verts = [
        (x0, y0), (x1, y0),
        (x1, y0), (x1, y1),
        (x1, y1), (x0, y1),
        (x0, y1), (x0, y0),
    ]

    guide_verts = []
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)
    w = x1 - x0
    h = y1 - y0

    if item.show_center_cross:
        tick_x = min(w * 0.05, 16.0)
        tick_y = min(h * 0.05, 16.0)
        guide_verts.extend([
            (cx - tick_x, cy), (cx + tick_x, cy),
            (cx, cy - tick_y), (cx, cy + tick_y),
        ])

    if getattr(item, "show_frame_center", False):
        edge_tick_x = min(w * 0.10, 32.0) * (2.0 / 3.0)
        edge_tick_y = min(h * 0.10, 32.0) * (2.0 / 3.0)
        guide_verts.extend([
            (x0, cy), (x0 + edge_tick_x, cy),
            (x1, cy), (x1 - edge_tick_x, cy),
            (cx, y0), (cx, y0 + edge_tick_y),
            (cx, y1), (cx, y1 - edge_tick_y),
        ])

    if item.show_thirds:
        x_13 = x0 + w / 3.0
        x_23 = x0 + 2.0 * w / 3.0
        y_13 = y0 + h / 3.0
        y_23 = y0 + 2.0 * h / 3.0
        guide_verts.extend([
            (x_13, y0), (x_13, y1),
            (x_23, y0), (x_23, y1),
            (x0, y_13), (x1, y_13),
            (x0, y_23), (x1, y_23),
        ])

    if item.show_diagonals:
        guide_verts.extend([
            (x0, y0), (x1, y1),
            (x0, y1), (x1, y0),
        ])

    return border_verts, guide_verts


def build_frame_line_vertices(x0, y0, x1, y1, item):
    """Build combined 2D line segment vertex list for outer border and optional guides."""
    border_verts, guide_verts = split_frame_line_vertices(x0, y0, x1, y1, item)
    return border_verts + guide_verts


def draw_polyline_2d_size(verts, color, line_width, viewport_w, viewport_h):
    """Draw anti-aliased 2D lines in Blender 4.2 - 5.3 using POLYLINE_UNIFORM_COLOR."""
    if not verts:
        return

    shader = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
    batch = batch_for_shader(shader, 'LINES', {"pos": verts})

    prev_blend = gpu.state.blend_get()
    gpu.state.blend_set('ALPHA')

    shader.bind()
    shader.uniform_float("viewportSize", (float(viewport_w), float(viewport_h)))
    shader.uniform_float("lineWidth", float(line_width))
    shader.uniform_float("color", (color[0], color[1], color[2], color[3]))

    batch.draw(shader)

    gpu.state.blend_set(prev_blend)


def draw_polyline_2d(verts, color, line_width, region):
    """Draw anti-aliased 2D lines into a 3D Viewport region."""
    draw_polyline_2d_size(verts, color, line_width, region.width, region.height)


def draw_triangles_2d(verts, color):
    """Draw solid 2D triangles with alpha blending using UNIFORM_COLOR."""
    if not verts:
        return

    shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    batch = batch_for_shader(shader, 'TRIS', {"pos": verts})

    prev_blend = gpu.state.blend_get()
    gpu.state.blend_set('ALPHA')

    shader.bind()
    shader.uniform_float("color", (color[0], color[1], color[2], color[3]))

    batch.draw(shader)

    gpu.state.blend_set(prev_blend)


# ---------------------------------------------------------------------------
# Animation Pegbar Tap (3-Hole Registration Mark) Geometry & Drawing
# ---------------------------------------------------------------------------

def _capsule_points(half_straight, radius, segments=20):
    """Generate CCW perimeter points for a horizontal stadium/capsule centered at (0, 0)."""
    pts = []
    for i in range(segments + 1):
        ang = -0.5 * math.pi + (math.pi * i / segments)
        pts.append((half_straight + radius * math.cos(ang), radius * math.sin(ang)))
    for i in range(segments + 1):
        ang = 0.5 * math.pi + (math.pi * i / segments)
        pts.append((-half_straight + radius * math.cos(ang), radius * math.sin(ang)))
    return pts


def _circle_points(radius, segments=32):
    """Generate CCW perimeter points for a circle centered at (0, 0)."""
    pts = []
    for i in range(segments):
        ang = (2.0 * math.pi * i) / segments
        pts.append((radius * math.cos(ang), radius * math.sin(ang)))
    return pts


def _build_cutout_block_triangles(block_w, block_h, hole_pts):
    """Triangulate a rectangular tap block centered at (0, 0) with a convex hole cut out."""
    hw = 0.5 * block_w
    hh = 0.5 * block_h
    tris = []
    n = len(hole_pts)

    for i in range(n):
        p0 = hole_pts[i]
        p1 = hole_pts[(i + 1) % n]

        tx0 = (hw / abs(p0[0])) if abs(p0[0]) > 1e-6 else 1e9
        ty0 = (hh / abs(p0[1])) if abs(p0[1]) > 1e-6 else 1e9
        t0 = min(tx0, ty0)
        b0 = (p0[0] * t0, p0[1] * t0)

        tx1 = (hw / abs(p1[0])) if abs(p1[0]) > 1e-6 else 1e9
        ty1 = (hh / abs(p1[1])) if abs(p1[1]) > 1e-6 else 1e9
        t1 = min(tx1, ty1)
        b1 = (p1[0] * t1, p1[1] * t1)

        if abs(abs(b0[0]) - hw) < 1e-3 and abs(abs(b1[1]) - hh) < 1e-3:
            corner = (math.copysign(hw, b0[0]), math.copysign(hh, b1[1]))
            tris.extend([p0, b0, corner, p0, corner, p1, p1, corner, b1])
        elif abs(abs(b0[1]) - hh) < 1e-3 and abs(abs(b1[0]) - hw) < 1e-3:
            corner = (math.copysign(hw, b1[0]), math.copysign(hh, b0[1]))
            tris.extend([p0, b0, corner, p0, corner, p1, p1, corner, b1])
        else:
            tris.extend([p0, b0, b1, p0, b1, p1])

    return tris


def _fan_triangulate(pts):
    """Triangulate a convex CCW polygon around origin (0, 0)."""
    tris = []
    n = len(pts)
    for i in range(n):
        p0 = pts[i]
        p1 = pts[(i + 1) % n]
        tris.extend([(0.0, 0.0), p0, p1])
    return tris


def draw_animation_pegbar_tap_for_ref_box(ref_box, layer, viewport_w, viewport_h):
    """
    Draw traditional 3-hole anime pegbar tap (left elongated slot, center round hole,
    right elongated slot) anchored to a given reference camera box.
    """
    if not layer.tap_enabled or ref_box is None:
        return

    opacity_factor = max(0.0, min(1.0, layer.tap_opacity_pct / 100.0))
    if opacity_factor <= 0.001:
        return

    ref_cx, ref_cy, ref_w, ref_h = ref_box

    scale_factor = layer.tap_scale_pct / 100.0
    unit = ref_w * 0.095 * scale_factor
    if unit < 1.5:
        return

    side_w = unit * 1.15
    side_h = unit * 0.62
    slot_half_straight = side_w * 0.23
    slot_radius = side_h * 0.145

    center_w = unit * 0.72
    center_h = unit * 0.62
    center_hole_r = side_h * 0.225

    pitch = ref_w * (layer.tap_spacing_pct / 100.0)

    tap_cx = ref_cx + ref_w * (layer.tap_pos_x_pct / 100.0)
    tap_cy = ref_cy + ref_h * (layer.tap_pos_y_pct / 100.0)

    slot_pts = _capsule_points(slot_half_straight, slot_radius, segments=18)
    circle_pts = _circle_points(center_hole_r, segments=32)

    side_body_local = _build_cutout_block_triangles(side_w, side_h, slot_pts)
    side_hole_local = _fan_triangulate(slot_pts)

    center_body_local = _build_cutout_block_triangles(center_w, center_h, circle_pts)
    center_hole_local = _fan_triangulate(circle_pts)

    body_tris = []
    hole_tris = []

    for px, py in side_body_local:
        body_tris.append((tap_cx + px - pitch, tap_cy + py))
    for px, py in side_hole_local:
        hole_tris.append((tap_cx + px - pitch, tap_cy + py))

    for px, py in center_body_local:
        body_tris.append((tap_cx + px, tap_cy + py))
    for px, py in center_hole_local:
        hole_tris.append((tap_cx + px, tap_cy + py))

    for px, py in side_body_local:
        body_tris.append((tap_cx + px + pitch, tap_cy + py))
    for px, py in side_hole_local:
        hole_tris.append((tap_cx + px + pitch, tap_cy + py))

    hole_col = (
        layer.tap_hole_color[0],
        layer.tap_hole_color[1],
        layer.tap_hole_color[2],
        layer.tap_hole_color[3] * opacity_factor,
    )
    body_col = (
        layer.tap_color[0],
        layer.tap_color[1],
        layer.tap_color[2],
        layer.tap_color[3] * opacity_factor,
    )

    if hole_col[3] > 0.001:
        draw_triangles_2d(hole_tris, hole_col)
    if body_col[3] > 0.001:
        draw_triangles_2d(body_tris, body_col)

    outline_verts = []
    for ox, bw, bh, hpts in (
        (-pitch, side_w, side_h, slot_pts),
        (0.0, center_w, center_h, circle_pts),
        (+pitch, side_w, side_h, slot_pts),
    ):
        hw = 0.5 * bw
        hh = 0.5 * bh
        corners = [
            (tap_cx + ox - hw, tap_cy - hh),
            (tap_cx + ox + hw, tap_cy - hh),
            (tap_cx + ox + hw, tap_cy + hh),
            (tap_cx + ox - hw, tap_cy + hh),
        ]
        for i in range(4):
            outline_verts.extend([corners[i], corners[(i + 1) % 4]])

        n = len(hpts)
        for i in range(n):
            p0 = (tap_cx + ox + hpts[i][0], tap_cy + hpts[i][1])
            p1 = (tap_cx + ox + hpts[(i + 1) % n][0], tap_cy + hpts[(i + 1) % n][1])
            outline_verts.extend([p0, p1])

    border_col = (
        min(1.0, layer.tap_color[0] * 0.7),
        min(1.0, layer.tap_color[1] * 0.7),
        min(1.0, layer.tap_color[2] * 0.7),
        layer.tap_color[3] * opacity_factor,
    )
    if border_col[3] > 0.001:
        draw_polyline_2d_size(outline_verts, border_col, 1.25, viewport_w, viewport_h)


def draw_animation_pegbar_tap(context, cam_obj, settings, layer, region):
    """Draw 3-hole anime pegbar tap into a 3D Viewport region."""
    if not layer.tap_enabled:
        return
    rv3d = context.space_data.region_3d
    ref_box = get_reference_screen_box(context, region, rv3d, cam_obj, settings, layer)
    if ref_box is None:
        return
    draw_animation_pegbar_tap_for_ref_box(ref_box, layer, region.width, region.height)


def has_visible_custom_frame_elements(settings, ignore_line_opacity=False):
    """Return True if at least one visible layer has a visible frame or enabled pegbar tap."""
    for layer in settings.layers:
        if not layer.visible:
            continue
        if layer.tap_enabled and layer.tap_opacity_pct > 0.1:
            return True
        for item in layer.frames:
            if not item.visible:
                continue
            line_opacity = 1.0 if ignore_line_opacity else max(0.0, min(1.0, item.line_opacity_pct / 100.0))
            if (item.color[3] * line_opacity) > 0.001:
                return True
    return False


def _draw_aa_line_on_canvas(canvas, x0, y0, x1, y1, width, rgba):
    """
    Rasterize a single anti-aliased line segment onto an (H, W, 4) premultiplied float32
    bitmap canvas (bottom-to-top Y, matching Blender image pixel layout).
    """
    h, w, _ = canvas.shape
    dx = float(x1) - float(x0)
    dy = float(y1) - float(y0)
    seg_len = math.hypot(dx, dy)
    if seg_len < 1e-6:
        return

    half_w = max(0.5, float(width) * 0.5)
    feather = 0.75
    r_max = half_w + feather

    pad = int(math.ceil(r_max + 2.0))
    px_min = max(0, int(math.floor(min(x0, x1))) - pad)
    px_max = min(w - 1, int(math.ceil(max(x0, x1))) + pad)
    py_min = max(0, int(math.floor(min(y0, y1))) - pad)
    py_max = min(h - 1, int(math.ceil(max(y0, y1))) + pad)

    if px_min > px_max or py_min > py_max:
        return

    xs = np.arange(px_min, px_max + 1, dtype=np.float32) + 0.5
    ys = np.arange(py_min, py_max + 1, dtype=np.float32) + 0.5
    gx, gy = np.meshgrid(xs, ys)

    ux = gx - float(x0)
    uy = gy - float(y0)
    seg_len_sq = dx * dx + dy * dy
    t = np.clip((ux * dx + uy * dy) / seg_len_sq, 0.0, 1.0)
    proj_x = float(x0) + t * dx
    proj_y = float(y0) + t * dy
    dist = np.hypot(gx - proj_x, gy - proj_y)

    cov = np.clip((r_max - dist) / (2.0 * feather), 0.0, 1.0)
    src_a = np.clip(float(rgba[3]) * cov, 0.0, 1.0)
    mask = src_a > 1e-5
    if not np.any(mask):
        return

    sub = canvas[py_min:py_max + 1, px_min:px_max + 1]
    a_m = src_a[mask][..., None]
    src_premul_rgb = np.array([float(rgba[0]), float(rgba[1]), float(rgba[2])], dtype=np.float32) * a_m
    dst_rgb = sub[mask][:, :3]
    dst_a = sub[mask][:, 3:4]

    out_a = a_m + dst_a * (1.0 - a_m)
    out_rgb = src_premul_rgb + dst_rgb * (1.0 - a_m)

    new_sub = sub.copy()
    new_sub[mask, :3] = out_rgb
    new_sub[mask, 3:4] = out_a
    canvas[py_min:py_max + 1, px_min:px_max + 1] = new_sub


def _point_in_poly_mask(gx, gy, poly_pts):
    """Return boolean mask of points (gx, gy) inside a convex/CCW polygon."""
    n = len(poly_pts)
    if n < 3:
        return np.zeros_like(gx, dtype=bool)
    inside = np.ones_like(gx, dtype=bool)
    for i in range(n):
        x0, y0 = poly_pts[i]
        x1, y1 = poly_pts[(i + 1) % n]
        cross = (x1 - x0) * (gy - y0) - (y1 - y0) * (gx - x0)
        inside &= cross >= -1e-5
    return inside


def _draw_tap_block_on_canvas(canvas, cx, cy, bw, bh, hole_pts, body_rgba, hole_rgba, outline_rgba):
    """Rasterize a single pegbar tap block (body, hole cutout, and crisp outline) onto the bitmap canvas."""
    h, w, _ = canvas.shape
    hw = 0.5 * bw
    hh = 0.5 * bh
    pad = 4.0

    px_min = max(0, int(math.floor(cx - hw - pad)))
    px_max = min(w - 1, int(math.ceil(cx + hw + pad)))
    py_min = max(0, int(math.floor(cy - hh - pad)))
    py_max = min(h - 1, int(math.ceil(cy + hh + pad)))

    if px_min <= px_max and py_min <= py_max:
        xs = np.arange(px_min, px_max + 1, dtype=np.float32) + 0.5
        ys = np.arange(py_min, py_max + 1, dtype=np.float32) + 0.5
        gx, gy = np.meshgrid(xs, ys)

        in_rect = (
            (gx >= cx - hw) & (gx <= cx + hw)
            & (gy >= cy - hh) & (gy <= cy + hh)
        )
        world_hole = [(cx + px, cy + py) for px, py in hole_pts]
        in_hole = _point_in_poly_mask(gx, gy, world_hole)

        sub = canvas[py_min:py_max + 1, px_min:px_max + 1]
        new_sub = sub.copy()

        h_alpha = float(hole_rgba[3])
        if h_alpha > 1e-5 and np.any(in_hole):
            h_rgb = np.array([float(hole_rgba[0]), float(hole_rgba[1]), float(hole_rgba[2])], dtype=np.float32)
            new_sub[in_hole, :3] = h_rgb * h_alpha + new_sub[in_hole, :3] * (1.0 - h_alpha)
            new_sub[in_hole, 3] = h_alpha + new_sub[in_hole, 3] * (1.0 - h_alpha)

        b_alpha = float(body_rgba[3])
        body_mask = in_rect & (~in_hole)
        if b_alpha > 1e-5 and np.any(body_mask):
            b_rgb = np.array([float(body_rgba[0]), float(body_rgba[1]), float(body_rgba[2])], dtype=np.float32)
            new_sub[body_mask, :3] = b_rgb * b_alpha + new_sub[body_mask, :3] * (1.0 - b_alpha)
            new_sub[body_mask, 3] = b_alpha + new_sub[body_mask, 3] * (1.0 - b_alpha)

        canvas[py_min:py_max + 1, px_min:px_max + 1] = new_sub

    if float(outline_rgba[3]) > 1e-5:
        corners = [
            (cx - hw, cy - hh),
            (cx + hw, cy - hh),
            (cx + hw, cy + hh),
            (cx - hw, cy + hh),
        ]
        for i in range(4):
            p0 = corners[i]
            p1 = corners[(i + 1) % 4]
            _draw_aa_line_on_canvas(canvas, p0[0], p0[1], p1[0], p1[1], 1.25, outline_rgba)

        n = len(hole_pts)
        for i in range(n):
            p0 = (cx + hole_pts[i][0], cy + hole_pts[i][1])
            p1 = (cx + hole_pts[(i + 1) % n][0], cy + hole_pts[(i + 1) % n][1])
            _draw_aa_line_on_canvas(canvas, p0[0], p0[1], p1[0], p1[1], 1.25, outline_rgba)


def _rasterize_pegbar_tap_bitmap(canvas, ref_box, layer):
    """Rasterize 3-hole anime pegbar tap directly onto the bitmap canvas."""
    if not layer.tap_enabled or ref_box is None:
        return

    opacity_factor = max(0.0, min(1.0, layer.tap_opacity_pct / 100.0))
    if opacity_factor <= 0.001:
        return

    ref_cx, ref_cy, ref_w, ref_h = ref_box
    scale_factor = layer.tap_scale_pct / 100.0
    unit = ref_w * 0.095 * scale_factor
    if unit < 1.5:
        return

    side_w = unit * 1.15
    side_h = unit * 0.62
    slot_half_straight = side_w * 0.23
    slot_radius = side_h * 0.145

    center_w = unit * 0.72
    center_h = unit * 0.62
    center_hole_r = side_h * 0.225

    pitch = ref_w * (layer.tap_spacing_pct / 100.0)
    tap_cx = ref_cx + ref_w * (layer.tap_pos_x_pct / 100.0)
    tap_cy = ref_cy + ref_h * (layer.tap_pos_y_pct / 100.0)

    slot_pts = _capsule_points(slot_half_straight, slot_radius, segments=18)
    circle_pts = _circle_points(center_hole_r, segments=32)

    hole_col = (
        layer.tap_hole_color[0],
        layer.tap_hole_color[1],
        layer.tap_hole_color[2],
        layer.tap_hole_color[3] * opacity_factor,
    )
    body_col = (
        layer.tap_color[0],
        layer.tap_color[1],
        layer.tap_color[2],
        layer.tap_color[3] * opacity_factor,
    )
    border_col = (
        min(1.0, layer.tap_color[0] * 0.7),
        min(1.0, layer.tap_color[1] * 0.7),
        min(1.0, layer.tap_color[2] * 0.7),
        layer.tap_color[3] * opacity_factor,
    )

    _draw_tap_block_on_canvas(canvas, tap_cx - pitch, tap_cy, side_w, side_h, slot_pts, body_col, hole_col, border_col)
    _draw_tap_block_on_canvas(canvas, tap_cx, tap_cy, center_w, center_h, circle_pts, body_col, hole_col, border_col)
    _draw_tap_block_on_canvas(canvas, tap_cx + pitch, tap_cy, side_w, side_h, slot_pts, body_col, hole_col, border_col)


def render_custom_frames_to_image(context, filepath, file_format='PNG'):
    """
    Rasterize ONLY the current visible custom frames and pegbar taps into a transparent
    RGBA bitmap at the Output Properties resolution (resolution_x * resolution_percentage,
    resolution_y * resolution_percentage) and save as an image file.
    """
    scene = context.scene
    settings = scene.ccf_settings
    r = scene.render

    pct = max(1, int(r.resolution_percentage)) / 100.0
    out_w = max(1, int(round(r.resolution_x * pct)))
    out_h = max(1, int(round(r.resolution_y * pct)))

    cam_obj = get_active_camera(context)
    if settings.lock_screen_frame and not settings.has_base_ref:
        if cam_obj and cam_obj.type == 'CAMERA':
            capture_base_camera_params(context, settings, cam_obj)

    canvas = np.zeros((out_h, out_w, 4), dtype=np.float32)

    cam_cx = 0.5 * float(out_w)
    cam_cy = 0.5 * float(out_h)
    cam_w = float(out_w)
    cam_h = float(out_h)

    for layer in settings.layers:
        if not layer.visible:
            continue

        ref_box = compute_reference_box_from_camera_rect(
            scene, cam_obj, settings, layer, cam_cx, cam_cy, cam_w, cam_h
        )
        if ref_box is None:
            continue

        for item in layer.frames:
            if not item.visible:
                continue

            # Ignore frame line opacity on export and treat it as 100%
            line_opacity = 1.0
            effective_alpha = item.color[3] * line_opacity
            if effective_alpha <= 0.001:
                continue

            rect = compute_frame_2d_rect_from_ref_box(ref_box, item)
            if rect is None:
                continue

            x0, y0, x1, y1 = rect
            border_verts, guide_verts = split_frame_line_vertices(x0, y0, x1, y1, item)
            draw_col = (item.color[0], item.color[1], item.color[2], effective_alpha)
            for idx in range(0, len(border_verts) - 1, 2):
                p0 = border_verts[idx]
                p1 = border_verts[idx + 1]
                _draw_aa_line_on_canvas(canvas, p0[0], p0[1], p1[0], p1[1], item.line_width, draw_col)
            guide_width = max(0.5, item.line_width * 0.5)
            for idx in range(0, len(guide_verts) - 1, 2):
                p0 = guide_verts[idx]
                p1 = guide_verts[idx + 1]
                _draw_aa_line_on_canvas(canvas, p0[0], p0[1], p1[0], p1[1], guide_width, draw_col)

        _rasterize_pegbar_tap_bitmap(canvas, ref_box, layer)

    flat_arr = canvas.reshape((out_h * out_w, 4)).copy()
    alpha = flat_arr[:, 3:4]
    mask = alpha > 1e-6
    rgb = np.where(mask, flat_arr[:, :3] / np.maximum(alpha, 1e-6), 0.0)
    flat_arr[:, :3] = np.clip(rgb, 0.0, 1.0)
    flat_arr[:, 3:4] = np.clip(alpha, 0.0, 1.0)
    flat_pixels = flat_arr.ravel()

    img = bpy.data.images.new(
        name="_CCF_RenderCustomFrameTemp",
        width=out_w,
        height=out_h,
        alpha=True,
        float_buffer=(file_format == 'OPEN_EXR'),
    )
    img.alpha_mode = 'STRAIGHT'

    img_settings = scene.render.image_settings
    orig_fmt = img_settings.file_format
    orig_mode = img_settings.color_mode
    orig_depth = img_settings.color_depth

    try:
        img.pixels.foreach_set(flat_pixels)
        img_settings.file_format = file_format
        if file_format in {'PNG', 'TIFF', 'TARGA', 'OPEN_EXR'}:
            img_settings.color_mode = 'RGBA'
        else:
            img_settings.color_mode = 'RGB'
        if file_format == 'OPEN_EXR':
            img_settings.color_depth = '16'
        else:
            img_settings.color_depth = '8'
        img.save_render(filepath=filepath, scene=scene)
    finally:
        img_settings.file_format = orig_fmt
        img_settings.color_mode = orig_mode
        img_settings.color_depth = orig_depth
        bpy.data.images.remove(img)

    return out_w, out_h


# ---------------------------------------------------------------------------
# PropertyGroups
# ---------------------------------------------------------------------------

def tag_redraw_view3d(self, context):
    if context and context.screen:
        for area in context.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


class CCF_FrameItem(PropertyGroup):
    name: StringProperty(
        name="Frame Name",
        default="Custom Frame",
        update=tag_redraw_view3d,
    )
    visible: BoolProperty(
        name="Visible",
        default=True,
        update=tag_redraw_view3d,
    )
    color: FloatVectorProperty(
        name="Line Color",
        subtype='COLOR',
        size=4,
        min=0.0,
        max=1.0,
        default=(1.0, 0.25, 0.25, 0.95),
        update=tag_redraw_view3d,
    )
    line_width: FloatProperty(
        name="Line Width",
        min=0.5,
        max=20.0,
        soft_min=1.0,
        soft_max=10.0,
        default=2.0,
        subtype='PIXEL',
        update=tag_redraw_view3d,
    )
    line_opacity_pct: FloatProperty(
        name="Line Opacity (%)",
        description="Opacity of the custom frame lines",
        min=0.0,
        max=100.0,
        default=50.0,
        subtype='PERCENTAGE',
        update=tag_redraw_view3d,
    )
    width_pct: FloatProperty(
        name="Width (%)",
        min=1.0,
        max=500.0,
        soft_min=10.0,
        soft_max=150.0,
        default=90.0,
        subtype='PERCENTAGE',
        update=tag_redraw_view3d,
    )
    height_pct: FloatProperty(
        name="Height (%)",
        min=1.0,
        max=500.0,
        soft_min=10.0,
        soft_max=150.0,
        default=90.0,
        subtype='PERCENTAGE',
        update=tag_redraw_view3d,
    )
    pos_x_pct: FloatProperty(
        name="Position X (%)",
        min=-500.0,
        max=500.0,
        soft_min=-500.0,
        soft_max=500.0,
        default=0.0,
        subtype='PERCENTAGE',
        update=tag_redraw_view3d,
    )
    pos_y_pct: FloatProperty(
        name="Position Y (%)",
        min=-500.0,
        max=500.0,
        soft_min=-500.0,
        soft_max=500.0,
        default=0.0,
        subtype='PERCENTAGE',
        update=tag_redraw_view3d,
    )
    show_center_cross: BoolProperty(
        name="Center Crosshair",
        default=True,
        update=tag_redraw_view3d,
    )
    show_frame_center: BoolProperty(
        name="Frame Center",
        description="Draw short inward tick lines from the center of each frame edge toward the center crosshair",
        default=False,
        update=tag_redraw_view3d,
    )
    show_thirds: BoolProperty(
        name="Rule of Thirds",
        default=False,
        update=tag_redraw_view3d,
    )
    show_diagonals: BoolProperty(
        name="Diagonal Guides",
        default=False,
        update=tag_redraw_view3d,
    )


class CCF_LayerItem(PropertyGroup):
    """A custom frame layer containing its own frames, pegbar tap settings, and combined transform."""
    name: StringProperty(
        name="Layer Name",
        default="Frame_01",
        update=tag_redraw_view3d,
    )
    visible: BoolProperty(
        name="Visible",
        default=True,
        update=tag_redraw_view3d,
    )

    # Custom Frame Adjustment (Tap & Frame together for this layer)
    group_pos_x_pct: FloatProperty(
        name="Position X (%)",
        description="Move both the pegbar tap and all custom frames in the active layer horizontally together",
        min=-500.0,
        max=500.0,
        soft_min=-500.0,
        soft_max=500.0,
        default=0.0,
        subtype='PERCENTAGE',
        update=tag_redraw_view3d,
    )
    group_pos_y_pct: FloatProperty(
        name="Position Y (%)",
        description="Move both the pegbar tap and all custom frames in the active layer vertically together",
        min=-500.0,
        max=500.0,
        soft_min=-500.0,
        soft_max=500.0,
        default=0.0,
        subtype='PERCENTAGE',
        update=tag_redraw_view3d,
    )
    group_scale_pct: FloatProperty(
        name="Scale (%)",
        description="Uniformly scale both the pegbar tap and all custom frames in the active layer together",
        min=1.0,
        max=500.0,
        soft_min=10.0,
        soft_max=200.0,
        default=100.0,
        subtype='PERCENTAGE',
        update=tag_redraw_view3d,
    )

    # Frames inside this layer
    frames: CollectionProperty(type=CCF_FrameItem)
    active_index: IntProperty(
        name="Active Frame Index",
        default=0,
        update=tag_redraw_view3d,
    )

    # Animation Pegbar Tap (3-hole registration mark) settings for this layer
    tap_enabled: BoolProperty(
        name="Show Animation Pegbar Tap",
        description="Display 3-hole anime pegbar registration marks (left slot, center circle, right slot) in Camera View",
        default=True,
        update=tag_redraw_view3d,
    )
    tap_color: FloatVectorProperty(
        name="Tap Color",
        subtype='COLOR',
        size=4,
        min=0.0,
        max=1.0,
        default=(0.12, 0.11, 0.09, 1.0),
        update=tag_redraw_view3d,
    )
    tap_hole_color: FloatVectorProperty(
        name="Tap Hole Color",
        subtype='COLOR',
        size=4,
        min=0.0,
        max=1.0,
        default=(1.0, 1.0, 1.0, 1.0),
        update=tag_redraw_view3d,
    )
    tap_opacity_pct: FloatProperty(
        name="Tap Opacity (%)",
        description="Overall opacity of the animation pegbar tap",
        min=0.0,
        max=100.0,
        default=50.0,
        subtype='PERCENTAGE',
        update=tag_redraw_view3d,
    )
    tap_scale_pct: FloatProperty(
        name="Tap Scale (%)",
        min=10.0,
        max=500.0,
        soft_min=30.0,
        soft_max=200.0,
        default=100.0,
        subtype='PERCENTAGE',
        update=tag_redraw_view3d,
    )
    tap_spacing_pct: FloatProperty(
        name="Tap Spacing (%)",
        min=5.0,
        max=100.0,
        soft_min=15.0,
        soft_max=50.0,
        default=30.0,
        subtype='PERCENTAGE',
        update=tag_redraw_view3d,
    )
    tap_pos_x_pct: FloatProperty(
        name="Tap Position X (%)",
        min=-500.0,
        max=500.0,
        soft_min=-500.0,
        soft_max=500.0,
        default=0.0,
        subtype='PERCENTAGE',
        update=tag_redraw_view3d,
    )
    tap_pos_y_pct: FloatProperty(
        name="Tap Position Y (%)",
        min=-500.0,
        max=500.0,
        soft_min=-500.0,
        soft_max=500.0,
        default=44.0,
        subtype='PERCENTAGE',
        update=tag_redraw_view3d,
    )


class CCF_PresetItem(PropertyGroup):
    name: StringProperty(name="Preset Name", default="Preset")
    data_json: StringProperty(name="JSON Data", default="{}")


_updating_base_res = False


def get_active_layer(settings):
    """Return the currently selected CCF_LayerItem, or None if none exist."""
    if 0 <= settings.active_layer_index < len(settings.layers):
        return settings.layers[settings.active_layer_index]
    return None


def _refresh_base_ref_for_new_resolution(settings, context):
    """Recalculate base camera reference when Base Resolution changes."""
    settings.base_aspect = get_base_resolution_aspect(settings)
    if context:
        cam_obj = get_active_camera(context)
        if cam_obj and cam_obj.type == 'CAMERA':
            capture_base_camera_params(context, settings, cam_obj)
    tag_redraw_view3d(settings, context)


def on_base_res_preset_update(self, context):
    global _updating_base_res
    if _updating_base_res:
        return
    key = self.base_res_preset
    if key == "CUSTOM":
        _refresh_base_ref_for_new_resolution(self, context)
        return
    preset = find_render_preset_by_key(key)
    if preset is not None:
        _updating_base_res = True
        try:
            self.base_res_x = preset["res_x"]
            self.base_res_y = preset["res_y"]
            self.base_pixel_aspect_x = preset["asp_x"]
            self.base_pixel_aspect_y = preset["asp_y"]
        finally:
            _updating_base_res = False
    _refresh_base_ref_for_new_resolution(self, context)


def on_base_res_value_update(self, context):
    global _updating_base_res
    if _updating_base_res:
        return
    _updating_base_res = True
    try:
        matched_key = match_render_preset_key(
            self.base_res_x,
            self.base_res_y,
            self.base_pixel_aspect_x,
            self.base_pixel_aspect_y,
        )
        if self.base_res_preset != matched_key:
            self.base_res_preset = matched_key
    finally:
        _updating_base_res = False
    _refresh_base_ref_for_new_resolution(self, context)


def on_lock_screen_frame_update(self, context):
    if self.lock_screen_frame and not self.has_base_ref and context:
        cam_obj = get_active_camera(context)
        if cam_obj and cam_obj.type == 'CAMERA':
            capture_base_camera_params(context, self, cam_obj)
    tag_redraw_view3d(self, context)


def reset_layer_parameters(layer, layer_name="Frame_01"):
    """Initialize a layer with default Frame 01, Tap settings, and Combined Transform."""
    layer.name = layer_name
    layer.visible = True

    layer.group_pos_x_pct = 0.0
    layer.group_pos_y_pct = 0.0
    layer.group_scale_pct = 100.0

    layer.frames.clear()
    ensure_default_frame(layer)

    layer.tap_enabled = True
    layer.tap_color = (0.12, 0.11, 0.09, 1.0)
    layer.tap_hole_color = (1.0, 1.0, 1.0, 1.0)
    layer.tap_opacity_pct = 50.0
    layer.tap_scale_pct = 100.0
    layer.tap_spacing_pct = 30.0
    layer.tap_pos_x_pct = 0.0
    layer.tap_pos_y_pct = 44.0


def reset_all_internal_parameters(settings):
    """Reset internal parameters (layers, combined transform, frames, tap, and camera lock ref) to defaults while preserving Base Resolution."""
    settings.layers.clear()
    layer = settings.layers.add()
    reset_layer_parameters(layer, "Frame_01")
    settings.active_layer_index = 0
    settings.has_scene_frame_data = False

    # Overscan / Sensor Lock internal parameters
    settings.lock_screen_frame = True
    settings.has_base_ref = False
    settings.base_cam_name = ""
    settings.base_lens = 50.0
    settings.base_sensor_w = 36.0
    settings.base_sensor_h = 20.25
    settings.base_ortho_scale = 6.0
    settings.base_aspect = get_base_resolution_aspect(settings)
    settings.base_shift_x = 0.0
    settings.base_shift_y = 0.0


def _apply_top_saved_preset_if_no_scene_data(settings, context):
    """
    When scene has no custom frame data yet, load saved presets from disk if needed
    and apply the top-most preset (index 0) when enabling Custom Frame Gizmo.
    Always applies the preset's Base Resolution even if the lock toggle is currently ON.
    """
    if getattr(settings, "has_scene_frame_data", False):
        return False

    if len(settings.presets) == 0:
        load_presets_from_disk(settings, apply_active=False)

    if len(settings.presets) <= 0:
        return False

    top_preset = settings.presets[0]
    try:
        loaded = json.loads(top_preset.data_json)
    except Exception:
        return False

    prev_locked = bool(getattr(settings, "base_res_locked", False))
    settings.base_res_locked = False
    try:
        apply_preset_payload(settings, loaded)
    finally:
        settings.base_res_locked = prev_locked

    settings.active_preset_index = 0
    settings.new_preset_name = ""
    settings.has_scene_frame_data = True
    if context:
        _refresh_base_ref_for_new_resolution(settings, context)
    return True


def on_enabled_update(self, context):
    if self.enabled:
        _apply_top_saved_preset_if_no_scene_data(self, context)
        ensure_default_layer(self)
        # Capture current active camera base reference only if lock is active and not yet captured
        if self.lock_screen_frame and not self.has_base_ref and context:
            cam_obj = get_active_camera(context)
            if cam_obj and cam_obj.type == 'CAMERA':
                capture_base_camera_params(context, self, cam_obj)

    tag_redraw_view3d(self, context)



_syncing_layer_selection = False


def get_layer_enum_items(self, context):
    items = []
    for idx, layer in enumerate(self.layers):
        label = layer.name if layer.name else f"Frame_{idx + 1:02d}"
        items.append((str(idx), label, label, idx))
    if not items:
        items.append(("0", "Frame_01", "Frame_01", 0))
    return items


def _sync_active_layer_dropdown(settings):
    global _syncing_layer_selection
    if _syncing_layer_selection or settings is None or len(settings.layers) == 0:
        return
    idx = min(max(0, int(settings.active_layer_index)), len(settings.layers) - 1)
    if int(settings.active_layer_index) != idx:
        _syncing_layer_selection = True
        try:
            settings.active_layer_index = idx
        finally:
            _syncing_layer_selection = False
    val = str(idx)
    if getattr(settings, "active_layer_dropdown", None) != val:
        _syncing_layer_selection = True
        try:
            settings.active_layer_dropdown = val
        finally:
            _syncing_layer_selection = False


def on_active_layer_index_update(self, context):
    global _syncing_layer_selection
    if not _syncing_layer_selection and len(self.layers) > 0:
        idx = min(max(0, int(self.active_layer_index)), len(self.layers) - 1)
        val = str(idx)
        if getattr(self, "active_layer_dropdown", None) != val:
            _syncing_layer_selection = True
            try:
                self.active_layer_dropdown = val
            finally:
                _syncing_layer_selection = False
    tag_redraw_view3d(self, context)


def on_active_layer_dropdown_update(self, context):
    global _syncing_layer_selection
    if _syncing_layer_selection:
        return
    try:
        idx = int(self.active_layer_dropdown)
    except (ValueError, TypeError):
        idx = 0
    if 0 <= idx < len(self.layers) and self.active_layer_index != idx:
        _syncing_layer_selection = True
        try:
            self.active_layer_index = idx
        finally:
            _syncing_layer_selection = False
    tag_redraw_view3d(self, context)


class CCF_SceneSettings(PropertyGroup):
    enabled: BoolProperty(
        name="Enable Custom Frame Gizmo",
        description="Show or hide custom camera frames in Camera View",
        default=False,
        update=on_enabled_update,
    )
    has_scene_frame_data: BoolProperty(
        name="Has Scene Frame Data",
        description="True once custom frame data has been saved in the scene or loaded into the scene",
        default=False,
    )

    # Base Resolution (selectable from Output Properties -> Format -> Resolution Presets)
    base_res_locked: BoolProperty(
        name="Lock Base Resolution",
        description="Lock Base Resolution to prevent accidental changes",
        default=False,
    )
    base_res_preset: EnumProperty(
        name="Resolution Preset",
        description="Select base resolution from Blender Output Properties Format presets",
        items=get_render_preset_enum_items,
        update=on_base_res_preset_update,
    )
    base_res_x: IntProperty(
        name="Base Resolution X",
        description="Base horizontal resolution in pixels (100% reference without overscan)",
        min=4,
        max=65536,
        default=1920,
        subtype='PIXEL',
        update=on_base_res_value_update,
    )
    base_res_y: IntProperty(
        name="Base Resolution Y",
        description="Base vertical resolution in pixels (100% reference without overscan)",
        min=4,
        max=65536,
        default=1080,
        subtype='PIXEL',
        update=on_base_res_value_update,
    )
    base_pixel_aspect_x: FloatProperty(
        name="Base Pixel Aspect X",
        min=0.01,
        max=100.0,
        default=1.0,
        update=on_base_res_value_update,
    )
    base_pixel_aspect_y: FloatProperty(
        name="Base Pixel Aspect Y",
        min=0.01,
        max=100.0,
        default=1.0,
        update=on_base_res_value_update,
    )

    # Full Camera Frame Border (displayed below Base Resolution)
    show_camera_frame_border: BoolProperty(
        name="Show Camera Frame Border",
        description="Draw a colored border around the entire active camera frame in Camera View",
        default=False,
        update=tag_redraw_view3d,
    )
    camera_frame_border_color: FloatVectorProperty(
        name="Border Color",
        subtype='COLOR',
        size=4,
        min=0.0,
        max=1.0,
        default=(1.0, 0.8, 0.0, 1.0),
        update=tag_redraw_view3d,
    )
    camera_frame_border_width: FloatProperty(
        name="Border Line Width",
        min=0.5,
        max=20.0,
        soft_min=1.0,
        soft_max=10.0,
        default=2.0,
        subtype='PIXEL',
        update=tag_redraw_view3d,
    )

    # Custom Frame Layers (each layer holds frames, tap settings, and combined transform)
    layers: CollectionProperty(type=CCF_LayerItem)
    active_layer_index: IntProperty(
        name="Active Layer Index",
        default=0,
        update=on_active_layer_index_update,
    )
    active_layer_dropdown: EnumProperty(
        name="Selected Layer",
        description="Select active custom frame layer from dropdown",
        items=get_layer_enum_items,
        update=on_active_layer_dropdown_update,
    )

    # Collapsible UI foldout flags (with triangle icons)
    expand_frame_settings: BoolProperty(
        name="Frame Settings",
        default=False,
    )
    expand_tap_settings: BoolProperty(
        name="Tap Settings",
        default=False,
    )
    expand_lock_settings: BoolProperty(
        name="Overscan / Sensor Lock",
        default=False,
    )
    expand_preset_settings: BoolProperty(
        name="Presets & Storage",
        default=True,
    )

    # Camera overscan / sensor optical base reference
    lock_screen_frame: BoolProperty(
        name="Keep Fixed on Overscan / Sensor Change",
        description="Keep custom frame and pegbar tap invariant when changing Focal Length, Overscan (Sensor Size / Resolution), or Shift, while following Camera View pan & zoom",
        default=True,
        update=on_lock_screen_frame_update,
    )
    has_base_ref: BoolProperty(
        name="Has Base Reference",
        default=False,
    )
    base_cam_name: StringProperty(name="Base Camera Name", default="")
    base_lens: FloatProperty(name="Base Focal Length", default=50.0)
    base_sensor_w: FloatProperty(name="Base Sensor Width", default=36.0)
    base_sensor_h: FloatProperty(name="Base Sensor Height", default=20.25)
    base_ortho_scale: FloatProperty(name="Base Ortho Scale", default=6.0)
    base_aspect: FloatProperty(name="Base Aspect", default=16.0 / 9.0)
    base_shift_x: FloatProperty(name="Base Shift X", default=0.0)
    base_shift_y: FloatProperty(name="Base Shift Y", default=0.0)

    # Presets stored in scene + synced with persistent disk file
    presets: CollectionProperty(type=CCF_PresetItem)
    active_preset_index: IntProperty(name="Active Preset Index", default=0)
    new_preset_name: StringProperty(name="Preset Name", default="Frame Set 01")
    auto_load_on_startup: BoolProperty(
        name="Auto-Load Saved Preset on Startup",
        description="Automatically load presets and restore the active preset when Blender starts or opens a new file",
        default=True,
    )


# ---------------------------------------------------------------------------
# Serialization Helpers
# ---------------------------------------------------------------------------

def serialize_camera_frame_border(settings):
    return {
        "show_camera_frame_border": bool(settings.show_camera_frame_border),
        "camera_frame_border_color": [float(c) for c in settings.camera_frame_border_color],
        "camera_frame_border_width": float(settings.camera_frame_border_width),
    }


def deserialize_camera_frame_border(settings, border_dict):
    if not isinstance(border_dict, dict):
        return
    if "show_camera_frame_border" in border_dict:
        settings.show_camera_frame_border = bool(border_dict["show_camera_frame_border"])
    if "camera_frame_border_color" in border_dict and len(border_dict["camera_frame_border_color"]) >= 3:
        c = border_dict["camera_frame_border_color"]
        settings.camera_frame_border_color = (
            float(c[0]),
            float(c[1]),
            float(c[2]),
            float(c[3]) if len(c) > 3 else 1.0,
        )
    if "camera_frame_border_width" in border_dict:
        settings.camera_frame_border_width = float(border_dict["camera_frame_border_width"])


def serialize_base_res(settings):
    return {
        "base_res_x": int(settings.base_res_x),
        "base_res_y": int(settings.base_res_y),
        "base_pixel_aspect_x": float(settings.base_pixel_aspect_x),
        "base_pixel_aspect_y": float(settings.base_pixel_aspect_y),
    }


def deserialize_base_res(settings, res_dict):
    global _updating_base_res
    if not isinstance(res_dict, dict) or getattr(settings, "base_res_locked", False):
        return
    _updating_base_res = True
    try:
        if "base_res_x" in res_dict:
            settings.base_res_x = max(4, int(res_dict["base_res_x"]))
        if "base_res_y" in res_dict:
            settings.base_res_y = max(4, int(res_dict["base_res_y"]))
        if "base_pixel_aspect_x" in res_dict:
            settings.base_pixel_aspect_x = max(0.01, float(res_dict["base_pixel_aspect_x"]))
        if "base_pixel_aspect_y" in res_dict:
            settings.base_pixel_aspect_y = max(0.01, float(res_dict["base_pixel_aspect_y"]))
        settings.base_res_preset = match_render_preset_key(
            settings.base_res_x,
            settings.base_res_y,
            settings.base_pixel_aspect_x,
            settings.base_pixel_aspect_y,
        )
        settings.base_aspect = get_base_resolution_aspect(settings)
    finally:
        _updating_base_res = False


def serialize_group(layer):
    return {
        "group_pos_x_pct": float(layer.group_pos_x_pct),
        "group_pos_y_pct": float(layer.group_pos_y_pct),
        "group_scale_pct": float(layer.group_scale_pct),
    }


def deserialize_group(layer, grp_dict):
    if not isinstance(grp_dict, dict):
        return
    if "group_pos_x_pct" in grp_dict:
        layer.group_pos_x_pct = float(grp_dict["group_pos_x_pct"])
    if "group_pos_y_pct" in grp_dict:
        layer.group_pos_y_pct = float(grp_dict["group_pos_y_pct"])
    if "group_scale_pct" in grp_dict:
        layer.group_scale_pct = float(grp_dict["group_scale_pct"])


def serialize_tap(layer):
    return {
        "tap_enabled": bool(layer.tap_enabled),
        "tap_color": [float(c) for c in layer.tap_color],
        "tap_hole_color": [float(c) for c in layer.tap_hole_color],
        "tap_opacity_pct": float(layer.tap_opacity_pct),
        "tap_scale_pct": float(layer.tap_scale_pct),
        "tap_spacing_pct": float(layer.tap_spacing_pct),
        "tap_pos_x_pct": float(layer.tap_pos_x_pct),
        "tap_pos_y_pct": float(layer.tap_pos_y_pct),
    }


def deserialize_tap(layer, tap_dict):
    if not isinstance(tap_dict, dict):
        return
    if "tap_enabled" in tap_dict:
        layer.tap_enabled = bool(tap_dict["tap_enabled"])
    if "tap_color" in tap_dict and len(tap_dict["tap_color"]) >= 3:
        c = tap_dict["tap_color"]
        layer.tap_color = (float(c[0]), float(c[1]), float(c[2]), float(c[3]) if len(c) > 3 else 1.0)
    if "tap_hole_color" in tap_dict and len(tap_dict["tap_hole_color"]) >= 3:
        c = tap_dict["tap_hole_color"]
        layer.tap_hole_color = (float(c[0]), float(c[1]), float(c[2]), float(c[3]) if len(c) > 3 else 1.0)
    if "tap_opacity_pct" in tap_dict:
        layer.tap_opacity_pct = float(tap_dict["tap_opacity_pct"])
    if "tap_scale_pct" in tap_dict:
        layer.tap_scale_pct = float(tap_dict["tap_scale_pct"])
    if "tap_spacing_pct" in tap_dict:
        layer.tap_spacing_pct = float(tap_dict["tap_spacing_pct"])
    if "tap_pos_x_pct" in tap_dict:
        layer.tap_pos_x_pct = float(tap_dict["tap_pos_x_pct"])
    if "tap_pos_y_pct" in tap_dict:
        layer.tap_pos_y_pct = float(tap_dict["tap_pos_y_pct"])


def serialize_frames(layer):
    data = []
    for item in layer.frames:
        data.append({
            "name": item.name,
            "visible": bool(item.visible),
            "color": [float(c) for c in item.color],
            "line_width": float(item.line_width),
            "line_opacity_pct": float(item.line_opacity_pct),
            "width_pct": float(item.width_pct),
            "height_pct": float(item.height_pct),
            "pos_x_pct": float(item.pos_x_pct),
            "pos_y_pct": float(item.pos_y_pct),
            "show_center_cross": bool(item.show_center_cross),
            "show_frame_center": bool(item.show_frame_center),
            "show_thirds": bool(item.show_thirds),
            "show_diagonals": bool(item.show_diagonals),
        })
    return data


def deserialize_frames(layer, data_list):
    layer.frames.clear()
    for entry in data_list:
        item = layer.frames.add()
        item.name = str(entry.get("name", "Custom Frame"))
        item.visible = bool(entry.get("visible", True))
        col = entry.get("color", [1.0, 0.25, 0.25, 0.9])
        if len(col) == 4:
            item.color = tuple(float(c) for c in col)
        elif len(col) == 3:
            item.color = (float(col[0]), float(col[1]), float(col[2]), 0.9)
        item.line_width = float(entry.get("line_width", 2.0))
        item.line_opacity_pct = float(entry.get("line_opacity_pct", 50.0))
        item.width_pct = float(entry.get("width_pct", 90.0))
        item.height_pct = float(entry.get("height_pct", 90.0))
        item.pos_x_pct = float(entry.get("pos_x_pct", 0.0))
        item.pos_y_pct = float(entry.get("pos_y_pct", 0.0))
        item.show_center_cross = bool(entry.get("show_center_cross", True))
        item.show_frame_center = bool(entry.get("show_frame_center", False))
        item.show_thirds = bool(entry.get("show_thirds", False))
        item.show_diagonals = bool(entry.get("show_diagonals", False))
    layer.active_index = 0 if len(layer.frames) > 0 else -1


def serialize_layers(settings, include_group_transform=True):
    data = []
    for layer in settings.layers:
        entry = {
            "name": layer.name,
            "visible": bool(layer.visible),
            "frames": serialize_frames(layer),
            "tap": serialize_tap(layer),
        }
        if include_group_transform:
            entry["group"] = serialize_group(layer)
        data.append(entry)
    return data


def deserialize_layers(settings, layers_list, active_idx=0):
    settings.layers.clear()
    for idx, entry in enumerate(layers_list):
        if not isinstance(entry, dict):
            continue
        layer = settings.layers.add()
        reset_layer_parameters(layer, str(entry.get("name", f"Frame_{idx + 1:02d}")))
        layer.visible = bool(entry.get("visible", True))
        if "group" in entry:
            deserialize_group(layer, entry.get("group"))
        if "frames" in entry and isinstance(entry.get("frames"), list):
            deserialize_frames(layer, entry.get("frames", []))
        if "tap" in entry:
            deserialize_tap(layer, entry.get("tap"))
    if len(settings.layers) > 0:
        settings.active_layer_index = min(max(0, int(active_idx)), len(settings.layers) - 1)
    else:
        ensure_default_layer(settings)


def ensure_default_frame(layer):
    """Ensure at least the default Frame 01 exists inside a layer."""
    if len(layer.frames) == 0:
        item = layer.frames.add()
        item.name = "Frame 01"
        item.visible = True
        item.color = (1.0, 0.25, 0.25, 0.95)
        item.line_width = 2.0
        item.line_opacity_pct = 50.0
        item.width_pct = 90.0
        item.height_pct = 90.0
        item.pos_x_pct = 0.0
        item.pos_y_pct = 0.0
        item.show_center_cross = True
        item.show_frame_center = False
        item.show_thirds = False
        item.show_diagonals = False
        layer.active_index = 0


def ensure_default_layer(settings):
    """Ensure at least Layer 01 exists with its default Frame 01."""
    if len(settings.layers) == 0:
        layer = settings.layers.add()
        reset_layer_parameters(layer, "Frame_01")
        settings.active_layer_index = 0
    else:
        if not (0 <= settings.active_layer_index < len(settings.layers)):
            settings.active_layer_index = 0
        for layer in settings.layers:
            ensure_default_frame(layer)


# ---------------------------------------------------------------------------
# Operators
# ---------------------------------------------------------------------------

class CCF_OT_UseSceneResolution(Operator):
    bl_idname = "ccf.use_scene_resolution"
    bl_label = "Use Current Scene Resolution"
    bl_description = "Set Base Resolution from current Output Properties resolution"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        settings = getattr(context.scene, "ccf_settings", None)
        return settings is not None and not settings.base_res_locked

    def execute(self, context):
        global _updating_base_res
        scene = context.scene
        settings = scene.ccf_settings
        r = scene.render

        _updating_base_res = True
        try:
            settings.base_res_x = max(4, int(r.resolution_x))
            settings.base_res_y = max(4, int(r.resolution_y))
            settings.base_pixel_aspect_x = max(0.01, float(r.pixel_aspect_x))
            settings.base_pixel_aspect_y = max(0.01, float(r.pixel_aspect_y))
            settings.base_res_preset = match_render_preset_key(
                settings.base_res_x,
                settings.base_res_y,
                settings.base_pixel_aspect_x,
                settings.base_pixel_aspect_y,
            )
        finally:
            _updating_base_res = False

        _refresh_base_ref_for_new_resolution(settings, context)
        self.report({'INFO'}, "Base resolution updated from scene")
        return {'FINISHED'}


class CCF_OT_AddLayer(Operator):
    bl_idname = "ccf.add_layer"
    bl_label = "Add Layer"
    bl_description = "Add a new custom frame layer (with frame and pegbar tap)"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        settings = context.scene.ccf_settings
        if not settings.has_base_ref:
            cam_obj = get_active_camera(context)
            if cam_obj and cam_obj.type == 'CAMERA':
                capture_base_camera_params(context, settings, cam_obj)

        idx = len(settings.layers) + 1
        layer = settings.layers.add()
        reset_layer_parameters(layer, f"Frame_{idx:02d}")
        if not apply_selected_preset_to_layer(settings, layer):
            palette = [
                (1.0, 0.25, 0.25, 0.95),
                (0.2, 0.85, 1.0, 0.95),
                (0.3, 1.0, 0.45, 0.95),
                (1.0, 0.85, 0.2, 0.95),
            ]
            if len(layer.frames) > 0:
                layer.frames[0].color = palette[(idx - 1) % len(palette)]
        settings.active_layer_index = len(settings.layers) - 1
        tag_redraw_view3d(self, context)
        return {'FINISHED'}


class CCF_OT_RemoveLayer(Operator):
    bl_idname = "ccf.remove_layer"
    bl_label = "Remove Layer"
    bl_description = "Remove selected custom frame layer"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        settings = getattr(context.scene, "ccf_settings", None)
        return settings is not None and len(settings.layers) > 1

    def execute(self, context):
        settings = context.scene.ccf_settings
        idx = settings.active_layer_index
        if 0 <= idx < len(settings.layers):
            settings.layers.remove(idx)
            settings.active_layer_index = min(max(0, idx - 1), len(settings.layers) - 1)
        tag_redraw_view3d(self, context)
        return {'FINISHED'}


class CCF_OT_DuplicateLayer(Operator):
    bl_idname = "ccf.duplicate_layer"
    bl_label = "Duplicate Layer"
    bl_description = "Duplicate selected custom frame layer"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        settings = getattr(context.scene, "ccf_settings", None)
        return settings is not None and 0 <= settings.active_layer_index < len(settings.layers)

    def execute(self, context):
        settings = context.scene.ccf_settings
        src = settings.layers[settings.active_layer_index]
        dst = settings.layers.add()
        dst.name = f"{src.name} Copy"
        dst.visible = src.visible

        dst.group_pos_x_pct = src.group_pos_x_pct
        dst.group_pos_y_pct = src.group_pos_y_pct
        dst.group_scale_pct = src.group_scale_pct

        dst.frames.clear()
        for fsrc in src.frames:
            fdst = dst.frames.add()
            fdst.name = fsrc.name
            fdst.visible = fsrc.visible
            fdst.color = tuple(fsrc.color)
            fdst.line_width = fsrc.line_width
            fdst.line_opacity_pct = fsrc.line_opacity_pct
            fdst.width_pct = fsrc.width_pct
            fdst.height_pct = fsrc.height_pct
            fdst.pos_x_pct = fsrc.pos_x_pct
            fdst.pos_y_pct = fsrc.pos_y_pct
            fdst.show_center_cross = fsrc.show_center_cross
            fdst.show_thirds = fsrc.show_thirds
            fdst.show_diagonals = fsrc.show_diagonals
        dst.active_index = min(max(0, src.active_index), len(dst.frames) - 1) if len(dst.frames) > 0 else -1

        dst.tap_enabled = src.tap_enabled
        dst.tap_color = tuple(src.tap_color)
        dst.tap_hole_color = tuple(src.tap_hole_color)
        dst.tap_opacity_pct = src.tap_opacity_pct
        dst.tap_scale_pct = src.tap_scale_pct
        dst.tap_spacing_pct = src.tap_spacing_pct
        dst.tap_pos_x_pct = src.tap_pos_x_pct
        dst.tap_pos_y_pct = src.tap_pos_y_pct

        settings.active_layer_index = len(settings.layers) - 1
        tag_redraw_view3d(self, context)
        return {'FINISHED'}


class CCF_OT_MoveLayer(Operator):
    bl_idname = "ccf.move_layer"
    bl_label = "Move Layer"
    bl_description = "Move selected custom frame layer up or down"
    bl_options = {'REGISTER', 'UNDO'}

    direction: EnumProperty(
        items=[('UP', "Up", ""), ('DOWN', "Down", "")],
        default='UP',
    )

    @classmethod
    def poll(cls, context):
        settings = getattr(context.scene, "ccf_settings", None)
        return settings is not None and len(settings.layers) > 1

    def execute(self, context):
        settings = context.scene.ccf_settings
        idx = settings.active_layer_index
        if self.direction == 'UP' and idx > 0:
            settings.layers.move(idx, idx - 1)
            settings.active_layer_index = idx - 1
        elif self.direction == 'DOWN' and idx < len(settings.layers) - 1:
            settings.layers.move(idx, idx + 1)
            settings.active_layer_index = idx + 1
        tag_redraw_view3d(self, context)
        return {'FINISHED'}


class CCF_OT_ResetAllParameters(Operator):
    bl_idname = "ccf.reset_all_parameters"
    bl_label = "Reset All"
    bl_description = "Reset internal parameters (layers, custom frame adjustment, frames, tap settings, and camera lock reference) to defaults while keeping Base Resolution"
    bl_options = {'REGISTER', 'UNDO'}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=360)

    def draw(self, context):
        layout = self.layout
        col = layout.column(align=True)
        col.label(text="Reset All Parameters?", icon='ERROR')
        col.separator(factor=0.5)
        col.label(text="All layers, frames, tap settings, and camera lock will be reset to defaults.")
        col.label(text="Base Resolution will be preserved.")

    def execute(self, context):
        settings = context.scene.ccf_settings
        reset_all_internal_parameters(settings)
        tag_redraw_view3d(self, context)
        self.report({'INFO'}, "All internal parameters have been reset")
        return {'FINISHED'}


class CCF_OT_ResetGroupTransform(Operator):
    bl_idname = "ccf.reset_group_transform"
    bl_label = "Reset Custom Frame Adjustment"
    bl_description = "Reset selected custom frame position to (0%, 0%) and scale to 100%"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        settings = getattr(context.scene, "ccf_settings", None)
        return settings is not None and get_active_layer(settings) is not None

    def execute(self, context):
        layer = get_active_layer(context.scene.ccf_settings)
        if layer is not None:
            layer.group_pos_x_pct = 0.0
            layer.group_pos_y_pct = 0.0
            layer.group_scale_pct = 100.0
        tag_redraw_view3d(self, context)
        return {'FINISHED'}


class CCF_OT_AddFrame(Operator):
    bl_idname = "ccf.add_frame"
    bl_label = "Add Frame"
    bl_description = "Add a new custom camera frame"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        settings = context.scene.ccf_settings
        ensure_default_layer(settings)
        layer = get_active_layer(settings)
        if not settings.has_base_ref:
            cam_obj = get_active_camera(context)
            if cam_obj and cam_obj.type == 'CAMERA':
                capture_base_camera_params(context, settings, cam_obj)

        idx = len(layer.frames) + 1
        item = layer.frames.add()
        item.name = f"Frame {idx:02d}"
        palette = [
            (1.0, 0.25, 0.25, 0.95),
            (0.2, 0.85, 1.0, 0.95),
            (0.3, 1.0, 0.45, 0.95),
            (1.0, 0.85, 0.2, 0.95),
        ]
        item.color = palette[(idx - 1) % len(palette)]
        layer.active_index = len(layer.frames) - 1
        tag_redraw_view3d(self, context)
        return {'FINISHED'}


class CCF_OT_RemoveFrame(Operator):
    bl_idname = "ccf.remove_frame"
    bl_label = "Remove Frame"
    bl_description = "Remove selected custom camera frame"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        settings = getattr(context.scene, "ccf_settings", None)
        layer = get_active_layer(settings) if settings else None
        return layer is not None and len(layer.frames) > 0

    def execute(self, context):
        layer = get_active_layer(context.scene.ccf_settings)
        idx = layer.active_index
        if 0 <= idx < len(layer.frames):
            layer.frames.remove(idx)
            layer.active_index = min(max(0, idx - 1), len(layer.frames) - 1)
        tag_redraw_view3d(self, context)
        return {'FINISHED'}


class CCF_OT_DuplicateFrame(Operator):
    bl_idname = "ccf.duplicate_frame"
    bl_label = "Duplicate Frame"
    bl_description = "Duplicate selected custom camera frame"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        settings = getattr(context.scene, "ccf_settings", None)
        layer = get_active_layer(settings) if settings else None
        return layer is not None and 0 <= layer.active_index < len(layer.frames)

    def execute(self, context):
        layer = get_active_layer(context.scene.ccf_settings)
        src = layer.frames[layer.active_index]
        dst = layer.frames.add()
        dst.name = f"{src.name} Copy"
        dst.visible = src.visible
        dst.color = tuple(src.color)
        dst.line_width = src.line_width
        dst.line_opacity_pct = src.line_opacity_pct
        dst.width_pct = src.width_pct
        dst.height_pct = src.height_pct
        dst.pos_x_pct = src.pos_x_pct
        dst.pos_y_pct = src.pos_y_pct
        dst.show_center_cross = src.show_center_cross
        dst.show_thirds = src.show_thirds
        dst.show_diagonals = src.show_diagonals
        layer.active_index = len(layer.frames) - 1
        tag_redraw_view3d(self, context)
        return {'FINISHED'}


class CCF_OT_MoveFrame(Operator):
    bl_idname = "ccf.move_frame"
    bl_label = "Move Frame"
    bl_options = {'REGISTER', 'UNDO'}

    direction: EnumProperty(
        items=[('UP', "Up", ""), ('DOWN', "Down", "")],
        default='UP',
    )

    @classmethod
    def poll(cls, context):
        settings = getattr(context.scene, "ccf_settings", None)
        layer = get_active_layer(settings) if settings else None
        return layer is not None and len(layer.frames) > 1

    def execute(self, context):
        layer = get_active_layer(context.scene.ccf_settings)
        idx = layer.active_index
        if self.direction == 'UP' and idx > 0:
            layer.frames.move(idx, idx - 1)
            layer.active_index = idx - 1
        elif self.direction == 'DOWN' and idx < len(layer.frames) - 1:
            layer.frames.move(idx, idx + 1)
            layer.active_index = idx + 1
        tag_redraw_view3d(self, context)
        return {'FINISHED'}


class CCF_OT_ResetFrameTransform(Operator):
    bl_idname = "ccf.reset_frame_transform"
    bl_label = "Reset Frame Transform"
    bl_description = "Reset selected frame width/height to 90% and position to (0%, 0%)"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        settings = getattr(context.scene, "ccf_settings", None)
        layer = get_active_layer(settings) if settings else None
        return layer is not None and 0 <= layer.active_index < len(layer.frames)

    def execute(self, context):
        layer = get_active_layer(context.scene.ccf_settings)
        item = layer.frames[layer.active_index]
        item.width_pct = 90.0
        item.height_pct = 90.0
        item.pos_x_pct = 0.0
        item.pos_y_pct = 0.0
        tag_redraw_view3d(self, context)
        return {'FINISHED'}


class CCF_OT_ResetTapTransform(Operator):
    bl_idname = "ccf.reset_tap_transform"
    bl_label = "Reset Tap Transform"
    bl_description = "Reset animation pegbar tap scale, spacing, and position to defaults"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        settings = getattr(context.scene, "ccf_settings", None)
        return settings is not None and get_active_layer(settings) is not None

    def execute(self, context):
        layer = get_active_layer(context.scene.ccf_settings)
        if layer is not None:
            layer.tap_scale_pct = 100.0
            layer.tap_spacing_pct = 30.0
            layer.tap_pos_x_pct = 0.0
            layer.tap_pos_y_pct = 44.0
        tag_redraw_view3d(self, context)
        return {'FINISHED'}


class CCF_OT_CaptureScreenLock(Operator):
    bl_idname = "ccf.capture_screen_lock"
    bl_label = "Lock Current Camera Frame"
    bl_description = "Capture current camera overscan/sensor parameters so subsequent Overscan changes do not move or resize the custom frame"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        cam_obj = get_active_camera(context)
        if not cam_obj or cam_obj.type != 'CAMERA':
            self.report({'WARNING'}, "No active camera in scene")
            return {'CANCELLED'}

        settings = context.scene.ccf_settings
        capture_base_camera_params(context, settings, cam_obj)
        settings.lock_screen_frame = True
        tag_redraw_view3d(self, context)
        self.report({'INFO'}, "Camera base parameters locked")
        return {'FINISHED'}


class CCF_OT_SavePreset(Operator):
    bl_idname = "ccf.save_preset"
    bl_label = "Save Preset"
    bl_description = "Save current base resolution and all custom frame layers (frames, pegbar taps, transforms) as a preset (persists across restarts)"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        settings = context.scene.ccf_settings
        preset_name = settings.new_preset_name.strip() or f"Preset {len(settings.presets) + 1:02d}"
        payload = {
            "base_resolution": serialize_base_res(settings),
            "camera_frame_border": serialize_camera_frame_border(settings),
            "active_layer_index": int(settings.active_layer_index),
            "layers": serialize_layers(settings, include_group_transform=False),
        }
        data_str = json.dumps(payload, ensure_ascii=False)

        existing = None
        for idx, p in enumerate(settings.presets):
            if p.name == preset_name:
                existing = (idx, p)
                break

        if existing is not None:
            idx, p = existing
            p.data_json = data_str
            settings.active_preset_index = idx
        else:
            p = settings.presets.add()
            p.name = preset_name
            p.data_json = data_str
            settings.active_preset_index = len(settings.presets) - 1

        settings.has_scene_frame_data = True
        settings.new_preset_name = ""
        save_presets_to_disk(settings)
        tag_redraw_view3d(self, context)
        self.report({'INFO'}, "Preset saved (auto-loads on restart)")
        return {'FINISHED'}


class CCF_OT_LoadPreset(Operator):
    bl_idname = "ccf.load_preset"
    bl_label = "Load Preset"
    bl_description = "Load selected preset into the active Custom Frame Layer and apply its Base Resolution (keeping layer position and scale)"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        settings = getattr(context.scene, "ccf_settings", None)
        return (
            settings is not None
            and 0 <= settings.active_preset_index < len(settings.presets)
            and get_active_layer(settings) is not None
        )

    def execute(self, context):
        settings = context.scene.ccf_settings
        preset = settings.presets[settings.active_preset_index]
        try:
            loaded = json.loads(preset.data_json)
        except Exception as exc:
            self.report({'ERROR'}, f"Invalid preset data: {exc}")
            return {'CANCELLED'}

        apply_preset_to_active_layer(settings, loaded)
        settings.has_scene_frame_data = True
        _refresh_base_ref_for_new_resolution(settings, context)
        settings.new_preset_name = preset.name
        save_presets_to_disk(settings)
        tag_redraw_view3d(self, context)
        self.report({'INFO'}, "Preset loaded")
        return {'FINISHED'}


class CCF_OT_MovePreset(Operator):
    bl_idname = "ccf.move_preset"
    bl_label = "Move Preset"
    bl_description = "Move selected custom frame preset up or down"
    bl_options = {'REGISTER', 'UNDO'}

    direction: EnumProperty(
        items=[('UP', "Up", ""), ('DOWN', "Down", "")],
        default='UP',
    )

    @classmethod
    def poll(cls, context):
        settings = getattr(context.scene, "ccf_settings", None)
        return settings is not None and len(settings.presets) > 1

    def execute(self, context):
        settings = context.scene.ccf_settings
        idx = settings.active_preset_index
        if self.direction == 'UP' and idx > 0:
            settings.presets.move(idx, idx - 1)
            settings.active_preset_index = idx - 1
            save_presets_to_disk(settings)
            tag_redraw_view3d(self, context)
        elif self.direction == 'DOWN' and idx < len(settings.presets) - 1:
            settings.presets.move(idx, idx + 1)
            settings.active_preset_index = idx + 1
            save_presets_to_disk(settings)
            tag_redraw_view3d(self, context)
        return {'FINISHED'}


class CCF_OT_DeletePreset(Operator):
    bl_idname = "ccf.delete_preset"
    bl_label = "Delete Preset"
    bl_description = "Delete selected custom frame preset"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        settings = getattr(context.scene, "ccf_settings", None)
        return settings is not None and 0 <= settings.active_preset_index < len(settings.presets)

    def execute(self, context):
        settings = context.scene.ccf_settings
        idx = settings.active_preset_index
        settings.presets.remove(idx)
        settings.active_preset_index = min(max(0, idx - 1), len(settings.presets) - 1)
        save_presets_to_disk(settings)
        return {'FINISHED'}


class CCF_OT_ExportJSON(Operator):
    bl_idname = "ccf.export_json"
    bl_label = "Export JSON"
    bl_description = "Export base resolution and all custom frame layers (frames, pegbar taps, transforms) to an external JSON file"

    filepath: StringProperty(subtype='FILE_PATH', default="camera_custom_frames.json")
    filter_glob: StringProperty(default="*.json", options={'HIDDEN'})

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        settings = context.scene.ccf_settings
        payload = {
            "version": 6,
            "base_resolution": serialize_base_res(settings),
            "camera_frame_border": serialize_camera_frame_border(settings),
            "active_layer_index": int(settings.active_layer_index),
            "layers": serialize_layers(settings, include_group_transform=False),
        }
        path = self.filepath
        if not path.lower().endswith(".json"):
            path += ".json"
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
        except Exception as exc:
            self.report({'ERROR'}, f"Export failed: {exc}")
            return {'CANCELLED'}

        self.report({'INFO'}, "Custom frames exported")
        return {'FINISHED'}


class CCF_OT_ImportJSON(Operator):
    bl_idname = "ccf.import_json"
    bl_label = "Import JSON"
    bl_description = "Import base resolution and custom frame layers from an external JSON file"
    bl_options = {'REGISTER', 'UNDO'}

    filepath: StringProperty(subtype='FILE_PATH', default="camera_custom_frames.json")
    filter_glob: StringProperty(default="*.json", options={'HIDDEN'})

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        if not os.path.isfile(self.filepath):
            self.report({'ERROR'}, "File not found")
            return {'CANCELLED'}

        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                payload = json.load(f)
            if not isinstance(payload, (dict, list)):
                raise ValueError("Invalid JSON structure")
        except Exception as exc:
            self.report({'ERROR'}, f"Import failed: {exc}")
            return {'CANCELLED'}

        settings = context.scene.ccf_settings
        apply_preset_payload(settings, payload)
        _refresh_base_ref_for_new_resolution(settings, context)
        tag_redraw_view3d(self, context)
        self.report({'INFO'}, "Custom frames imported")
        return {'FINISHED'}


_IMAGE_FORMAT_EXTENSIONS = {
    'PNG': ".png",
    'TARGA': ".tga",
    'TIFF': ".tif",
    'OPEN_EXR': ".exr",
    'JPEG': ".jpg",
    'BMP': ".bmp",
}

_EXT_TO_IMAGE_FORMAT = {
    ".png": 'PNG',
    ".tga": 'TARGA',
    ".tif": 'TIFF',
    ".tiff": 'TIFF',
    ".exr": 'OPEN_EXR',
    ".jpg": 'JPEG',
    ".jpeg": 'JPEG',
    ".bmp": 'BMP',
}


def _on_render_image_format_update(self, context):
    ext = _IMAGE_FORMAT_EXTENSIONS.get(self.image_format, ".png")
    if self.filepath:
        base, cur_ext = os.path.splitext(self.filepath)
        if cur_ext.lower() != ext:
            self.filepath = base + ext


class CCF_OT_RenderCustomFrame(Operator):
    bl_idname = "ccf.render_custom_frame"
    bl_label = "Render Custom Frame"
    bl_description = "Render only the current visible custom frames and pegbar taps at the Output Properties resolution and save as an image"

    filepath: StringProperty(subtype='FILE_PATH', default="custom_frame.png")
    filter_glob: StringProperty(
        default="*.png;*.tga;*.tif;*.tiff;*.bmp;*.jpg;*.jpeg;*.exr",
        options={'HIDDEN'},
    )
    image_format: EnumProperty(
        name="Image Format",
        items=[
            ('PNG', "PNG (RGBA)", "Save as PNG with transparent alpha channel"),
            ('TARGA', "Targa (RGBA)", "Save as TGA with transparent alpha channel"),
            ('TIFF', "TIFF (RGBA)", "Save as TIFF with transparent alpha channel"),
            ('OPEN_EXR', "OpenEXR (RGBA)", "Save as OpenEXR with transparent alpha channel"),
            ('JPEG', "JPEG (RGB)", "Save as JPEG"),
            ('BMP', "BMP (RGB)", "Save as BMP"),
        ],
        default='PNG',
        update=_on_render_image_format_update,
    )

    def invoke(self, context, event):
        settings = context.scene.ccf_settings
        if not has_visible_custom_frame_elements(settings, ignore_line_opacity=True):
            self.report({'WARNING'}, "No visible custom frames or pegbar taps to render")
            return {'CANCELLED'}

        ext = _IMAGE_FORMAT_EXTENSIONS.get(self.image_format, ".png")
        blend_path = getattr(bpy.data, "filepath", "")
        if blend_path:
            base_dir = os.path.dirname(blend_path)
            base_name = os.path.splitext(os.path.basename(blend_path))[0] + "_custom_frame" + ext
            self.filepath = os.path.join(base_dir, base_name)
        else:
            self.filepath = "custom_frame" + ext

        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.prop(self, "image_format")

        r = context.scene.render
        pct = max(1, int(r.resolution_percentage)) / 100.0
        out_w = max(1, int(round(r.resolution_x * pct)))
        out_h = max(1, int(round(r.resolution_y * pct)))
        box = layout.box()
        box.label(text=f"{out_w} x {out_h} px", icon='OUTPUT')

    def execute(self, context):
        settings = context.scene.ccf_settings
        if not has_visible_custom_frame_elements(settings, ignore_line_opacity=True):
            self.report({'WARNING'}, "No visible custom frames or pegbar taps to render")
            return {'CANCELLED'}

        path = bpy.path.abspath(self.filepath)
        base, ext = os.path.splitext(path)
        ext_lower = ext.lower()

        if ext_lower in _EXT_TO_IMAGE_FORMAT:
            fmt = _EXT_TO_IMAGE_FORMAT[ext_lower]
        else:
            fmt = self.image_format
            path = path + _IMAGE_FORMAT_EXTENSIONS.get(fmt, ".png")

        try:
            out_dir = os.path.dirname(path)
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
            out_w, out_h = render_custom_frames_to_image(context, path, file_format=fmt)
        except Exception as exc:
            self.report({'ERROR'}, f"Render failed: {exc}")
            return {'CANCELLED'}

        self.report({'INFO'}, f"Custom frame image rendered ({out_w}x{out_h}): {path}")
        return {'FINISHED'}


# ---------------------------------------------------------------------------
# UILists & N-Panel
# ---------------------------------------------------------------------------

class CCF_UL_LayerList(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        if self.layout_type in {'DEFAULT', 'COMPACT'}:
            row = layout.row(align=True)
            row.prop(item, "visible", text="", icon='HIDE_OFF' if item.visible else 'HIDE_ON', emboss=False)
            row.prop(item, "name", text="", emboss=False)
        elif self.layout_type == 'GRID':
            layout.alignment = 'CENTER'
            layout.prop(item, "visible", text="", icon='HIDE_OFF' if item.visible else 'HIDE_ON')


class CCF_UL_FrameList(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        if self.layout_type in {'DEFAULT', 'COMPACT'}:
            row = layout.row(align=True)
            row.prop(item, "visible", text="", icon='HIDE_OFF' if item.visible else 'HIDE_ON', emboss=False)
            row.prop(item, "color", text="")
            row.prop(item, "name", text="", emboss=False)
        elif self.layout_type == 'GRID':
            layout.alignment = 'CENTER'
            layout.prop(item, "visible", text="", icon='HIDE_OFF' if item.visible else 'HIDE_ON')


class CCF_UL_PresetList(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        if self.layout_type in {'DEFAULT', 'COMPACT'}:
            layout.prop(item, "name", text="", emboss=False, icon='PRESET')


def _draw_prominent_frame(parent_layout, thickness=3):
    """Create a visually prominent thick-bordered container in Blender's UI layout."""
    outer = parent_layout.box()
    inner_box = outer
    for _ in range(max(1, thickness - 1)):
        inner_box = inner_box.box()
    return inner_box


class CCF_PT_MainPanel(Panel):
    bl_label = "Camera Custom Frame"
    bl_idname = "CCF_PT_main_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Custom Frame"

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        settings = scene.ccf_settings
        active_layer = get_active_layer(settings)

        # 1. Master Toggle (default OFF)
        row = layout.row(align=True)
        row.scale_y = 1.2
        row.prop(
            settings,
            "enabled",
            text="Enable Custom Frame Gizmo",
            icon='GIZMO' if settings.enabled else 'GHOST_DISABLED',
            toggle=True,
        )

        # 1.2 Base Resolution (below Enable Custom Frame Gizmo)
        rbox = layout.box()
        rheader = rbox.row(align=True)
        rheader.label(text="Base Resolution", icon='OUTPUT')
        rheader.operator("ccf.use_scene_resolution", text="", icon='IMPORT')
        rheader.prop(
            settings,
            "base_res_locked",
            text="",
            icon='LOCKED' if settings.base_res_locked else 'UNLOCKED',
            toggle=True,
        )

        rcol = rbox.column(align=True)
        rcol.enabled = not settings.base_res_locked
        rcol.use_property_split = True
        rcol.use_property_decorate = False
        rcol.prop(settings, "base_res_preset", text="Resolution Preset")
        rcol.prop(settings, "base_res_x", text="X")
        rcol.prop(settings, "base_res_y", text="Y")

        # 1.3 Camera Frame Border (below Base Resolution)
        cb_box = layout.box()
        cb_row = cb_box.row(align=True)
        cb_row.prop(settings, "show_camera_frame_border", text="Camera Frame Border", icon='SHADING_BBOX')
        if settings.show_camera_frame_border:
            cb_col = cb_box.column(align=True)
            cb_col.use_property_split = True
            cb_col.use_property_decorate = False
            cb_col.prop(settings, "camera_frame_border_color", text="Border Color")
            cb_col.prop(settings, "camera_frame_border_width", text="Border Line Width")

        # 1.4 Prominent Thick Frame: Custom Frame Layers -> Selected Custom Frame Adjustment
        layers_adj_outer = _draw_prominent_frame(layout, thickness=3)

        lybox = layers_adj_outer.box()
        lybox.label(text="Custom Frame Layers", icon='RENDERLAYERS')
        row = lybox.row()
        row.template_list(
            "CCF_UL_LayerList",
            "",
            settings,
            "layers",
            settings,
            "active_layer_index",
            rows=4,
        )

        col = row.column(align=True)
        col.operator("ccf.add_layer", icon='ADD', text="")
        col.operator("ccf.remove_layer", icon='REMOVE', text="")
        col.separator()
        col.operator("ccf.duplicate_layer", icon='DUPLICATE', text="")
        col.separator()
        op_lup = col.operator("ccf.move_layer", icon='TRIA_UP', text="")
        op_lup.direction = 'UP'
        op_ldn = col.operator("ccf.move_layer", icon='TRIA_DOWN', text="")
        op_ldn.direction = 'DOWN'

        if active_layer is not None:
            gbox = layers_adj_outer.box()
            gheader = gbox.column(align=True)
            gheader.label(text="Selected Custom Frame Adjustment", icon='ORIENTATION_VIEW')
            sub_hint = gheader.row()
            sub_hint.scale_y = 0.85
            sub_hint.label(text="[Fine-tune: SHIFT + Drag]")

            col = gbox.column(align=True)
            col.use_property_split = True
            col.use_property_decorate = False

            col.prop(active_layer, "group_pos_x_pct")
            col.prop(active_layer, "group_pos_y_pct")
            col.separator()
            col.prop(active_layer, "group_scale_pct")

            row = gbox.row()
            row.operator("ccf.reset_group_transform", icon='LOOP_BACK')

        layout.separator(factor=0.6)

        # 2.5 Prominent Thick Frame: Selected Custom Frame / Frame & Tap Detail Settings -> Presets & Storage
        detail_preset_outer = _draw_prominent_frame(layout, thickness=3)

        if active_layer is not None:
            detail_box = detail_preset_outer.box()
            detail_hdr = detail_box.column(align=True)
            detail_hdr.label(text="Selected Custom Frame", icon='FRAME_NEXT')
            detail_hdr.label(text="Frame & Tap Detail Settings")

            _sync_active_layer_dropdown(settings)
            sel_box = detail_box.box()
            sel_row = sel_box.row(align=True)
            sel_row.scale_y = 1.15
            sel_row.prop(
                active_layer,
                "visible",
                text="",
                icon='HIDE_OFF' if active_layer.visible else 'HIDE_ON',
                toggle=True,
            )
            sel_row.prop(settings, "active_layer_dropdown", text="")

            # 3. Collapsible "Frame Settings" (triangle disclosure)
            fbox = detail_preset_outer.box()
            header = fbox.row()
            header.prop(
                settings,
                "expand_frame_settings",
                text="Frame Settings",
                icon='TRIA_DOWN' if settings.expand_frame_settings else 'TRIA_RIGHT',
                emboss=False,
            )

            if settings.expand_frame_settings:
                row = fbox.row()
                row.template_list(
                    "CCF_UL_FrameList",
                    "",
                    active_layer,
                    "frames",
                    active_layer,
                    "active_index",
                    rows=4,
                )

                col = row.column(align=True)
                col.operator("ccf.add_frame", icon='ADD', text="")
                col.operator("ccf.remove_frame", icon='REMOVE', text="")
                col.separator()
                col.operator("ccf.duplicate_frame", icon='DUPLICATE', text="")
                col.separator()
                op_up = col.operator("ccf.move_frame", icon='TRIA_UP', text="")
                op_up.direction = 'UP'
                op_dn = col.operator("ccf.move_frame", icon='TRIA_DOWN', text="")
                op_dn.direction = 'DOWN'

                if 0 <= active_layer.active_index < len(active_layer.frames):
                    item = active_layer.frames[active_layer.active_index]

                    col = fbox.column(align=True)
                    col.use_property_split = True
                    col.use_property_decorate = False

                    col.prop(item, "name")
                    col.prop(item, "color")
                    col.prop(item, "line_width")
                    col.prop(item, "line_opacity_pct")

                    col.separator()
                    col.prop(item, "width_pct")
                    col.prop(item, "height_pct")

                    col.separator()
                    col.prop(item, "pos_x_pct")
                    col.prop(item, "pos_y_pct")

                    row = fbox.row()
                    row.operator("ccf.reset_frame_transform", icon='LOOP_BACK')

                    sub_gbox = fbox.box()
                    sub_gbox.label(text="Guides", icon='GRID')
                    grow = sub_gbox.column(align=True)
                    grow.prop(item, "show_center_cross")
                    grow.prop(item, "show_frame_center", text="Frame Center")
                    grow.prop(item, "show_thirds")
                    grow.prop(item, "show_diagonals")

            # 4. Collapsible "Tap Settings" (triangle disclosure)
            tbox = detail_preset_outer.box()
            header = tbox.row()
            header.prop(
                settings,
                "expand_tap_settings",
                text="Tap Settings",
                icon='TRIA_DOWN' if settings.expand_tap_settings else 'TRIA_RIGHT',
                emboss=False,
            )

            if settings.expand_tap_settings:
                row = tbox.row()
                row.prop(active_layer, "tap_enabled", icon='BOOKMARKS')

                if active_layer.tap_enabled:
                    col = tbox.column(align=True)
                    col.use_property_split = True
                    col.use_property_decorate = False

                    col.prop(active_layer, "tap_color")
                    col.prop(active_layer, "tap_hole_color")
                    col.prop(active_layer, "tap_opacity_pct")

                    col.separator()
                    col.prop(active_layer, "tap_scale_pct")
                    col.prop(active_layer, "tap_spacing_pct")

                    col.separator()
                    col.prop(active_layer, "tap_pos_x_pct")
                    col.prop(active_layer, "tap_pos_y_pct")

                    row = tbox.row()
                    row.operator("ccf.reset_tap_transform", icon='LOOP_BACK')

        # 5. Collapsible Overscan / Sensor optical lock box
        lbox = detail_preset_outer.box()
        header = lbox.row()
        header.prop(
            settings,
            "expand_lock_settings",
            text="Overscan / Sensor Lock",
            icon='TRIA_DOWN' if settings.expand_lock_settings else 'TRIA_RIGHT',
            emboss=False,
        )

        if settings.expand_lock_settings:
            lbox.prop(settings, "lock_screen_frame")

            row = lbox.row(align=True)
            btn_label = "Update Base to Current" if settings.has_base_ref else "Lock Current Camera Frame"
            row.operator("ccf.capture_screen_lock", text=btn_label, icon='CAMERA_DATA')

            sub = lbox.row()
            sub.scale_y = 0.85
            if settings.has_base_ref:
                sub.label(
                    text=f"Base Lock Active ({settings.base_res_x}x{settings.base_res_y} / Sensor {settings.base_sensor_w:.1f}mm)",
                    icon='CHECKMARK',
                )
            else:
                sub.label(text="Base Not Captured (Auto-captured on draw)", icon='INFO')

        # 6. Collapsible Presets & JSON Save/Load
        pbox = detail_preset_outer.box()
        header = pbox.row()
        header.prop(
            settings,
            "expand_preset_settings",
            text="Presets & Storage",
            icon='TRIA_DOWN' if settings.expand_preset_settings else 'TRIA_RIGHT',
            emboss=False,
        )

        if settings.expand_preset_settings:
            pbox.prop(settings, "auto_load_on_startup")

            row = pbox.row(align=True)
            row.prop(settings, "new_preset_name", text="")
            row.operator("ccf.save_preset", icon='ADD', text="Save Preset")

            if len(settings.presets) > 0:
                row = pbox.row()
                row.template_list(
                    "CCF_UL_PresetList",
                    "",
                    settings,
                    "presets",
                    settings,
                    "active_preset_index",
                    rows=3,
                )
                col = row.column(align=True)
                col.operator("ccf.load_preset", icon='IMPORT', text="")
                col.operator("ccf.delete_preset", icon='TRASH', text="")
                col.separator()
                op_pup = col.operator("ccf.move_preset", icon='TRIA_UP', text="")
                op_pup.direction = 'UP'
                op_pdn = col.operator("ccf.move_preset", icon='TRIA_DOWN', text="")
                op_pdn.direction = 'DOWN'

            row = pbox.row(align=True)
            row.operator("ccf.export_json", icon='EXPORT')
            row.operator("ccf.import_json", icon='IMPORT')

        # 6.5 Render Custom Frame at Output Properties Resolution
        render_box = layout.box()
        r_sub = render_box.row(align=True)
        r_sub.scale_y = 0.85
        pct = max(1, int(scene.render.resolution_percentage)) / 100.0
        out_w = max(1, int(round(scene.render.resolution_x * pct)))
        out_h = max(1, int(round(scene.render.resolution_y * pct)))
        res_label = bpy.app.translations.pgettext_iface("Output Resolution")
        r_sub.label(text=f"{res_label}: {out_w} x {out_h} px", icon='OUTPUT')

        r_btn = render_box.row(align=True)
        r_btn.scale_y = 1.2
        r_btn.operator("ccf.render_custom_frame", text="Render Custom Frame", icon='RENDER_STILL')

        # 7. Reset All Button (at the very bottom of the menu)
        layout.separator()
        row = layout.row(align=True)
        row.operator("ccf.reset_all_parameters", text="Reset All", icon='LOOP_BACK')


# ---------------------------------------------------------------------------
# Registration & Startup Auto-Load
# ---------------------------------------------------------------------------

def _ccf_draw_callback_px():
    """SpaceView3D draw_handler ('POST_PIXEL') renderer."""
    context = bpy.context
    space = context.space_data
    if not space or space.type != 'VIEW_3D':
        return

    rv3d = space.region_3d
    if not rv3d or rv3d.view_perspective != 'CAMERA':
        return

    scene = context.scene
    settings = getattr(scene, "ccf_settings", None)
    if not settings or not settings.enabled:
        return

    cam_obj = get_active_camera(context)
    if not cam_obj or cam_obj.type != 'CAMERA':
        return

    region = context.region
    if not region:
        return

    if settings.lock_screen_frame and not settings.has_base_ref:
        capture_base_camera_params(context, settings, cam_obj)

    if getattr(settings, "show_camera_frame_border", False):
        bounds = get_camera_2d_frame_bounds(context, region, rv3d, cam_obj)
        if bounds is not None:
            min_x, max_x, min_y, max_y = bounds
            border_verts = [
                (min_x, min_y), (max_x, min_y),
                (max_x, min_y), (max_x, max_y),
                (max_x, max_y), (min_x, max_y),
                (min_x, max_y), (min_x, min_y),
            ]
            bcol = settings.camera_frame_border_color
            if bcol[3] > 0.001:
                draw_polyline_2d(border_verts, tuple(bcol), settings.camera_frame_border_width, region)

    for layer in settings.layers:
        if not layer.visible:
            continue

        for item in layer.frames:
            if not item.visible:
                continue

            line_opacity = max(0.0, min(1.0, item.line_opacity_pct / 100.0))
            effective_alpha = item.color[3] * line_opacity
            if effective_alpha <= 0.001:
                continue

            rect = compute_frame_2d_rect(context, cam_obj, settings, layer, item)
            if rect is None:
                continue

            x0, y0, x1, y1 = rect
            border_verts, guide_verts = split_frame_line_vertices(x0, y0, x1, y1, item)
            draw_col = (item.color[0], item.color[1], item.color[2], effective_alpha)
            if border_verts:
                draw_polyline_2d(border_verts, draw_col, item.line_width, region)
            if guide_verts:
                guide_width = max(0.5, item.line_width * 0.5)
                draw_polyline_2d(guide_verts, draw_col, guide_width, region)

            if layer.name:
                font_id = 0
                blf.size(font_id, 16)
                blf.color(font_id, draw_col[0], draw_col[1], draw_col[2], draw_col[3])
                tw, th = blf.dimensions(font_id, layer.name)
                pad_x = 4.0
                pad_y = 4.0
                blf.position(font_id, x1 - tw - pad_x, y1 + pad_y, 0.0)
                blf.draw(font_id, layer.name)

        draw_animation_pegbar_tap(context, cam_obj, settings, layer, region)


_draw_handler_handle = None


def on_depsgraph_update(scene, depsgraph):
    """Ensure 3D Viewports redraw immediately when camera properties are edited directly."""
    if not depsgraph or not scene:
        return
    settings = getattr(scene, "ccf_settings", None)
    if not settings or not settings.enabled:
        return

    for update in depsgraph.updates:
        if isinstance(update.id, (bpy.types.Camera, bpy.types.Scene)):
            for wm in bpy.data.window_managers:
                for win in wm.windows:
                    if win.screen:
                        for area in win.screen.areas:
                            if area.type == 'VIEW_3D':
                                area.tag_redraw()
            break


def _sync_all_scenes_from_disk(apply_active=True):
    """Populate saved presets from disk into all scenes in the current Blender session."""
    global _updating_base_res
    if not hasattr(bpy.data, "scenes"):
        return
    scan_blender_render_presets()
    for scene in bpy.data.scenes:
        settings = getattr(scene, "ccf_settings", None)
        if settings is not None:
            has_existing = bool(getattr(settings, "has_scene_frame_data", False)) or (
                bool(getattr(bpy.data, "filepath", "")) and len(settings.layers) > 0
            )
            if has_existing:
                settings.has_scene_frame_data = True
            load_presets_from_disk(settings, apply_active=(apply_active and not has_existing))
            ensure_default_layer(settings)
            _updating_base_res = True
            try:
                settings.base_res_preset = match_render_preset_key(
                    settings.base_res_x,
                    settings.base_res_y,
                    settings.base_pixel_aspect_x,
                    settings.base_pixel_aspect_y,
                )
            finally:
                _updating_base_res = False
    for wm in bpy.data.window_managers:
        for win in wm.windows:
            if win.screen:
                for area in win.screen.areas:
                    if area.type == 'VIEW_3D':
                        area.tag_redraw()


@persistent
def on_load_post(dummy):
    """
    Preserve scene-saved custom frame parameters when opening an existing .blend file,
    while auto-loading the startup preset on brand-new / unsaved scenes.
    """
    is_saved_blend = bool(getattr(bpy.data, "filepath", ""))
    _sync_all_scenes_from_disk(apply_active=not is_saved_blend)


def _startup_timer_callback():
    """Deferred startup sync so restricted context during register() is bypassed safely."""
    is_saved_blend = bool(getattr(bpy.data, "filepath", ""))
    _sync_all_scenes_from_disk(apply_active=not is_saved_blend)
    return None


classes = (
    CCF_FrameItem,
    CCF_LayerItem,
    CCF_PresetItem,
    CCF_SceneSettings,
    CCF_OT_UseSceneResolution,
    CCF_OT_AddLayer,
    CCF_OT_RemoveLayer,
    CCF_OT_DuplicateLayer,
    CCF_OT_MoveLayer,
    CCF_OT_ResetAllParameters,
    CCF_OT_ResetGroupTransform,
    CCF_OT_AddFrame,
    CCF_OT_RemoveFrame,
    CCF_OT_DuplicateFrame,
    CCF_OT_MoveFrame,
    CCF_OT_ResetFrameTransform,
    CCF_OT_ResetTapTransform,
    CCF_OT_CaptureScreenLock,
    CCF_OT_SavePreset,
    CCF_OT_LoadPreset,
    CCF_OT_MovePreset,
    CCF_OT_DeletePreset,
    CCF_OT_ExportJSON,
    CCF_OT_ImportJSON,
    CCF_OT_RenderCustomFrame,
    CCF_UL_LayerList,
    CCF_UL_FrameList,
    CCF_UL_PresetList,
    CCF_PT_MainPanel,
)


def register():
    global _draw_handler_handle
    bpy.app.translations.register(__name__, translations_dict)
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.ccf_settings = PointerProperty(type=CCF_SceneSettings)
    if _draw_handler_handle is None:
        _draw_handler_handle = bpy.types.SpaceView3D.draw_handler_add(
            _ccf_draw_callback_px, (), 'WINDOW', 'POST_PIXEL'
        )
    if on_depsgraph_update not in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(on_depsgraph_update)
    if on_load_post not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(on_load_post)
    bpy.app.timers.register(_startup_timer_callback, first_interval=0.05)


def unregister():
    global _draw_handler_handle
    if bpy.app.timers.is_registered(_startup_timer_callback):
        bpy.app.timers.unregister(_startup_timer_callback)
    if on_load_post in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(on_load_post)
    if on_depsgraph_update in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(on_depsgraph_update)
    if _draw_handler_handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_draw_handler_handle, 'WINDOW')
        _draw_handler_handle = None
    if hasattr(bpy.types.Scene, "ccf_settings"):
        del bpy.types.Scene.ccf_settings
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    bpy.app.translations.unregister(__name__)


if __name__ == "__main__":
    register()
