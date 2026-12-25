"""Wallpaper-Zuschnitt: Bild laden, Ausschnitt wählen, fertig zugeschnittene Dateien speichern.

Doppelklick auf Start.bat (oder diese Datei). Braucht Python mit Pillow (pip install pillow).
Das Bild bleibt auf deinem Rechner.
"""
import math
import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageOps, ImageTk

# Monitore in cm (sichtbare Fläche): 23,8" / 27" / 23,8", Rahmenlücke ca. 1 cm
SIDE_W, SIDE_H = 52.7, 29.6
MID_W, MID_H = 59.8, 33.6
GAP = 1.0
ALIGN = {"Seitenmonitore mittig": 0.5, "Unterkanten bündig": 1.0, "Oberkanten bündig": 0.0}

PRESETS = [
    ("Drei Monitore (Dell + PG279Q + Dell)", "triple"),
    ("PG279Q (2560×1440)", (2560, 1440)),
    ("Dell P2425HE (1920×1080)", (1920, 1080)),
    ("MacBook Pro 15″ (2880×1800)", (2880, 1800)),
    ("4K (3840×2160)", (3840, 2160)),
    ("Ultrawide (3440×1440)", (3440, 1440)),
    ("iPhone 17 / 17 Pro (1206×2622)", (1206, 2622)),
    ("iPhone 17 Pro Max (1320×2868)", (1320, 2868)),
    ("iPad Pro 13″ hoch (2064×2752)", (2064, 2752)),
    ("iPad Pro 13″ quer (2752×2064)", (2752, 2064)),
    ("Eigene Größe", "custom"),
]
PROXY_MAX = 2400  # Vorschau arbeitet mit verkleinerter Kopie, gespeichert wird aus dem Original


class App:
    def __init__(self, root):
        self.root = root
        root.title("Wallpaper-Zuschnitt")
        root.geometry("1100x760")
        root.minsize(700, 520)
        self.img = self.proxy = self.photo = None
        self.path = None
        self.z, self.cx, self.cy = 1.0, 0.0, 0.0
        self.drag = None

        top = ttk.Frame(root, padding=(10, 10, 10, 4))
        top.pack(fill="x")
        ttk.Button(top, text="Bild öffnen …", command=self.open_dialog).pack(side="left")
        self.preset = ttk.Combobox(top, state="readonly", width=38, values=[p[0] for p in PRESETS])
        self.preset.current(0)
        self.preset.pack(side="left", padx=8)
        self.preset.bind("<<ComboboxSelected>>", self.on_change)

        self.align = ttk.Combobox(top, state="readonly", width=22, values=list(ALIGN))
        self.align.current(0)
        self.align.bind("<<ComboboxSelected>>", self.on_change)
        self.custom_w, self.custom_h = tk.StringVar(value="2560"), tk.StringVar(value="1440")
        self.custom = ttk.Frame(top)
        ttk.Entry(self.custom, textvariable=self.custom_w, width=6).pack(side="left")
        ttk.Label(self.custom, text=" × ").pack(side="left")
        ttk.Entry(self.custom, textvariable=self.custom_h, width=6).pack(side="left")
        for v in (self.custom_w, self.custom_h):
            v.trace_add("write", lambda *_: self.on_change())

        self.canvas = tk.Canvas(root, bg="#0b0c0e", highlightthickness=0, cursor="fleur")
        self.canvas.pack(fill="both", expand=True, padx=10, pady=4)
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<ButtonPress-1>", self.drag_start)
        self.canvas.bind("<B1-Motion>", self.drag_move)
        self.canvas.bind("<MouseWheel>", lambda e: self.zoom_by(1.1 if e.delta > 0 else 1 / 1.1))
        self.canvas.bind("<Button-4>", lambda e: self.zoom_by(1.1))
        self.canvas.bind("<Button-5>", lambda e: self.zoom_by(1 / 1.1))

        bar = ttk.Frame(root, padding=(10, 0, 10, 4))
        bar.pack(fill="x")
        ttk.Label(bar, text="Zoom").pack(side="left")
        self.zoom_var = tk.DoubleVar(value=0)
        self.zoom_scale = ttk.Scale(bar, from_=0, to=1000, variable=self.zoom_var, command=self.on_slider)
        self.zoom_scale.pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(bar, text="Zentrieren", command=self.center).pack(side="left")
        self.save_btn = ttk.Button(bar, text="Speichern …", command=self.save_dialog, state="disabled")
        self.save_btn.pack(side="left", padx=(12, 0))

        self.info = tk.StringVar(value="Bild öffnen, mit der Maus verschieben, mit dem Mausrad zoomen.")
        ttk.Label(root, textvariable=self.info, padding=(10, 0, 10, 8), foreground="#666").pack(fill="x")
        self.on_change()

    # ---------- Ziel und Ausschnitt ----------
    def target(self):
        kind = PRESETS[self.preset.current()][1]
        if kind == "triple":
            off = ALIGN[self.align.get()] * (MID_H - SIDE_H)
            parts = [
                ("links", 0, off, SIDE_W, SIDE_H, (1920, 1080)),
                ("mitte", SIDE_W + GAP, 0, MID_W, MID_H, (2560, 1440)),
                ("rechts", SIDE_W + MID_W + 2 * GAP, off, SIDE_W, SIDE_H, (1920, 1080)),
            ]
            return 2 * SIDE_W + MID_W + 2 * GAP, MID_H, parts
        if kind == "custom":
            def num(v):
                try:
                    return min(8000, max(100, int(v.get())))
                except ValueError:
                    return 100
            w, h = num(self.custom_w), num(self.custom_h)
        else:
            w, h = kind
        return w, h, [("", 0, 0, w, h, (w, h))]

    def crop(self, W, H):
        """Ausschnitt in Originalpixeln. k = Bildpixel pro Zieleinheit."""
        iw, ih = self.img.size
        k = min(iw / W, ih / H) / self.z
        w, h = W * k, H * k
        self.cx = min(iw - w / 2, max(w / 2, self.cx))
        self.cy = min(ih - h / 2, max(h / 2, self.cy))
        return self.cx - w / 2, self.cy - h / 2, w, h, k

    # ---------- Zeichnen ----------
    def draw(self):
        c = self.canvas
        c.delete("all")
        cw, ch = c.winfo_width(), c.winfo_height()
        if not self.img:
            c.create_text(cw / 2, ch / 2, fill="#99a", font=("Segoe UI", 13),
                          text="Noch kein Bild geladen.\nOben auf „Bild öffnen …“ klicken.", justify="center")
            return
        if cw < 60 or ch < 60:
            return
        W, H, parts = self.target()
        x, y, bw, bh, k = self.crop(W, H)
        s = min((cw - 24) / W, (ch - 24) / H)
        fx, fy = (cw - W * s) / 2, (ch - H * s) / 2
        m = s / k  # Anzeigepixel pro Originalpixel
        p = self.scale  # Proxy-Pixel pro Originalpixel
        # sichtbarer Bereich der Leinwand in Originalkoordinaten
        ox0, oy0 = x - fx / m, y - fy / m
        ox1, oy1 = ox0 + cw / m, oy0 + ch / m
        view = self.proxy.crop((round(ox0 * p), round(oy0 * p), round(ox1 * p), round(oy1 * p)))
        view = view.resize((cw, ch), Image.BILINEAR)
        dim = Image.blend(view, Image.new("RGB", view.size, (8, 9, 10)), 0.72)
        for _, px, py, pw, ph, _ in parts:
            box = (round(fx + px * s), round(fy + py * s), round(fx + (px + pw) * s), round(fy + (py + ph) * s))
            dim.paste(view.crop(box), box[:2])
        self.photo = ImageTk.PhotoImage(dim)
        c.create_image(0, 0, anchor="nw", image=self.photo)
        for _, px, py, pw, ph, _ in parts:
            c.create_rectangle(fx + px * s, fy + py * s, fx + (px + pw) * s, fy + (py + ph) * s, outline="white")
        up = max(px[0] / (pw * k) for _, _, _, pw, _, px in parts)
        self.info.set(f"Original {self.img.width}×{self.img.height} px. " +
                      (f"Achtung: wird {up:.1f}-fach hochskaliert und kann unscharf werden.".replace(".", ",", 1)
                       if up > 1.02 else "Auflösung reicht, bleibt scharf."))

    # ---------- Bedienung ----------
    def on_change(self, *_):
        kind = PRESETS[self.preset.current()][1]
        (self.custom.pack(side="left") if kind == "custom" else self.custom.pack_forget())
        (self.align.pack(side="left", padx=(0, 8)) if kind == "triple" else self.align.pack_forget())
        self.draw()

    def open_dialog(self):
        p = filedialog.askopenfilename(title="Bild wählen", filetypes=[
            ("Bilder", "*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff"), ("Alle Dateien", "*.*")])
        if p:
            self.load(p)

    def load(self, path):
        try:
            img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        except Exception as e:
            messagebox.showerror("Fehler", f"Bild konnte nicht geöffnet werden:\n{e}")
            return
        self.img, self.path = img, Path(path)
        self.scale = min(1.0, PROXY_MAX / max(img.size))
        self.proxy = img if self.scale == 1 else img.resize(
            (round(img.width * self.scale), round(img.height * self.scale)), Image.LANCZOS)
        self.save_btn.config(state="normal")
        self.center()

    def center(self):
        if not self.img:
            return
        self.z, self.cx, self.cy = 1.0, self.img.width / 2, self.img.height / 2
        self.zoom_var.set(0)
        self.draw()

    def on_slider(self, v):
        self.z = 5 ** (float(v) / 1000)
        if self.img:
            self.draw()

    def zoom_by(self, f):
        if not self.img:
            return
        self.z = min(5, max(1, self.z * f))
        self.zoom_var.set(math.log(self.z, 5) * 1000)
        self.draw()

    def drag_start(self, e):
        self.drag = (e.x, e.y)

    def drag_move(self, e):
        if not (self.img and self.drag):
            return
        W, H, _ = self.target()
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        s = max(1e-6, min((cw - 24) / W, (ch - 24) / H))
        k = min(self.img.width / W, self.img.height / H) / self.z
        self.cx -= (e.x - self.drag[0]) / (s / k)
        self.cy -= (e.y - self.drag[1]) / (s / k)
        self.drag = (e.x, e.y)
        self.draw()

    # ---------- Speichern ----------
    def save_dialog(self):
        folder = filedialog.askdirectory(title="Speicherort wählen", initialdir=str(self.path.parent))
        if not folder:
            return
        files = self.save_all(Path(folder))
        if messagebox.askyesno("Fertig", "Gespeichert:\n\n" + "\n".join(f.name for f in files) +
                               "\n\nOrdner öffnen?"):
            if hasattr(os, "startfile"):
                os.startfile(folder)

    def save_all(self, folder):
        W, H, parts = self.target()
        x, y, bw, bh, k = self.crop(W, H)
        iw, ih = self.img.size
        out = []
        for name, px, py, pw, ph, size in parts:
            box = (max(0, x + px * k), max(0, y + py * k), min(iw, x + (px + pw) * k), min(ih, y + (py + ph) * k))
            res = self.img.resize(size, Image.LANCZOS, box=box)
            suffix = f"-{name}" if name else ""
            f = folder / f"{self.path.stem}{suffix}-{size[0]}x{size[1]}.png"
            res.save(f)
            out.append(f)
        return out


if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    if len(sys.argv) > 1:
        app.load(sys.argv[1])
    root.mainloop()
