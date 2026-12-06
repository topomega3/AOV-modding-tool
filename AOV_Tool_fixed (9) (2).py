#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AOV Tool - giao diện cho UnityPy_AOV
  * Mở assetbundle (file / thư mục), liệt kê asset, lọc theo loại / tên
  * Xuất / nhập Raw, xuất / nhập Texture (PNG), xuất Mesh (OBJ)
  * NHẬP MESH TỪ FBX (hoặc OBJ): giữ skin weight + bone nên thân nhân vật không bị hỏng
  * Xem trước mesh (khung dây), lưu + nén (none / lz4 / original / aov-fingerprint-1..3)

Chạy:  python AOV_Tool.py            (đặt cạnh thư mục UnityPy_AOV)
"""
import os
import sys
import threading
import traceback
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from tkinter.scrolledtext import ScrolledText

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import UnityPy_AOV  # noqa: E402
from UnityPy_AOV.export import MeshImporter as MI  # noqa: E402

try:  # animation workflow (ported from AOV UABE): AnimationPipeline.py, ReferenceGraph.py, FbxBinary.py
    import AnimationPipeline as AP  # noqa: E402
    AP_ERR = None
except Exception as _e:  # noqa
    AP = None
    AP_ERR = f"{type(_e).__name__}: {_e}"

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD  # type: ignore
    _BaseTk = TkinterDnD.Tk
    HAS_DND = True
except Exception:  # noqa
    _BaseTk = tk.Tk
    HAS_DND = False

try:
    import numpy as np
except Exception:  # noqa
    np = None

try:
    from PIL import Image, ImageTk
except Exception:  # noqa
    Image = ImageTk = None

# --------------------------------------------------------------------------- #
LANG = {
    "vi": {
        "title": "AOV Tool - UnityPy_AOV",
        "file": "Tệp", "open_file": "Mở file...", "open_dir": "Mở thư mục...", "save": "Lưu (nén)...",
        "exit": "Thoát", "lang": "Ngôn ngữ", "help": "Trợ giúp", "about": "Giới thiệu",
        "type": "Loại", "search": "Tìm tên", "all": "Tất cả",
        "c_name": "Tên", "c_id": "PathID", "c_type": "Loại", "c_file": "File",
        "exp_raw": "Xuất Raw", "imp_raw": "Nhập Raw", "exp_tex": "Xuất ảnh", "imp_tex": "Nhập ảnh",
        "exp_obj": "Xuất OBJ", "imp_mesh": "Nhập Mesh (FBX/OBJ)", "undo": "Hoàn tác mesh",
        "info": "Thông tin", "preview": "Xem trước", "pack": "Kiểu nén",
        "no_file": "Chưa mở file nào", "pick1": "Hãy chọn đúng 1 mục.", "pick_any": "Hãy chọn ít nhất 1 mục.",
        "done": "Hoàn tất", "error": "Lỗi", "loading": "Đang tải...", "saving": "Đang lưu...",
        "not_mesh": "Mục này không phải Mesh.", "not_tex": "Mục này không phải Texture2D.",
        "about_text": "Giao diện cho UnityPy_AOV.\nNhập Mesh bằng FBX giữ skin/bone để mod thân nhân vật.\n"
                      "Tham khảo: AOV UABE (AlanShown) - giao diện & cách đóng gói.",
        "saved": "Đã lưu", "nothing_changed": "Chưa có thay đổi nào để lưu.",
        "imp_title": "Nhập Mesh từ FBX / OBJ", "model_file": "File model", "browse": "Chọn...",
        "flip_x": "Đảo trục X + đảo mặt (khớp OBJ export của UnityPy)", "scale": "Scale",
        "auto_fit": "Tự scale theo chiều cao mesh gốc", "bake": "Áp transform node (FBX)",
        "auto_up": "Tự xoay Z-up về Y-up (FBX)", "skin_mode": "Skin", "recalc_n": "Tính lại normal",
        "recalc_t": "Tính lại tangent", "geoms": "Mesh trong file (chọn nhiều = gộp lại)",
        "m_auto": "Tự động", "m_fbx": "Dùng skin trong FBX", "m_transfer": "Chuyển skin từ mesh gốc (đỉnh gần nhất)",
        "m_rigid": "Rigid (1 bone)", "do_import": "Nhập", "cancel": "Huỷ", "report": "Kết quả nhập",
        "need_file": "Hãy chọn file FBX/OBJ.",
        "align_skel": "Tự căn chỉnh theo skeleton game (xoay/scale/dịch)",
    },
    "en": {
        "title": "AOV Tool - UnityPy_AOV",
        "file": "File", "open_file": "Open file...", "open_dir": "Open folder...", "save": "Save (pack)...",
        "exit": "Exit", "lang": "Language", "help": "Help", "about": "About",
        "type": "Type", "search": "Search", "all": "All",
        "c_name": "Name", "c_id": "PathID", "c_type": "Type", "c_file": "File",
        "exp_raw": "Export Raw", "imp_raw": "Import Raw", "exp_tex": "Export image", "imp_tex": "Import image",
        "exp_obj": "Export OBJ", "imp_mesh": "Import Mesh (FBX/OBJ)", "undo": "Undo mesh",
        "info": "Info", "preview": "Preview", "pack": "Pack",
        "no_file": "No file opened", "pick1": "Select exactly 1 item.", "pick_any": "Select at least 1 item.",
        "done": "Done", "error": "Error", "loading": "Loading...", "saving": "Saving...",
        "not_mesh": "This item is not a Mesh.", "not_tex": "This item is not a Texture2D.",
        "about_text": "GUI for UnityPy_AOV.\nFBX mesh import keeps skin/bones so character bodies work in game.\n"
                      "Reference: AOV UABE (AlanShown).",
        "saved": "Saved", "nothing_changed": "Nothing changed to save.",
        "imp_title": "Import Mesh from FBX / OBJ", "model_file": "Model file", "browse": "Browse...",
        "flip_x": "Flip X + flip faces (matches UnityPy OBJ export)", "scale": "Scale",
        "auto_fit": "Auto-scale to original height", "bake": "Apply node transform (FBX)",
        "auto_up": "Auto rotate Z-up to Y-up (FBX)", "skin_mode": "Skin", "recalc_n": "Recalculate normals",
        "recalc_t": "Recalculate tangents", "geoms": "Meshes in file (multi-select = merge)",
        "m_auto": "Auto", "m_fbx": "Use skin from FBX", "m_transfer": "Transfer skin from original (nearest vertex)",
        "m_rigid": "Rigid (1 bone)", "do_import": "Import", "cancel": "Cancel", "report": "Import result",
        "need_file": "Please choose an FBX/OBJ file.",
        "align_skel": "Auto-align to game skeleton (rotate/scale/move)",
    },
}

PACKERS = ["none", "lz4", "original", "aov-fingerprint-1", "aov-fingerprint-2", "aov-fingerprint-3"]

LANG["vi"].update({
    "exp_anim": "Xuất animation FBX", "imp_anim": "Nhập animation FBX",
    "anim_indexing": "Đang lập chỉ mục animation / skeleton (vài giây)...",
    "anim_exporting": "Đang xuất animation...", "anim_importing": "Đang nhập animation...",
    "not_anim": "Mục này không phải AnimationClip.",
    "anim_model_title": "Chọn model cho animation",
    "anim_model_pick": "Model (skeleton) mà clip này điều khiển - đã chọn sẵn model khớp nhất:",
    "anim_inc_model": "Xuất kèm model (mesh + skeleton + skin)",
    "anim_inc_att": "Xuất kèm vật gắn (vũ khí, cảnh nền...)",
    "anim_no_model": "Không tìm thấy model nào trong các file đã mở. Hãy mở cả THƯ MỤC chứa đủ các bundle (…_low, …_raw_h…).",
    "anim_exported": "Đã xuất animation",
    "anim_replaced": "Đã thay animation",
    "anim_replace_warn": "Clip đang chọn sẽ bị thay bằng animation trong FBX (chỉ các node trùng tên với model).\n"
                         "Các đường cong khác (IsActive, màu, intensity...) trong clip sẽ bị bỏ.\nHãy backup bundle gốc. Tiếp tục?",
    "need_ufbx": "Nhập animation cần thư viện ufbx.\nCài bằng:  pip install ufbx",
})
LANG["en"].update({
    "exp_anim": "Export animation FBX", "imp_anim": "Import animation FBX",
    "anim_indexing": "Indexing animation / skeleton (a few seconds)...",
    "anim_exporting": "Exporting animation...", "anim_importing": "Importing animation...",
    "not_anim": "This item is not an AnimationClip.",
    "anim_model_title": "Choose model for the animation",
    "anim_model_pick": "Model (skeleton) driven by this clip - best match preselected:",
    "anim_inc_model": "Include model (mesh + skeleton + skin)",
    "anim_inc_att": "Include attachments (weapons, scenery...)",
    "anim_no_model": "No model found in the opened files. Open the whole FOLDER containing all bundles (…_low, …_raw_h…).",
    "anim_exported": "Animation exported",
    "anim_replaced": "Animation replaced",
    "anim_replace_warn": "The selected clip will be replaced by the animation in the FBX (only nodes matching the model).\n"
                         "Other curves (IsActive, colour, intensity...) in the clip are dropped.\nBack up the original bundle. Continue?",
    "need_ufbx": "Animation import needs the ufbx library.\nInstall:  pip install ufbx",
})


# --------------------------------------------------------------------------- #
class MeshCanvas(tk.Canvas):
    """Xem trước khung dây bằng Canvas (kéo chuột: xoay, lăn chuột: zoom)."""

    def __init__(self, master, **kw):
        super().__init__(master, bg="#1e1e1e", highlightthickness=0, **kw)
        self.pts = None
        self.tris = None
        self.yaw, self.pitch, self.zoom = 0.6, -0.2, 1.0
        self._last = None
        self.bind("<ButtonPress-1>", lambda e: setattr(self, "_last", (e.x, e.y)))
        self.bind("<B1-Motion>", self._drag)
        self.bind("<MouseWheel>", self._wheel)
        self.bind("<Button-4>", lambda e: self._zoom(1.1))
        self.bind("<Button-5>", lambda e: self._zoom(1 / 1.1))
        self.bind("<Configure>", lambda e: self.redraw())

    def set_mesh(self, pts, tris):
        self.pts, self.tris = pts, tris
        if pts is not None and len(pts):
            c = (pts.min(0) + pts.max(0)) / 2
            self.pts = pts - c
            self.radius = float(np.abs(self.pts).max()) or 1.0
        self.redraw()

    def _drag(self, e):
        if self._last:
            self.yaw += (e.x - self._last[0]) * 0.01
            self.pitch += (e.y - self._last[1]) * 0.01
            self._last = (e.x, e.y)
            self.redraw()

    def _wheel(self, e):
        self._zoom(1.1 if e.delta > 0 else 1 / 1.1)

    def _zoom(self, f):
        self.zoom *= f
        self.redraw()

    def redraw(self):
        self.delete("all")
        if self.pts is None or np is None or not len(self.pts):
            return
        w, h = max(self.winfo_width(), 50), max(self.winfo_height(), 50)
        cy, sy, cp, sp = np.cos(self.yaw), np.sin(self.yaw), np.cos(self.pitch), np.sin(self.pitch)
        Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
        p = self.pts @ Ry.T @ Rx.T
        s = min(w, h) * 0.45 / self.radius * self.zoom
        x = p[:, 0] * s + w / 2
        y = -p[:, 1] * s + h / 2
        tris = self.tris
        if len(tris) > 5000:
            tris = tris[:: len(tris) // 5000 + 1]
        for a, b, c in tris:
            self.create_line(x[a], y[a], x[b], y[b], x[c], y[c], x[a], y[a], fill="#7fd1ff")


# --------------------------------------------------------------------------- #
class ImportMeshDialog(tk.Toplevel):
    def __init__(self, app, obj):
        super().__init__(app.root)
        self.app, self.obj, self.result = app, obj, None
        self.T = app.T
        self.title(self.T("imp_title"))
        self.transient(app.root)
        self.resizable(False, False)

        self.path = tk.StringVar()
        self.flip_x = tk.BooleanVar(value=True)
        self.scale = tk.StringVar(value="1.0")
        self.auto_fit = tk.BooleanVar(value=False)
        self.align = tk.BooleanVar(value=True)
        self.bake = tk.BooleanVar(value=True)
        self.auto_up = tk.BooleanVar(value=True)
        self.recalc_n = tk.BooleanVar(value=False)
        self.recalc_t = tk.BooleanVar(value=True)
        self.force_white = tk.BooleanVar(value=True)
        self.skin_label = tk.StringVar()
        self.meshes = []

        pad = dict(padx=8, pady=3)
        f = ttk.Frame(self)
        f.pack(fill="both", expand=True, padx=8, pady=8)
        ttk.Label(f, text=self.T("model_file")).grid(row=0, column=0, sticky="w", **pad)
        ttk.Entry(f, textvariable=self.path, width=52).grid(row=0, column=1, **pad)
        ttk.Button(f, text=self.T("browse"), command=self.browse).grid(row=0, column=2, **pad)

        ttk.Label(f, text=self.T("geoms")).grid(row=1, column=0, columnspan=3, sticky="w", **pad)
        self.lb = tk.Listbox(f, selectmode="extended", height=5, exportselection=False)
        self.lb.grid(row=2, column=0, columnspan=3, sticky="ew", **pad)

        ttk.Checkbutton(f, text=self.T("flip_x"), variable=self.flip_x).grid(row=3, column=0, columnspan=3, sticky="w", **pad)
        row = ttk.Frame(f)
        row.grid(row=4, column=0, columnspan=3, sticky="w", **pad)
        ttk.Label(row, text=self.T("scale")).pack(side="left")
        ttk.Entry(row, textvariable=self.scale, width=10).pack(side="left", padx=6)
        ttk.Checkbutton(row, text=self.T("auto_fit"), variable=self.auto_fit).pack(side="left", padx=6)
        ttk.Checkbutton(f, text=self.T("align_skel"), variable=self.align).grid(row=12, column=0, columnspan=3, sticky="w", **pad)
        ttk.Checkbutton(f, text=self.T("bake"), variable=self.bake).grid(row=5, column=0, columnspan=3, sticky="w", **pad)
        ttk.Checkbutton(f, text=self.T("auto_up"), variable=self.auto_up).grid(row=6, column=0, columnspan=3, sticky="w", **pad)

        self.skin_opts = [("auto", self.T("m_auto")), ("fbx", self.T("m_fbx")),
                          ("transfer", self.T("m_transfer")), ("rigid", self.T("m_rigid"))]
        row = ttk.Frame(f)
        row.grid(row=7, column=0, columnspan=3, sticky="w", **pad)
        ttk.Label(row, text=self.T("skin_mode")).pack(side="left")
        self.skin_cb = ttk.Combobox(row, state="readonly", width=44, textvariable=self.skin_label,
                                    values=[v for _, v in self.skin_opts])
        self.skin_cb.current(0)
        self.skin_cb.pack(side="left", padx=6)

        ttk.Checkbutton(f, text=self.T("recalc_n"), variable=self.recalc_n).grid(row=8, column=0, columnspan=3, sticky="w", **pad)
        ttk.Checkbutton(f, text=self.T("recalc_t"), variable=self.recalc_t).grid(row=9, column=0, columnspan=3, sticky="w", **pad)

        ttk.Checkbutton(f, text="Ép vertex color = trắng (1,1,1,1) - tránh mesh bị tối do màu đỉnh trong FBX",
                        variable=self.force_white).grid(row=10, column=0, columnspan=3, sticky="w", **pad)
        bt = ttk.Frame(f)
        bt.grid(row=11, column=0, columnspan=3, sticky="e", pady=8)
        ttk.Button(bt, text=self.T("do_import"), command=self.ok).pack(side="left", padx=4)
        ttk.Button(bt, text=self.T("cancel"), command=self.destroy).pack(side="left", padx=4)
        self.grab_set()

    def options(self):
        key = self.skin_opts[self.skin_cb.current()][0]
        try:
            sc = float(self.scale.get().replace(",", "."))
        except ValueError:
            sc = 1.0
        return MI.ImportOptions(
            flip_x=self.flip_x.get(), scale=sc, auto_fit=self.auto_fit.get(),
            bake_node_transform=self.bake.get(), auto_up_axis=self.auto_up.get(),
            skin_mode=key, recalc_normals=self.recalc_n.get(), recalc_tangents=self.recalc_t.get(),
            align_skeleton=self.align.get(), strict_skin=False)

    def browse(self):
        p = filedialog.askopenfilename(parent=self, filetypes=[("Model", "*.fbx *.obj"), ("FBX", "*.fbx"), ("OBJ", "*.obj")])
        if p:
            self.path.set(p)
            self.load_list()

    def load_list(self):
        try:
            self.meshes = MI.load_mesh_file(self.path.get(), self.options())
        except Exception as e:  # noqa
            traceback.print_exc()
            messagebox.showerror(self.T("error"), str(e), parent=self)
            self.meshes = []
        self.lb.delete(0, "end")
        for m in self.meshes:
            extra = f", {len(m.bone_names)} bone" if m.has_skin else ", không skin"
            self.lb.insert("end", f"{m.name}  ({len(m.positions)} đỉnh, {len(m.triangles)} tam giác{extra})")
        self.lb.select_set(0, "end")

    def ok(self):
        if not self.path.get():
            messagebox.showwarning(self.T("error"), self.T("need_file"), parent=self)
            return
        if not self.meshes:
            self.load_list()
        sel = list(self.lb.curselection()) or list(range(len(self.meshes)))
        if not self.meshes:
            return
        chosen = [self.meshes[i] for i in sel]
        # đọc lại file với option mới nhất (bake/up-axis có thể vừa đổi)
        try:
            all_m = MI.load_mesh_file(self.path.get(), self.options())
            chosen = [all_m[i] for i in sel if i < len(all_m)]
        except Exception:
            pass
        self.result = (MI.merge_meshes(chosen), self.options())
        self.destroy()


# --------------------------------------------------------------------------- #
class AnimModelDialog(tk.Toplevel):
    """Pick which model (skeleton) an AnimationClip drives."""

    def __init__(self, app, project, best, with_options):
        super().__init__(app.root)
        T = app.T
        self.title(T("anim_model_title"))
        self.result = None
        self.transient(app.root)
        self.models = list(project.models)
        ttk.Label(self, text=T("anim_model_pick")).pack(anchor="w", padx=10, pady=(10, 4))
        fr = ttk.Frame(self)
        fr.pack(fill="both", expand=True, padx=10)
        self.lb = tk.Listbox(fr, height=min(12, max(4, len(self.models))), width=80, exportselection=False)
        sb = ttk.Scrollbar(fr, orient="vertical", command=self.lb.yview)
        self.lb.configure(yscrollcommand=sb.set)
        self.lb.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        sel = 0
        for i, m in enumerate(self.models):
            is_best = best is not None and (m.file_index, m.transform_id) == (best.file_index, best.transform_id)
            self.lb.insert("end", m.label + ("   <- đề xuất" if is_best else ""))
            if is_best:
                sel = i
        if self.models:
            self.lb.selection_set(sel)
            self.lb.see(sel)
        self.inc_model = tk.BooleanVar(value=True)
        self.inc_att = tk.BooleanVar(value=True)
        if with_options:
            ttk.Checkbutton(self, text=T("anim_inc_model"), variable=self.inc_model).pack(anchor="w", padx=10, pady=(8, 0))
            ttk.Checkbutton(self, text=T("anim_inc_att"), variable=self.inc_att).pack(anchor="w", padx=10)
        bt = ttk.Frame(self)
        bt.pack(fill="x", padx=10, pady=10)
        ttk.Button(bt, text=T("cancel"), command=self.destroy).pack(side="right", padx=4)
        ttk.Button(bt, text="OK", command=self.ok).pack(side="right", padx=4)
        self.bind("<Escape>", lambda e: self.destroy())
        self.grab_set()

    def ok(self):
        cur = self.lb.curselection()
        if not cur:
            return
        self.result = (self.models[cur[0]], bool(self.inc_model.get()), bool(self.inc_att.get()))
        self.destroy()


# --------------------------------------------------------------------------- #
class App:
    def __init__(self):
        self.root = _BaseTk()
        self.lang = "vi"
        self.env = None
        self.rows = []          # list[ObjectReader]
        self.paths = []         # paths the user opened (for the animation project)
        self.anim_project = None  # AnimationProjectIndex, built lazily
        self.undo = {}          # (id(assets_file), path_id) -> raw bytes
        self.root.geometry("1100x640")
        self.status = tk.StringVar()
        self.type_var = tk.StringVar()
        self.search_var = tk.StringVar()
        self.pack_var = tk.StringVar(value="none")
        self.build_ui()
        self.set_status(self.T("no_file"))

    # ---- i18n
    def T(self, k):
        return LANG[self.lang].get(k, k)

    def set_lang(self, lang):
        self.lang = lang
        for w in self.root.winfo_children():
            w.destroy()
        self.build_ui()
        self.refresh_list()

    # ---- UI
    def build_ui(self):
        T = self.T
        self.root.title(T("title"))
        m = tk.Menu(self.root)
        fm = tk.Menu(m, tearoff=0)
        fm.add_command(label=T("open_file"), command=self.open_file)
        fm.add_command(label=T("open_dir"), command=self.open_dir)
        fm.add_command(label=T("save"), command=self.save)
        fm.add_separator()
        fm.add_command(label=T("exit"), command=self.root.destroy)
        m.add_cascade(label=T("file"), menu=fm)
        lm = tk.Menu(m, tearoff=0)
        lm.add_command(label="Tiếng Việt", command=lambda: self.set_lang("vi"))
        lm.add_command(label="English", command=lambda: self.set_lang("en"))
        m.add_cascade(label=T("lang"), menu=lm)
        hm = tk.Menu(m, tearoff=0)
        hm.add_command(label=T("about"), command=lambda: messagebox.showinfo(T("about"), T("about_text")))
        m.add_cascade(label=T("help"), menu=hm)
        self.root.config(menu=m)

        top = ttk.Frame(self.root)
        top.pack(fill="x", padx=8, pady=(8, 2))
        ttk.Label(top, text=T("type")).pack(side="left")
        self.type_cb = ttk.Combobox(top, state="readonly", width=18, textvariable=self.type_var)
        self.type_cb.pack(side="left", padx=6)
        self.type_cb.configure(values=[T("all")] + sorted({o.type.name for o in self.rows}))
        self.type_cb.current(0)
        self.type_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_list())
        ttk.Label(top, text=T("search")).pack(side="left", padx=(12, 0))
        ent = ttk.Entry(top, textvariable=self.search_var, width=30)
        ent.pack(side="left", padx=6)
        self.search_var.trace_add("write", lambda *_: self.refresh_list())
        ttk.Label(top, text=T("pack")).pack(side="right")
        ttk.Combobox(top, state="readonly", width=18, values=PACKERS, textvariable=self.pack_var).pack(side="right", padx=6)

        pw = ttk.PanedWindow(self.root, orient="horizontal")
        pw.pack(fill="both", expand=True, padx=8, pady=4)
        left = ttk.Frame(pw)
        pw.add(left, weight=3)
        cols = ("name", "id", "type", "file")
        self.tree = ttk.Treeview(left, columns=cols, show="headings", selectmode="extended")
        for c, w in zip(cols, (240, 130, 110, 160)):
            self.tree.heading(c, text=T("c_" + {"name": "name", "id": "id", "type": "type", "file": "file"}[c]))
            self.tree.column(c, width=w, anchor="w")
        sb = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.on_select())

        self.nb = ttk.Notebook(pw)
        pw.add(self.nb, weight=2)
        self.info = ScrolledText(self.nb, wrap="word", width=40)
        self.nb.add(self.info, text=T("info"))
        pv = ttk.Frame(self.nb)
        self.nb.add(pv, text=T("preview"))
        self.canvas = MeshCanvas(pv)
        self.canvas.pack(fill="both", expand=True)
        self.img_label = tk.Label(pv)
        self._img_ref = None

        bar = ttk.Frame(self.root)
        bar.pack(fill="x", padx=8, pady=4)
        for key, cmd in (("exp_raw", self.export_raw), ("imp_raw", self.import_raw),
                         ("exp_tex", self.export_tex), ("imp_tex", self.import_tex),
                         ("exp_obj", self.export_obj), ("imp_mesh", self.import_mesh),
                         ("undo", self.undo_mesh)):
            ttk.Button(bar, text=T(key), command=cmd).pack(side="left", padx=3)
        ttk.Button(bar, text="Sửa Material", command=self.edit_material).pack(side="left", padx=3)
        ttk.Button(bar, text="Material: chọn nguồn", command=self.mat_pick_src).pack(side="left", padx=3)
        ttk.Button(bar, text="Material: dán thông số", command=self.mat_paste_props).pack(side="left", padx=3)
        ttk.Button(bar, text=T("exp_anim"), command=self.export_anim).pack(side="left", padx=3)
        ttk.Button(bar, text=T("imp_anim"), command=self.import_anim).pack(side="left", padx=3)
        ttk.Button(bar, text=T("save"), command=self.save).pack(side="right", padx=3)
        ttk.Label(self.root, textvariable=self.status, relief="sunken", anchor="w").pack(fill="x", side="bottom")

        if HAS_DND:
            try:
                self.root.drop_target_register(DND_FILES)
                self.root.dnd_bind("<<Drop>>", self.on_drop)
            except Exception:  # noqa
                pass

    def set_status(self, s):
        self.status.set(s)
        self.root.update_idletasks()

    # ---- load
    def on_drop(self, event):
        paths = self.root.tk.splitlist(event.data)
        if paths:
            self.load_paths(list(paths))

    def open_file(self):
        ps = filedialog.askopenfilenames(title=self.T("open_file"))
        if ps:
            self.load_paths(list(ps))

    def open_dir(self):
        d = filedialog.askdirectory(title=self.T("open_dir"))
        if d:
            self.load_paths([d])

    def load_paths(self, paths):
        self.set_status(self.T("loading"))
        self.paths = [str(p) for p in paths]
        self.anim_project = None
        self.root.config(cursor="watch")
        self.root.update()
        try:
            self.env = UnityPy_AOV.load(*paths)
            self.rows = list(self.env.objects)
            self.undo.clear()
            types = sorted({o.type.name for o in self.rows})
            self.type_cb.configure(values=[self.T("all")] + types)
            self.type_cb.current(0)
            self.refresh_list()
            self.set_status(f"{len(self.rows)} asset - " + ", ".join(os.path.basename(p) for p in paths))
        except Exception as e:  # noqa
            traceback.print_exc()
            messagebox.showerror(self.T("error"), f"{e}")
            self.set_status(self.T("no_file"))
        finally:
            self.root.config(cursor="")

    def obj_name(self, o):
        try:
            return o.peek_name() or ""
        except Exception:  # noqa
            return ""

    def refresh_list(self):
        if not hasattr(self, "tree"):
            return
        self.tree.delete(*self.tree.get_children())
        want = self.type_var.get()
        q = self.search_var.get().lower().strip()
        self.visible = []
        for i, o in enumerate(self.rows):
            t = o.type.name
            if want and want != self.T("all") and t != want:
                continue
            n = self.obj_name(o)
            if q and q not in n.lower() and q not in str(o.path_id):
                continue
            self.tree.insert("", "end", iid=str(i), values=(n, o.path_id, t, getattr(o.assets_file, "name", "")))

    def selected(self):
        return [self.rows[int(i)] for i in self.tree.selection()]

    def one(self):
        s = self.selected()
        if len(s) != 1:
            messagebox.showinfo(self.T("info"), self.T("pick1"))
            return None
        return s[0]

    def _stream_preview(self, o, t, tree, lines):
        """Giải mã ảnh thẳng từ typetree (không phụ thuộc class Texture2D): ưu tiên pixel nằm trong asset,
        nếu không có thì đọc từ file .resS trong bundle theo tên file."""
        try:
            import os
            from types import SimpleNamespace
            from UnityPy_AOV.export import Texture2DConverter as TC
            from UnityPy_AOV.enums import TextureFormat
            data = bytes(tree.get("image data", b"") or b"")
            if not data:
                sd = tree.get("m_StreamData") or {}
                path = sd.get("path") or ""
                off, size = int(sd.get("offset", 0)), int(sd.get("size", 0))
                if not path or not size:
                    lines.append("(texture không có pixel trong asset và không có stream)")
                    return None
                base = os.path.basename(path)
                parent = o.assets_file.parent
                keys = list(getattr(parent, "files", {}).keys())
                reader = None
                for k in keys:
                    if k == path or os.path.basename(k) == base or k.endswith(base):
                        reader = parent.files[k]
                        break
                lines.append(f"Tìm .resS '{base}': " + ("thấy" if reader is not None else "KHÔNG thấy") +
                             f" | file trong bundle: {keys[:8]}")
                if reader is None:
                    return None
                reader = getattr(reader, "reader", reader)
                reader.Position = off
                data = bytes(reader.read_bytes(size))
                if len(data) != size:
                    lines.append(f"(đọc .resS thiếu: {len(data)}/{size} byte)")
                    return None
            shim = SimpleNamespace(
                image_data=data, m_Width=int(tree["m_Width"]), m_Height=int(tree["m_Height"]),
                m_TextureFormat=TextureFormat(int(tree["m_TextureFormat"])),
                version=o.version, platform=getattr(o.assets_file, "platform", None))
            return TC.get_image_from_texture2d(shim)
        except Exception as e:  # noqa
            traceback.print_exc()
            lines.append(f"(giải mã preview lỗi: {e})")
            return None

    def _material_dump(self, o):
        """Liệt kê shader + texture slot + màu + float của Material để so sánh bản gốc với bản mod."""
        out = []
        try:
            tree = o.read_typetree()
            def pairs(x):
                if isinstance(x, dict):
                    return list(x.items())
                return [(a[0], a[1]) for a in (x or [])]
            def pname(ptr):
                try:
                    pid, fid = int(ptr.get("m_PathID", 0)), int(ptr.get("m_FileID", 0))
                    if pid == 0:
                        return "(trống)"
                    if fid == 0 and pid in o.assets_file.objects:
                        t_obj = o.assets_file.objects[pid]
                        nm = self.obj_name(t_obj)
                        if not nm and t_obj.type.name == "Shader":
                            try:
                                st = t_obj.read_typetree()
                                nm = (st.get("m_ParsedForm") or {}).get("m_Name") or st.get("m_Name") or ""
                            except Exception:  # noqa
                                nm = ""
                        return f"{nm or '(không tên)'} [{t_obj.type.name}, pid {pid}]"
                    ext = ""
                    try:
                        ext = o.assets_file.externals[fid - 1].path.split("/")[-1]
                    except Exception:  # noqa
                        pass
                    return f"[file {fid}{' = ' + ext if ext else ''}, pid {pid}]"
                except Exception:  # noqa
                    return "?"
            sh = tree.get("m_Shader") or {}
            out.append(f"Shader: {pname(sh)}")
            if tree.get("m_ShaderKeywords"):
                out.append(f"Keywords: {tree['m_ShaderKeywords']}")
            sp = tree.get("m_SavedProperties") or {}
            out.append("-- Textures")
            for k, v in pairs(sp.get("m_TexEnvs")):
                out.append(f"  {k}: {pname(v.get('m_Texture') or {})}  scale={v.get('m_Scale')} offset={v.get('m_Offset')}")
            out.append("-- Floats")
            for k, v in pairs(sp.get("m_Floats")):
                out.append(f"  {k} = {v}")
            out.append("-- Colors")
            for k, v in pairs(sp.get("m_Colors")):
                try:
                    out.append(f"  {k} = ({v['r']:.3f}, {v['g']:.3f}, {v['b']:.3f}, {v['a']:.3f})")
                except Exception:  # noqa
                    out.append(f"  {k} = {v}")
        except Exception as e:  # noqa
            traceback.print_exc()
            out.append(f"(đọc Material lỗi: {e})")
        return out

    # ---- select / preview
    def on_select(self):
        s = self.selected()
        if len(s) != 1:
            return
        o = s[0]
        self.info.delete("1.0", "end")
        lines = [f"{self.T('c_name')}: {self.obj_name(o)}", f"PathID: {o.path_id}", f"{self.T('c_type')}: {o.type.name}",
                 f"Unity: {'.'.join(str(x) for x in o.version)}", f"Size: {o.byte_size}"]
        self.canvas.pack_forget()
        self.img_label.pack_forget()
        try:
            if o.type.name == "Mesh":
                self.canvas.pack(fill="both", expand=True)
                m = o.read()
                pts = np.array(m.m_Vertices, dtype=np.float64).reshape(-1, 3 if len(m.m_Vertices) == m.m_VertexCount * 3 else 4)[:, :3]
                pts[:, 0] *= -1
                tris = np.array(m.m_Indices, dtype=np.int64).reshape(-1, 3)
                self.canvas.set_mesh(pts, tris)
                lines += [f"Vertices: {m.m_VertexCount}", f"Triangles: {len(tris)}",
                          f"Submeshes: {len(m.m_SubMeshes)}", f"Bones (bindpose): {len(m.m_BindPose)}",
                          f"Skin: {'có' if m.m_Skin else 'không'}"]
                try:
                    ch = o.read_typetree()["m_VertexData"]["m_Channels"]
                    nm = ["Pos", "Normal", "Tangent", "Color", "UV0", "UV1", "UV2", "UV3", "UV4", "UV5", "UV6", "UV7", "BoneWeight", "BoneIndex"]
                    has_ch = [f"{nm[i] if i < len(nm) else i}:{c['dimension']}" for i, c in enumerate(ch) if c["dimension"] > 0]
                    lines.append("Kênh vertex: " + ", ".join(has_ch))
                except Exception as ce:  # noqa
                    lines.append(f"(không đọc được kênh vertex: {ce})")
            elif o.type.name == "Texture2D":
                t = o.read()
                if type(t).__name__ != "Texture2D":
                    lines.append(f"(cảnh báo: class Texture2D parse lỗi, đang dùng typetree: {type(t).__name__})")
                tree = None
                try:
                    tree = o.read_typetree()
                except Exception:  # noqa
                    pass
                sd = getattr(t, "m_StreamData", None)
                if tree is not None:
                    sdt = tree.get("m_StreamData") or {}
                    try:
                        inline = len(bytes(tree.get("image data", b"")))
                    except Exception:  # noqa
                        inline = -1
                    lines += [f"{t.m_Width}x{t.m_Height}", f"Format: {t.m_TextureFormat}",
                              f"Mips: {tree.get('m_MipCount', '?')}",
                              f"CompleteImageSize: {tree.get('m_CompleteImageSize', '?')}",
                              f"Inline pixel bytes: {inline}",
                              f"Stream: offset={sdt.get('offset', '?')} size={sdt.get('size', '?')} path='{sdt.get('path', '')}'"]
                else:
                    lines += [f"{t.m_Width}x{t.m_Height}", f"Format: {t.m_TextureFormat}",
                              f"Mips: {getattr(t, 'm_MipCount', '?')}",
                              f"Stream: {sd.path if sd is not None and sd.path else '(trong asset)'}"]
                if ImageTk is not None:
                    im = t.image
                    if (im is None or im.size[0] == 0 or im.size[1] == 0) and tree is not None:
                        im = self._stream_preview(o, t, tree, lines)
                    if im is None or im.size[0] == 0 or im.size[1] == 0:
                        lines.append("(không có ảnh để xem trước, xem các dòng ghi chú ở trên)")
                    else:
                        im = im.copy()
                        im.thumbnail((520, 520))
                        self._img_ref = ImageTk.PhotoImage(im)
                        self.img_label.configure(image=self._img_ref)
                        self.img_label.pack(fill="both", expand=True)
            elif o.type.name == "Material":
                lines += self._material_dump(o)
            elif o.type.name == "TextAsset":
                t = o.read()
                lines += ["", str(t.text)[:4000] if hasattr(t, "text") else ""]
        except Exception as e:  # noqa
            lines.append(f"(preview lỗi: {e})")
        self.info.insert("end", "\n".join(lines))

    # ---- export / import raw
    def export_raw(self):
        s = self.selected()
        if not s:
            return messagebox.showinfo(self.T("info"), self.T("pick_any"))
        d = filedialog.askdirectory()
        if not d:
            return
        for o in s:
            with open(os.path.join(d, f"{self.obj_name(o) or o.type.name}_{o.path_id}.dat"), "wb") as f:
                f.write(o.get_raw_data())
        messagebox.showinfo(self.T("done"), f"{len(s)} file → {d}")

    def import_raw(self):
        o = self.one()
        if not o:
            return
        p = filedialog.askopenfilename(filetypes=[("dat", "*.dat"), ("*", "*.*")])
        if not p:
            return
        self.remember(o)
        with open(p, "rb") as f:
            o.set_raw_data(f.read())
        messagebox.showinfo(self.T("done"), self.T("done"))

    # ---- texture
    def export_tex(self):
        s = [o for o in self.selected() if o.type.name == "Texture2D"]
        if not s:
            return messagebox.showinfo(self.T("info"), self.T("not_tex"))
        d = filedialog.askdirectory()
        if not d:
            return
        for o in s:
            t = o.read()
            t.image.save(os.path.join(d, f"{t.name or o.path_id}.png"))
        messagebox.showinfo(self.T("done"), f"{len(s)} → {d}")

    def import_tex(self):
        o = self.one()
        if not o:
            return
        if o.type.name != "Texture2D":
            return messagebox.showinfo(self.T("info"), self.T("not_tex"))
        p = filedialog.askopenfilename(filetypes=[("PNG", "*.png"), ("Image", "*.png *.jpg *.jpeg *.tga *.bmp")])
        if not p:
            return
        try:
            from UnityPy_AOV.export.Texture2DConverter import image_to_texture2d
            from UnityPy_AOV.enums import TextureFormat
            self.remember(o)
            # Ghi bằng typetree thay vì t.save(): typetree luôn ghi ĐỦ mọi trường
            # (đặc biệt m_StreamData), tránh object bị cụt 4 byte làm crash game.
            tree = o.read_typetree()
            w, h = int(tree["m_Width"]), int(tree["m_Height"])
            fmt = TextureFormat(int(tree["m_TextureFormat"]))
            img = Image.open(p)
            img.load()
            if img.size != (w, h):                      # luôn khớp kích thước texture gốc
                img = img.resize((w, h), Image.LANCZOS)
            enc, new_fmt = image_to_texture2d(img, fmt, flip=True)
            tree["m_TextureFormat"] = int(new_fmt)
            tree["m_MipCount"] = 1
            tree["m_CompleteImageSize"] = len(enc)
            tree["image data"] = bytes(enc)
            if "m_StreamingMipmaps" in tree:
                tree["m_StreamingMipmaps"] = False
            if "m_StreamData" in tree:                  # dữ liệu nằm trong asset, không stream
                tree["m_StreamData"] = {**tree["m_StreamData"], "offset": 0, "size": 0, "path": ""}
            o.save_typetree(tree)
            # kiểm tra đọc lại; nếu hỏng thì khôi phục ngay, không để file lỗi lọt vào bundle
            try:
                chk = o.read_typetree()
                assert len(bytes(chk["image data"])) == int(chk["m_CompleteImageSize"]) == len(enc)
                _ = o.read().image
            except Exception as ce:  # noqa
                o.set_raw_data(self.undo[(id(o.assets_file), o.path_id)])
                raise RuntimeError(f"Kiểm tra sau khi nhập thất bại, đã khôi phục texture gốc: {ce}")
            self.on_select()
            messagebox.showinfo(self.T("done"), f"{self.T('done')}  ({w}x{h}, {fmt.name}, {len(enc)} byte)")
        except Exception as e:  # noqa
            traceback.print_exc()
            messagebox.showerror(self.T("error"), str(e))

    # ---- mesh
    def export_obj(self):
        s = [o for o in self.selected() if o.type.name == "Mesh"]
        if not s:
            return messagebox.showinfo(self.T("info"), self.T("not_mesh"))
        d = filedialog.askdirectory()
        if not d:
            return
        for o in s:
            m = o.read()
            txt = m.export()
            if txt:
                with open(os.path.join(d, f"{m.name or o.path_id}.obj"), "w", encoding="utf-8", newline="") as f:
                    f.write(txt)
        messagebox.showinfo(self.T("done"), f"{len(s)} → {d}")

    def mat_pick_src(self):
        o = self.one()
        if not o:
            return
        if o.type.name != "Material":
            return messagebox.showinfo(self.T("info"), "Hãy chọn một đối tượng loại Material.")
        self._mat_src = o
        self.set_status(f"Material nguồn: {self.obj_name(o)} (pid {o.path_id})")
        messagebox.showinfo(self.T("done"), f"Đã chọn làm nguồn:\n{self.obj_name(o)}\nBây giờ chọn Material đích rồi bấm 'Material: dán thông số'.")

    def mat_paste_props(self):
        """Chép giá trị float/màu theo tên từ Material nguồn sang Material đang chọn (chỉ chép thông số có ở cả hai)."""
        src = getattr(self, "_mat_src", None)
        dst = self.one()
        if src is None:
            return messagebox.showinfo(self.T("info"), "Chưa chọn Material nguồn. Chọn Material nguồn rồi bấm 'Material: chọn nguồn' trước.")
        if not dst:
            return
        if dst.type.name != "Material":
            return messagebox.showinfo(self.T("info"), "Hãy chọn Material đích.")
        if dst.path_id == src.path_id and dst.assets_file is src.assets_file:
            return messagebox.showinfo(self.T("info"), "Material đích đang trùng Material nguồn.")
        default = "_SelfGI,_ShadowStrength,_SSSColor1,_SSSColor2,_SSSColor3,_SSSIntensity,_RimLightColor"
        txt = simpledialog.askstring("Dán thông số Material",
                                     f"Nguồn: {self.obj_name(src)}\nĐích: {self.obj_name(dst)}\n"
                                     "Tên thông số cần chép (cách nhau bằng dấu phẩy):",
                                     initialvalue=default, parent=self.root)
        if not txt:
            return
        names = [n.strip() for n in txt.split(",") if n.strip()]
        try:
            st, dt = src.read_typetree(), dst.read_typetree()
            ssp, dsp = st["m_SavedProperties"], dt["m_SavedProperties"]

            def find(sp, name):
                for sect in ("m_Floats", "m_Colors"):
                    cont = sp.get(sect)
                    if isinstance(cont, dict):
                        if name in cont:
                            return cont, name
                    else:
                        for i, pr in enumerate(cont or []):
                            if pr[0] == name:
                                return cont, i
                return None

            def getv(cont, key):
                return cont[key] if isinstance(cont, dict) else cont[key][1]

            self.remember(dst)
            log = []
            for n in names:
                a, b = find(ssp, n), find(dsp, n)
                if a is None or b is None:
                    log.append(f"BỎ QUA {n}: " + ("không có ở nguồn" if a is None else "không có ở đích"))
                    continue
                v = getv(*a)
                if isinstance(v, dict):
                    v = dict(v)
                old = getv(*b)
                if isinstance(b[0], dict):
                    b[0][b[1]] = v
                else:
                    b[0][b[1]] = [n, v]
                log.append(f"{n}: {old} -> {v}")
            dst.save_typetree(dt)
            self.on_select()
            messagebox.showinfo(self.T("done"), "\n".join(log) + "\n\nNhớ bấm Lưu để ghi vào bundle. Có thể hoàn tác bằng nút Undo.")
        except Exception as e:  # noqa
            traceback.print_exc()
            messagebox.showerror(self.T("error"), str(e))

    def edit_material(self):
        """Sửa một thông số float hoặc màu của Material đang chọn (hoàn tác bằng nút Undo)."""
        o = self.one()
        if not o:
            return
        if o.type.name != "Material":
            return messagebox.showinfo(self.T("info"), "Hãy chọn một đối tượng loại Material.")
        try:
            tree = o.read_typetree()
            sp = tree["m_SavedProperties"]
            name = simpledialog.askstring("Sửa Material", "Tên thông số (ví dụ _MetallicMultiplier, _AlbedoColor):", parent=self.root)
            if not name:
                return
            name = name.strip()

            def find(container):
                if isinstance(container, dict):
                    return (container, name) if name in container else None
                for i, pr in enumerate(container or []):
                    if pr[0] == name:
                        return (container, i)
                return None

            hit = find(sp.get("m_Floats"))
            kind = "float"
            if hit is None:
                hit = find(sp.get("m_Colors"))
                kind = "color"
            if hit is None:
                return messagebox.showerror(self.T("error"), f"Không có thông số '{name}' trong Material này.")
            cont, key = hit
            cur = cont[key] if isinstance(cont, dict) else cont[key][1]
            if kind == "float":
                val = simpledialog.askfloat("Sửa Material", f"{name} hiện = {cur}\nGiá trị mới:", parent=self.root)
                if val is None:
                    return
            else:
                txt = simpledialog.askstring("Sửa Material", f"{name} hiện = {cur}\nGiá trị mới r g b a (cách nhau bằng dấu cách):", parent=self.root)
                if not txt:
                    return
                v = [float(x) for x in txt.replace(",", " ").split()]
                if len(v) != 4:
                    return messagebox.showerror(self.T("error"), "Cần đúng 4 số: r g b a")
                val = {"r": v[0], "g": v[1], "b": v[2], "a": v[3]}
            self.remember(o)
            if isinstance(cont, dict):
                cont[key] = val
            else:
                cont[key] = [name, val]
            o.save_typetree(tree)
            self.on_select()
            messagebox.showinfo(self.T("done"), f"{name}: {cur} -> {val}\nNhớ bấm Lưu để ghi vào bundle.")
        except Exception as e:  # noqa
            traceback.print_exc()
            messagebox.showerror(self.T("error"), str(e))

    def remember(self, o):
        key = (id(o.assets_file), o.path_id)
        if key not in self.undo:
            self.undo[key] = o.get_raw_data()

    def undo_mesh(self):
        o = self.one()
        if not o:
            return
        key = (id(o.assets_file), o.path_id)
        if key in self.undo:
            o.set_raw_data(self.undo.pop(key))
            self.anim_project = None
            self.on_select()
            messagebox.showinfo(self.T("done"), self.T("done"))

    def import_mesh(self):
        o = self.one()
        if not o:
            return
        if o.type.name != "Mesh":
            return messagebox.showinfo(self.T("info"), self.T("not_mesh"))
        dlg = ImportMeshDialog(self, o)
        self.root.wait_window(dlg)
        if not dlg.result:
            return
        imp, opts = dlg.result
        color_note = None
        try:
            col = getattr(imp, "colors", None)
            if col is not None and len(col):
                col = np.asarray(col, dtype=np.float64)
                color_note = (f"Vertex color trong FBX: RGB trung bình={col[:, :3].mean():.3f}, "
                              f"nhỏ nhất={col[:, :3].min():.3f}, alpha trung bình={col[:, 3].mean():.3f}")
                if dlg.force_white.get():
                    imp.colors = np.ones((len(imp.positions), 4), np.float32)
                    color_note += "  ->  ĐÃ ép về trắng (1,1,1,1)"
            else:
                color_note = "FBX không có vertex color (ghi trắng 1,1,1,1)"
        except Exception as ce:  # noqa
            color_note = f"(không xử lý được vertex color: {ce})"
        self.set_status(self.T("loading"))
        self.root.config(cursor="watch")
        self.root.update()
        try:
            tree = o.read_typetree()
            names = MI.resolve_bone_names(o, all_objects=self.rows)   # SkinnedMeshRenderer có thể nằm ở bundle khác (mở cả THƯ MỤC)
            orig_data = MI.load_orig_geometry(o)
            report = MI.import_into_tree(tree, o.version, imp, opts, orig_bone_names=names, orig_data=orig_data)
            report["color_note"] = color_note
            self.remember(o)
            o.save_typetree(tree)
            self.show_report(o, report, names)
            self.on_select()
        except Exception as e:  # noqa
            traceback.print_exc()
            messagebox.showerror(self.T("error"), f"{e}")
        finally:
            self.root.config(cursor="")
            self.set_status("")

    def show_report(self, o, r, names):
        w = tk.Toplevel(self.root)
        w.title(self.T("report"))
        t = ScrolledText(w, width=80, height=22, wrap="word")
        t.pack(fill="both", expand=True)
        L = [f"Mesh: {self.obj_name(o)}  (PathID {o.path_id})",
             f"Đỉnh: {r.get('orig_vertices')} → {r['vertices']}   Tam giác: {r['triangles']}   Submesh: {r['submeshes']}   Index: {r['index_bits']}-bit",
             f"Scale đã dùng: {r['scale_used']:.5f}"]
        if "bounds_orig" in r:
            L.append(f"Bounds gốc: {r['bounds_orig']}")
        L.append(f"Bounds mới: {r['bounds_new']}")
        if r.get("color_note"):
            L.append(r["color_note"])
        if "bone_method" in r:
            L.append(f"Skin: {r['bone_method']}   (số bone dùng: {r.get('bones_used')})")
        L.append("Tên bone lấy từ SkinnedMeshRenderer: " + ("có" if names else "không tìm thấy (dùng hash đường dẫn/thứ tự) - nếu bone vẫn không khớp, hãy mở cả THƯ MỤC có bundle chứa SkinnedMeshRenderer của mesh này"))
        if r.get("bones_unmatched"):
            L.append("Bone KHÔNG khớp (đã gộp vào bone cha gần nhất): " + ", ".join(r["bones_unmatched"]))
        if "fbx_bones_total" in r:
            L.append(f"Bone FBX: {r['fbx_bones_total']} (có weight: {r['fbx_bones_weighted']}) | khớp: {r['bones_matched']} | bone gốc (BindPose): {r.get('orig_bone_count')}")
            L.append(f"Weight dồn lên bone cha: {r.get('parent_fallback_ratio', 0):.1%} | weight mất: {r.get('dead_weight_ratio', 0):.1%}")
        if "aligned_to_skeleton" in r:
            if r["aligned_to_skeleton"]:
                L.append(f"Căn chỉnh theo skeleton: {r.get('align_pairs')} bone, sai số {r.get('align_rel_error', 0):.1%}, "
                         f"scale {r.get('align_scale')}, đảo X: {r.get('align_flip_x')}")
            elif "align_pairs" in r:
                L.append("Căn chỉnh theo skeleton: KHÔNG áp dụng (xem cảnh báo bên dưới)")
        if "vertices_valid_weight" in r:
            L.append(f"Đỉnh weight hợp lệ: {r['vertices_valid_weight']} | không hợp lệ: {r['vertices_bad_weight']}")
        if r.get("orig_skin_source"):
            L.append(f"Nguồn skin gốc: {r['orig_skin_source']}")
        for wmsg in r.get("warnings", []):
            L.append("⚠ " + wmsg)
        L.append("\nNhớ bấm 'Lưu (nén)' để ghi ra file.")
        t.insert("end", "\n".join(L))

    # ---- save
    # ---- Animation workflow (AnimationPipeline.py, ported from AOV UABE) -------------
    def _anim_ready(self):
        if AP is None:
            messagebox.showerror(self.T("error"), f"Không nạp được AnimationPipeline.py:\n{AP_ERR}")
            return False
        if not self.env:
            messagebox.showinfo(self.T("info"), self.T("no_file"))
            return False
        return True

    def _anim_get_project(self):
        if self.anim_project is None:
            self.set_status(self.T("anim_indexing"))
            self.root.config(cursor="watch")
            self.root.update()
            try:
                self.anim_project = AP.project_from_environment(self.env, self.paths)
            finally:
                self.root.config(cursor="")
                self.set_status("")
        else:
            self.anim_project.type_trees.clear()   # mesh/other edits since last time
        return self.anim_project

    def _anim_pick(self, with_options):
        o = self.one()
        if not o:
            return None
        if o.type.name != "AnimationClip":
            messagebox.showinfo(self.T("info"), self.T("not_anim"))
            return None
        proj = self._anim_get_project()
        if not proj.models:
            messagebox.showinfo(self.T("info"), self.T("anim_no_model"))
            return None
        idx = AP.locate_object(proj, o)
        if idx is None:
            messagebox.showerror(self.T("error"), "Không xác định được file chứa clip này.")
            return None
        best = None
        try:
            best = proj.best_model_for_animation(idx, int(o.path_id))
        except Exception:  # noqa
            traceback.print_exc()
        dlg = AnimModelDialog(self, proj, best, with_options)
        self.root.wait_window(dlg)
        if not dlg.result:
            return None
        model, inc_model, inc_att = dlg.result
        return o, proj, idx, model, inc_model, inc_att

    def _anim_finish(self, err, title, body):
        self.root.config(cursor="")
        self.set_status("")
        if err is not None:
            messagebox.showerror(self.T("error"), f"{type(err).__name__}: {err}")
        else:
            messagebox.showinfo(title, body)

    def export_anim(self):
        if not self._anim_ready():
            return
        picked = self._anim_pick(True)
        if not picked:
            return
        o, proj, idx, model, inc_model, inc_att = picked
        name = self.obj_name(o) or f"Animation_{o.path_id}"
        safe = "".join(c if (c.isalnum() or c in "-_.") else "_" for c in name)
        out = filedialog.asksaveasfilename(title=self.T("exp_anim"), defaultextension=".fbx",
                                           initialfile=safe + ".fbx", filetypes=[("FBX", "*.fbx")])
        if not out:
            return
        self.set_status(self.T("anim_exporting"))
        self.root.config(cursor="watch")

        def work():
            try:
                info = AP.export_animation_fbx(proj, idx, int(o.path_id), model, out,
                                               include_model=inc_model, include_attachments=inc_att)
                body = (f"{name}\n{info['tracks']} track | {info['skinned_meshes']} skinned mesh | "
                        f"{info['attachment_meshes']} vật gắn\n{info['path']}")
                self.root.after(0, lambda: self._anim_finish(None, self.T("anim_exported"), body))
            except Exception as e:  # noqa
                traceback.print_exc()
                self.root.after(0, lambda e=e: self._anim_finish(e, "", ""))

        threading.Thread(target=work, daemon=True).start()

    def import_anim(self):
        if not self._anim_ready():
            return
        try:
            import ufbx  # noqa: F401
        except Exception:  # noqa
            return messagebox.showerror(self.T("error"), self.T("need_ufbx"))
        picked = self._anim_pick(False)
        if not picked:
            return
        o, proj, idx, model, _a, _b = picked
        path = filedialog.askopenfilename(title=self.T("imp_anim"), filetypes=[("FBX", "*.fbx")])
        if not path or not messagebox.askyesno(self.T("imp_anim"), self.T("anim_replace_warn")):
            return
        key = (id(o.assets_file), o.path_id)
        self.undo.setdefault(key, o.get_raw_data())   # "Hoàn tác mesh" also restores a replaced clip
        self.set_status(self.T("anim_importing"))
        self.root.config(cursor="watch")

        def work():
            try:
                info = AP.replace_animation_from_fbx(proj, idx, int(o.path_id), model, path)
                body = (f"{info['name']}\n{info['frame_count']} frame | {info['animated_nodes']} node | "
                        f"{info['curve_count']} curve\nPathID {info['path_id']}\n"
                        "Nhớ bấm 'Lưu (nén)' để ghi ra file.")
                self.root.after(0, lambda: self._anim_finish(None, self.T("anim_replaced"), body))
            except Exception as e:  # noqa
                traceback.print_exc()
                self.root.after(0, lambda e=e: self._anim_finish(e, "", ""))

        threading.Thread(target=work, daemon=True).start()

    def save(self):
        if not self.env:
            return messagebox.showinfo(self.T("info"), self.T("no_file"))
        changed = [(n, f) for n, f in self.env.files.items() if getattr(f, "is_changed", False)]
        if not changed:
            return messagebox.showinfo(self.T("info"), self.T("nothing_changed"))
        pack = self.pack_var.get()
        outs = []
        for name, f in changed:
            base = os.path.basename(name)
            p = filedialog.asksaveasfilename(title=self.T("save"), initialfile=base)
            if not p:
                return
            outs.append((p, f))
        self.set_status(self.T("saving"))
        self.root.config(cursor="watch")

        def work():
            try:
                for p, f in outs:
                    try:
                        data = f.save(packer=pack)
                    except TypeError:
                        data = f.save()
                    with open(p, "wb") as fh:
                        fh.write(data)
                self.root.after(0, lambda: self.after_save(None, [p for p, _ in outs]))
            except Exception as e:  # noqa
                traceback.print_exc()
                self.root.after(0, lambda: self.after_save(e, []))

        threading.Thread(target=work, daemon=True).start()

    def after_save(self, err, paths):
        self.root.config(cursor="")
        self.set_status("")
        if err:
            messagebox.showerror(self.T("error"), str(err))
        else:
            messagebox.showinfo(self.T("saved"), "\n".join(paths))

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    App().run()
