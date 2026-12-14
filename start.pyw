"""Optional desktop launcher. Python 3.10+ with Tk. Run as a regular user."""

import os
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog
from datetime import datetime
from pathlib import Path
import webbrowser

import workshop_check as wc


class Window:
    def __init__(self, root):
        self.root = root
        root.title("Workshop Check")
        root.resizable(True, True)
        self.box = ttk.Frame(root, padding=(24, 20))
        self.box.grid(sticky="nsew")
        root.columnconfigure(0, weight=1)
        self.box.columnconfigure(0, weight=1)
        self.en, self.active, self.report = False, False, None
        self.messages, self.stop = queue.Queue(), threading.Event()
        self.paths = [tk.StringVar() for _ in range(4)]
        self.extra = tk.BooleanVar()
        self.widgets, self.labels = [], []
        self.title = ttk.Label(self.box, text="Workshop Check", font=("Segoe UI", 18, "bold"))
        self.title.grid(row=0, column=0, sticky="w")
        self.lang = ttk.Button(self.box, text="English", command=self.toggle)
        self.lang.grid(row=0, column=1, sticky="e")
        self.label(1, "更新后多了什么？选一个工坊文件夹，检查完再开游戏。",
                   "What changed in your mods? Pick a Workshop folder to check before you play.")
        titles = [("工坊目录，例如 steamapps/workshop/content", "Workshop folder, such as steamapps/workshop/content"),
                  ("报告放在哪里？请选择工坊之外的目录", "Where should the report go? Choose a folder outside the Workshop"),
                  ("选填 · 上一次的 snapshot.json", "Optional · previous snapshot.json"),
                  ("选填 · Steam 客户端目录，仅核对一个异常文件名", "Optional · Steam client folder to check one reported file name")]
        for idx, pair in enumerate(titles):
            row = 2 + idx * 2
            self.label(row, *pair)
            field = ttk.Entry(self.box, textvariable=self.paths[idx], width=53)
            field.grid(row=row + 1, column=0, sticky="we", padx=(0, 8))
            select = ttk.Button(self.box, command=lambda i=idx: self.pick(i))
            select.grid(row=row + 1, column=1, sticky="we")
            self.widgets.extend((field, select))
            self.labels.append((select, "选择…", "Browse…"))
        if os.name == "nt":
            check = ttk.Checkbutton(self.box, variable=self.extra)
            check.grid(row=10, columnspan=2, pady=(16, 2), sticky="w")
            self.widgets.append(check)
            self.labels.append((check, "另查 LocalAppData 下的一个假红信相关路径",
                                "Also check one reported fake alert location under LocalAppData"))
        self.label(11, "不启动游戏，不上传或删除模组。没有命中也不能保证安全。",
                   "No game launch, uploads or removals. No matches cannot guarantee safety.")
        self.bar = ttk.Progressbar(self.box, mode="indeterminate")
        self.bar.grid(row=12, columnspan=2, sticky="we", pady=10)
        self.status = ttk.Label(self.box, text="", wraplength=536, justify="left")
        self.status.grid(row=13, columnspan=2, sticky="w")
        strip = ttk.Frame(self.box)
        strip.grid(row=14, columnspan=2, sticky="w", pady=(14, 0))
        self.begin = ttk.Button(strip, command=lambda: self.launch(False))
        self.sample = ttk.Button(strip, command=lambda: self.launch(True))
        self.open = ttk.Button(strip, command=self.view, state="disabled")
        self.cancel = ttk.Button(strip, command=self.stop.set, state="disabled")
        self.widgets.extend((self.begin, self.sample, self.lang))
        for obj, zh, en in [(self.begin, "开始检查", "Check files"), (self.sample, "只看演示", "Try a demo"),
                            (self.open, "打开报告", "View report"), (self.cancel, "取消", "Cancel")]:
            obj.pack(side="left", padx=(0, 8))
            self.labels.append((obj, zh, en))
        self.translate()
        root.protocol("WM_DELETE_WINDOW", self.close)

    def label(self, row, zh, en):
        item = ttk.Label(self.box)
        item.grid(row=row, columnspan=2, sticky="w", pady=(14, 4))
        self.labels.append((item, zh, en))

    def translate(self):
        for widget, zh, en in self.labels:
            widget.configure(text=en if self.en else zh)
        self.lang.configure(text="中文" if self.en else "English")

    def toggle(self):
        self.en = not self.en
        self.translate()

    def say(self, zh, en):
        self.status.configure(text=en if self.en else zh)

    def pick(self, i):
        result = (filedialog.askopenfilename(parent=self.root, filetypes=[("Snapshot", "*.json")])
                  if i == 2 else filedialog.askdirectory(parent=self.root, mustexist=True))
        if result:
            self.paths[i].set(result)

    def close(self):
        if self.active:
            self.stop.set()
            self.say("正在停止，请稍后关闭窗口。", "Stopping. Close this window when the check ends.")
        else:
            self.root.destroy()

    def launch(self, demo):
        if self.active:
            return
        if not demo and not self.paths[0].get():
            self.pick(0)
            if not self.paths[0].get():
                return
        if not self.paths[1].get():
            self.say("先选一个文件夹保存报告。", "Choose a folder for the report.")
            self.pick(1)
            if not self.paths[1].get():
                return
        values = [p.get() for p in self.paths]
        self.report = None
        self.stop.clear()
        self.active = True
        for widget in self.widgets + [self.open]:
            widget.configure(state="disabled")
        self.cancel.configure(state="normal")
        self.bar.start()
        self.say("正在读取文件…", "Reading files…")
        threading.Thread(target=self.worker, args=(values, demo, self.extra.get()), daemon=True).start()
        self.root.after(80, self.collect)

    def worker(self, values, demo, extra):
        folder, output, previous, steam = values
        try:
            if demo:
                data = wc.demo()
            else:
                data = wc.scan(folder, previous or None, steam=steam or None, local_alert=extra,
                               progress=lambda a, b: self.messages.put(("progress", a, b)), cancel=self.stop.is_set)
            if self.stop.is_set():
                raise wc.CheckError("已取消。Cancelled.")
            suffix = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            target = Path(output) / (("demo-" if demo else "workshop-") + suffix)
            path = wc.save(data, target, source=folder or None, steam=steam or None)
            self.messages.put(("ok", path, len(data["gaps"])))
        except wc.CheckError as error:
            self.messages.put(("error", str(error)))
        except OSError:
            self.messages.put(("error", "请检查文件夹和读写权限。Check the folders and read/write permissions."))
        except Exception as error:
            self.messages.put(("error", f"检查中断，未确认完整。Check interrupted ({type(error).__name__})."))

    def collect(self):
        while not self.messages.empty():
            code, *payload = self.messages.get()
            if code == "progress":
                a, b = payload
                self.say(f"已读 {a} 个文件，{b} 个工坊条目", f"Read {a} files in {b} items")
                continue
            self.active = False
            self.bar.stop()
            for widget in self.widgets:
                widget.configure(state="normal")
            self.cancel.configure(state="disabled")
            if code == "ok":
                self.report, gaps = payload
                self.open.configure(state="normal")
                self.say(f"报告已保存，检查缺口 {gaps} 处。{self.report}",
                         f"Report saved with {gaps} gaps. {self.report}")
            else:
                self.status.configure(text=payload[0])
        if self.active:
            self.root.after(80, self.collect)

    def view(self):
        if self.report and self.report.is_file():
            webbrowser.open(self.report.as_uri() + ("#en" if self.en else ""))


if __name__ == "__main__":
    app = tk.Tk()
    Window(app)
    app.mainloop()
