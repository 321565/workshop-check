"""Read-only Steam Workshop inventory, offline checks and comparisons. Python 3.10+."""

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

import references as ref

VERSION = 1
MIB = 1 << 20
MAX_FILE = 1024 * MIB
MAX_TOTAL = 16 * 1024 * MIB
MAX_NODES = 150_000
MAX_DEPTH = 48
MAX_JSON = 128 * MIB
MAX_FINDINGS = 50_000
BIDI = ref.BIDI
DIGITS = re.compile(r"[0-9]{1,20}\Z")
HEX = re.compile(r"[0-9a-f]{64}\Z")


class CheckError(Exception):
    """An actionable input problem, without local paths in its message."""


def is_link(st):
    return stat.S_ISLNK(st.st_mode) or bool(
        getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def absolute(value):
    # Don't resolve a user's links first. The link itself is a coverage gap.
    raw = os.fspath(value)
    if not raw or raw.startswith(("//", "\\\\")) or ".." in Path(raw).parts:
        raise CheckError("请选择本机的直接路径。Use a local path without '..' or UNC shares.")
    path = Path(os.path.abspath(raw))
    if str(path).startswith(("//", "\\\\")) or (os.name == "nt" and any(":" in p for p in path.parts[1:])):
        raise CheckError("路径不受支持。Unsupported path.")
    return path


def checked(path, *, file=False):
    """Reject linked ancestors too, including Windows junctions."""
    for component in [*reversed(path.parents), path]:
        st = component.lstat()
        if is_link(st):
            raise CheckError("不能选择符号链接或目录联接。Use the actual directory, not a link.")
        if component != path or not file:
            if not stat.S_ISDIR(st.st_mode):
                raise CheckError("找不到文件夹。Expected a folder.")
        elif not stat.S_ISREG(st.st_mode):
            raise CheckError("请选择普通文件。Choose a regular file.")
    return path


def workshop_path(root):
    """Map a folder name to a Workshop tree without accessing the drive."""
    is_id = lambda p: bool(DIGITS.fullmatch(p.name))
    if is_id(root) and is_id(root.parent) and root.parent.parent.name.lower() == "content":
        prefix = (root.parent.name, root.name)
    elif is_id(root) and root.parent.name.lower() == "content":
        prefix = (root.name,)
    else:
        suffix = {"content": (), "workshop": ("content",),
                  "steamapps": ("workshop", "content")}.get(root.name.lower())
        if suffix is None:
            suffix = ("steamapps", "workshop", "content")
        root = root.joinpath(*suffix)
        prefix = ()
    return root, prefix


def scope_of(value):
    """Accept a library, steamapps, workshop, content, or a game/item below it."""
    selected = checked(absolute(value))
    root, prefix = workshop_path(selected)
    if root != selected:
        try:
            checked(root)
        except FileNotFoundError:
            raise CheckError("请选择 steamapps/workshop/content 或下面的游戏、模组编号目录。"
                             " Select Workshop content or a numbered game/item folder.") from None
    key = hashlib.sha256(os.fsencode(os.path.normcase(str(root)))).hexdigest()
    return root, prefix, key


def fingerprint(st):
    # On Windows lstat and fstat may give different meanings to ctime.
    # Compare ctime only within the same API before and after the read.
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns


def stable(first, last):
    return fingerprint(first) == fingerprint(last) and first.st_ctime_ns == last.st_ctime_ns


def read_file(path, st):
    """Hash in one pass without following a final symlink on systems that support it."""
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    flags |= getattr(os, "O_NONBLOCK", 0)
    sha, old = hashlib.sha256(), hashlib.md5(usedforsecurity=False)
    head = b""
    with os.fdopen(os.open(path, flags), "rb") as handle:
        opened = os.fstat(handle.fileno())
        if not stat.S_ISREG(opened.st_mode) or fingerprint(opened) != fingerprint(st):
            raise OSError("changed")
        remaining = st.st_size
        while remaining:
            chunk = handle.read(min(MIB, remaining))
            if not chunk:
                raise OSError("changed")
            if not head:
                head = chunk[:4096]
            sha.update(chunk)
            old.update(chunk)
            remaining -= len(chunk)
        if handle.read(1) or not stable(opened, os.fstat(handle.fileno())):
            raise OSError("changed")
    if not stable(st, path.lstat()):
        raise OSError("changed")
    return sha.hexdigest(), old.hexdigest(), head


def classify(name, head):
    lower = name.casefold().rstrip(" .")
    ext = PurePosixPath(lower).suffix
    native = head.startswith((b"MZ", b"\x7fELF", b"#!"))
    packed = ext in ref.CONTAINERS or head.startswith((b"PK\x03\x04", b"7z\xbc\xaf\x27\x1c", b"Rar!\x1a"))
    executable = ext in ref.LAUNCHERS
    component = ext in ref.COMPONENTS
    code = executable or component or native
    reasons = []
    if lower in ref.NAMES:
        reasons.append("name")
    if executable:
        reasons.append("launcher")
    if (native and not (executable or component)) or (
        (executable or component) and PurePosixPath(lower[:-len(ext)]).suffix in ref.MEDIA
    ):
        reasons.append("disguise")
    if any(c in BIDI for c in name):
        reasons.append("direction")
    return code, packed, reasons


def _object(entries):
    result = {}
    for key, value in entries:
        if key in result:
            raise CheckError("基线有重复字段。Duplicate field in snapshot.")
        result[key] = value
    return result


def load_previous(value, scope):
    path = checked(absolute(value), file=True)
    try:
        if path.stat().st_size > MAX_JSON:
            raise CheckError("基线过大。Snapshot exceeds the size limit.")
        with path.open("rb") as f:
            raw = f.read(MAX_JSON + 1)
        if len(raw) > MAX_JSON:
            raise CheckError("基线过大。Snapshot exceeds the size limit.")
        old = json.loads(raw.decode("utf-8"), object_pairs_hook=_object)
        if not isinstance(old, dict) or old.get("version") != VERSION or old.get("scope") != scope:
            raise CheckError("基线版本或目录不匹配。Choose a snapshot of the same folder.")
        if old.get("complete") is not True or old.get("demo") is not False or old.get("gaps") != []:
            raise CheckError("不能用演示或有缺口的快照比较。Choose a complete, real snapshot.")
        data = old["files"]
        if not isinstance(data, dict) or not data or len(data) > MAX_NODES:
            raise ValueError()
        for key, fact in data.items():
            parts = key.split("/")
            if (len(parts) < 3 or not all(DIGITS.fullmatch(p) for p in parts[:2])
                    or any(p in {"", ".", ".."} for p in parts) or len(key) > 4096
                    or not HEX.fullmatch(fact["sha256"]) or type(fact["code"]) is not bool):
                raise ValueError()
        return data
    except (KeyError, ValueError, TypeError, RecursionError, UnicodeError) as e:
        raise CheckError("快照格式不正确。Invalid snapshot.") from e


def scan(value, previous=None, *, steam=None, local_alert=False, progress=None, cancel=None):
    root, prefix, key = scope_of(value)
    before = load_previous(previous, key) if previous else {}
    output = {
        "version": VERSION, "rules": ref.RULESET, "demo": False,
        "scope": key, "compared": bool(previous), "complete": False,
        "started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "files": {}, "items": [], "findings": [], "gaps": [], "changes": {},
        "extra": {"client": "off", "profile": "off"},
    }
    files, gaps = output["files"], output["gaps"]
    findings, changes = output["findings"], output["changes"]
    items, stats = set(), Counter()
    exhausted = False

    def finding(reason, rel):
        if len(findings) < MAX_FINDINGS:
            findings.append({"level": ref.LEVELS[reason], "reason": reason, "path": rel})
        elif not stats["overflow"]:
            stats["overflow"] = 1
            gap("finding_limit", ".")

    def gap(reason, rel):
        gaps.append({"reason": reason, "path": rel})

    def visit(path, parts, st):
        rel = "/".join(parts)
        # A size limit or a lock prevents hashing, not a filename check.
        name_signals = set(classify(path.name, b"")[2])
        if any(c in BIDI for c in rel):
            name_signals.add("direction")
        for reason in name_signals:
            finding(reason, rel)
        if st.st_nlink > 1:
            return gap("hardlink", rel)
        if st.st_size > MAX_FILE or stats["reserved"] + st.st_size > MAX_TOTAL:
            return gap("size", rel)
        stats["reserved"] += st.st_size
        try:
            sha, md5, head = read_file(path, st)
        except (OSError, ValueError):
            return gap("read", rel)
        code, packed, reasons = classify(path.name, head)
        if md5 in ref.WALLPAPER_MD5:
            reasons.append("digest")
        files[rel] = {"size": st.st_size, "sha256": sha, "code": code, "packed": packed}
        if "digest" in reasons:
            files[rel]["matched_md5"] = md5
        if previous:
            if rel not in before:
                changes[rel] = "added"
                if code:
                    reasons.append("new_code")
            elif sha != before[rel]["sha256"]:
                changes[rel] = "modified"
                if code or before[rel]["code"]:
                    reasons.append("changed_code")
        for reason in set(reasons) - name_signals:
            finding(reason, rel)
        stats["bytes"] += st.st_size
        stats["code"] += int(code)
        stats["packed"] += int(packed)

    def walk(path, parts):
        nonlocal exhausted
        if cancel and cancel():
            raise CheckError("已取消，没有生成快照。Cancelled.")
        rel = "/".join(parts) or "."
        if len(parts) > MAX_DEPTH or len(rel) > 4096:
            return gap("depth", rel[:4096])
        if len(parts) in (1, 2) and not DIGITS.fullmatch(parts[-1]):
            return gap("layout", rel)
        try:
            st = path.lstat()
            if is_link(st):
                return gap("link", rel)
            if stat.S_ISREG(st.st_mode):
                if len(parts) < 3:
                    return gap("layout", rel)
                return visit(path, parts, st)
            if not stat.S_ISDIR(st.st_mode):
                return gap("special", rel)
            if len(parts) == 2:
                items.add(rel)
                if parts[0] == ref.ZOMBOID_APP and parts[1] in ref.ZOMBOID_IDS:
                    finding("item", rel)
            # Stream directory entries. A huge directory is still subject to the node limit.
            with os.scandir(path) as entries:
                for entry in entries:
                    stats["nodes"] += 1
                    if stats["nodes"] > MAX_NODES:
                        gap("nodes", rel)
                        exhausted = True
                        return
                    if progress and stats["nodes"] % 50 == 0:
                        progress(len(files), len(items))
                    walk(path / entry.name, parts + (entry.name,))
                    if exhausted:
                        return
            if not stable(st, path.lstat()):
                gap("unstable", rel)
        except OSError:
            gap("read", rel)

    walk(root, prefix)
    if not items or not files:
        gap("empty", ".")
    # A skipped directory or failed read must never become a deletion.
    if previous and not gaps:
        for rel in sorted(before.keys() - files.keys()):
            changes[rel] = "removed"
            if before[rel]["code"]:
                finding("removed_code", rel)

    def trace(which, base, tail):
        label = ("[Steam]/" if which == "client" else "[LocalAppData]/") + "/".join(tail)
        try:
            if not base:
                raise CheckError("missing")
            current = checked(absolute(base))
            if which == "client":
                checked(current / "steam.exe", file=True)
            for component in tail:
                current = current / component
                try:
                    st = current.lstat()
                except FileNotFoundError:
                    output["extra"][which] = "no_match"
                    return
                if is_link(st):
                    raise CheckError("link")
            if not stat.S_ISREG(st.st_mode):
                raise CheckError("not file")
            output["extra"][which] = "found"
            finding("trace", label)
        except (OSError, CheckError):
            output["extra"][which] = "unreadable"
            gap("trace", label)

    if steam:
        trace("client", steam, ref.CLIENT_TRACE)
    if local_alert:
        trace("profile", os.environ.get("LOCALAPPDATA") if os.name == "nt" else None, ref.PROFILE_TRACE)

    output["complete"] = not gaps
    output["items"] = sorted(items)
    output["sizes"] = {k: stats[k] for k in ("code", "packed", "bytes")}
    output["finished"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    findings.sort(key=lambda hit: (hit["level"], hit["path"], hit["reason"]))
    return output


def demo():
    """Only plain text. Exercise the real tree walker and comparator."""
    with tempfile.TemporaryDirectory(prefix="workshop-demo-") as tmp:
        folder = Path(tmp) / "content"

        def put(rel, text):
            path = folder / rel
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(text, encoding="utf-8")

        put("294100/900001/About/About.xml", "Example one")
        put("294100/900001/Assemblies/Map.dll", "version one (text)")
        put("294100/900002/Translations/zh.txt", "示例")
        put("294100/900003/About/About.xml", "Example three")
        put("294100/900004/Textures/readme.txt", "Example four")
        snapshot = Path(tmp) / "before.json"
        snapshot.write_text(json.dumps(scan(folder)), encoding="utf-8")
        put("294100/900001/Assemblies/Map.dll", "version two (text)")
        put("294100/900002/Textures/cover.png.exe", "just a file name, not a program")
        put("294100/900003/Tools/SteamAlertCore.dat", "name match only")
        put("294100/900003/Tools/helper.lua", "plain text example")
        put("294100/900002/Translations/zh.txt", "示例文本")
        data = scan(folder, snapshot)
        data.update(demo=True, scope="demo")
        return data


def save(data, destination, *, source=None, steam=None):
    from report_view import render
    target = absolute(destination)
    checked(target.parent)
    if source:
        if data.get("demo") is True:
            # A disconnected game drive must not stop a sample report. Still
            # reserve its entire Workshop tree when choosing the output folder.
            root, prefix = workshop_path(absolute(source))
        else:
            root, prefix, _ = scope_of(source)
        content = root.parents[len(prefix) - 1] if prefix else root
        if target.is_relative_to(content) or target.is_relative_to(absolute(source)):
            raise CheckError("把报告放到扫描目录之外。Save reports outside the selected tree.")
    if steam and target.is_relative_to(absolute(steam)):
        raise CheckError("请将报告放在 Steam 目录之外。Choose a folder outside Steam.")
    if os.path.lexists(target):
        raise CheckError("报告目录已存在。Pick a new report directory to keep earlier results.")
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":"))
    if len(payload) > MAX_JSON:
        raise CheckError("报告过大，请只选一个游戏目录。Choose a smaller game folder.")
    html = render(data)
    target.mkdir(mode=0o700)
    for name, text in [("snapshot.json", payload), ("report.html", html)]:
        with (target / name).open("x", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return target / "report.html"


def exit_status(data):
    if data["demo"]:
        return 0
    if not data["complete"]:
        return 2
    return int(bool(data["findings"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", help="Workshop content, game or item directory")
    parser.add_argument("--out", required=True, type=Path, help="NEW folder outside Steam and the selected tree")
    parser.add_argument("--previous", type=Path, help="snapshot.json from a trusted earlier run of this folder")
    parser.add_argument("--steam", type=Path, help="also check for a reported filename next to steam.exe")
    parser.add_argument("--local-alert", action="store_true", help="check one reported location under LocalAppData on Windows")
    parser.add_argument("--demo", action="store_true", help="scan synthetic text fixtures only")
    args = parser.parse_args(argv)
    if args.demo and (args.folder or args.previous or args.steam or args.local_alert):
        parser.error("demo must be used alone with --out")
    if not args.demo and not args.folder:
        parser.error("choose a Workshop folder or --demo")
    try:
        data = demo() if args.demo else scan(args.folder, args.previous, steam=args.steam, local_alert=args.local_alert)
        save(data, args.out, source=args.folder, steam=args.steam)
    except (OSError, CheckError) as error:
        print(str(error) if isinstance(error, CheckError) else
              "无法读写指定位置。Check folder names, available space and permissions.", file=sys.stderr)
        return 2
    print("DEMO" if data["demo"] else "LOCAL", len(data["items"]), "items,",
          len(data["files"]), "files,", len(data["findings"]), "signals,", len(data["gaps"]), "gaps.")
    print("Open report.html in your output folder. No match does not mean safe.")
    return exit_status(data)


if __name__ == "__main__":
    raise SystemExit(main())
