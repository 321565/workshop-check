"""Self-contained bilingual report. No script, remote assets or file:// links."""

import base64
import hashlib
import html
from collections import Counter

import references as ref


def esc(value):
    # Keep deceptive names inspectable, without letting them reorder the interface.
    text = "".join(c if c.isprintable() and c not in ref.BIDI else f"\\u{ord(c):04x}" for c in str(value))
    return html.escape(text, quote=True)


def t(zh, en):
    return f'<span lang="zh-CN">{esc(zh)}</span><span lang="en">{esc(en)}</span>'


WHY = {
    "item": ("这个编号在《僵尸毁灭工程》官方公告里。事件涉及 Build 42，目录可能只是残留。",
             "Project Zomboid listed this item in its Build 42 warning. A leftover folder alone cannot show you ran it.", "apr"),
    "digest": ("文件的 MD5 与恶意壁纸调查公开的记录一致。先别运行，交给更新过的安全软件复查。",
               "The MD5 matches a file in Kaspersky’s wallpaper investigation. Leave it closed and scan with up-to-date security software.", "jun"),
    "trace": ("在假红信调查提到的位置发现了同名文件。先不要用这台电脑登录或付款。",
              "A file exists at a location named in the fake Steam alert investigation. Avoid signing in or paying on this PC until you’ve checked it.", "dec"),
    "name": ("与假红信调查中的文件同名。名字可能碰巧相同，先核对来源和更新说明。",
             "The name appears in the fake Steam alert report. Names can coincide. Check the source and release notes.", "dec"),
    "launcher": ("这种文件可以启动程序或打开链接。先查模组说明，别双击试跑。",
                 "This type of file can run a program or open a link. Read the mod notes before opening anything.", None),
    "disguise": ("文件名容易让人误认类型，或者开头的字节和后缀对不上。先核对实际用途。",
                 "The name could be misleading, or the opening bytes don’t fit the extension. Check what the file is for.", None),
    "direction": ("路径里有会改变文字显示方向的字符，已转成可见编码。",
                  "The path contains text direction controls. They are shown as escaped characters.", None),
    "new_code": ("上次没有这个程序或脚本。看看更新说明有没有提到它。",
                 "This code file wasn’t here last time. Was it mentioned in the update?", None),
    "changed_code": ("和上次相比，文件内容变了。正常更新也会这样。",
                     "Its contents changed since your last check. A regular update could explain this.", None),
    "removed_code": ("上次有这个代码文件，这次没找到。可能是作者改名、删除或移除了整个模组。",
                     "This code file is gone. It may have been renamed or removed along with the mod.", None),
}
GAPS = {
    "trace": ("没能核对指定位置", "Optional location unavailable"),
    "read": ("读取失败或读取时文件有变化", "Unreadable or changed while reading"),
    "unstable": ("检查时目录有变化", "Directory changed during the check"),
    "special": ("非常规文件", "Special file"),
    "layout": ("目录结构不符合工坊惯例", "Unexpected folder layout"),
    "size": ("超过单个文件或总读取上限", "File or total byte limit"),
    "depth": ("目录层级太深或路径太长", "Depth or path limit"),
    "hardlink": ("跳过了多重硬链接", "Skipped a hard-linked file"),
    "link": ("跳过了链接或重解析点", "Skipped a link or reparse point"),
    "nodes": ("目录项过多，已停止继续读取", "Entry limit reached"),
    "finding_limit": ("线索过多，报告仅列出一部分", "Signal limit reached"),
    "empty": ("没有读到模组文件，请检查所选位置", "No mod files read. Check your folder selection"),
}
CHANGES = {"added": ("新增", "Added"), "modified": ("变更", "Changed"), "removed": ("移除", "Removed")}
CATEGORIES = [("优先处理", "Check first"), ("核对来源", "Check the source"), ("回看更新", "Review changes")]
EXTRA = {"off": ("未检查", "Not checked"), "found": ("有同名文件", "File present"),
         "unreadable": ("无法核对", "Unavailable"), "no_match": ("未见该文件", "Not found")}

LOGO = """<svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true">
<rect width="36" height="36" rx="11" fill="#193e43"/>
<g fill="none" stroke-linejoin="round" stroke-linecap="round" stroke-width="2.3">
<path stroke="#a7f4c4" d="m7 13 11-6 11 6-11 6Z"/><path stroke="#a7f4c4" d="m7 18 11 6 11-6"/>
<path stroke="white" d="m7 23 11 6 11-6"/></g></svg>"""
STYLE = """
*{box-sizing:border-box}html{background:#f4f6f7;color:#1c3037;font:15px/1.6 'Segoe UI','Microsoft YaHei',sans-serif}
body{margin:0}body:not(:target) [lang=en],body:target [lang=zh-CN]{display:none}
main,nav,footer{max-width:1180px;width:92%;margin:auto}header{background:#fff;border-bottom:1px solid #dee5e6}
nav,.brand,.row,.cap,.chip,.meta,.cell{display:flex;align-items:center;gap:10px}
nav,.row,.cap,footer,.cell{justify-content:space-between}nav{height:73px}.brand{font-size:19px;letter-spacing:-.55px}
.meta{font-size:13px;color:#536773;gap:18px}a{color:#176465;text-underline-offset:3px}
.meta a{border:1px solid #d8e1e3;padding:4px 12px;border-radius:8px;text-decoration:none;color:#25494e;font-weight:600}
.hero{padding:35px 0 25px}.chip{display:inline-flex;font-size:12px;font-weight:650;color:#205c53;background:#e0efe8;border-radius:6px;padding:4px 10px}
.chip:before{content:'';width:7px;height:7px;border-radius:100%;background:#288573}
.demo{background:#e8e6fc;color:#514991}.demo:before{background:#7166c4}.gap{background:#ffebda;color:#92401a}.gap:before{background:#e27b4f}
h1{margin:10px 0 2px;font-size:clamp(26px,3.1vw,38px);letter-spacing:-1.1px;line-height:1.35}p{margin:8px 0}
.muted,.meta,.text,footer{color:#5b6a74}.numbers{display:grid;grid-template-columns:repeat(4,1fr);background:#193c43;color:white;border-radius:16px;padding:24px 0}
.num{padding:0 26px;border-right:1px solid #ffffff2b}.num:last-child{border:none}.num span{font-size:13px;color:#c7dbdc}
.num strong{display:block;font-size:32px;letter-spacing:-.8px;line-height:1.32;font-variant-numeric:tabular-nums}
.num:last-child strong{color:#aff1c8}.columns{display:grid;grid-template-columns:minmax(0,2.15fr) minmax(283px,1fr);gap:25px;align-items:start;margin:27px 0}
.panel,.notice{background:white;border:1px solid #dce3e5;border-radius:15px;margin:0 0 18px;overflow:hidden}
.cap,.pad{padding:18px 22px}.cap{border-bottom:1px solid #e1e7e9}.cap b{font-size:18px;letter-spacing:-.3px}
.chip,.small,.tag,code{font-size:13px}.small{color:#647783}
.entry{padding:20px 22px;border-top:1px solid #e7ecee}.cap+.entry{border:none}
h2,h3{margin:0;font-size:17px}h3{overflow-wrap:anywhere;line-height:1.4}
.tag{display:inline-block;border-radius:6px;padding:3px 9px;font-weight:620;background:#fff0d7;color:#8b5006}
.l0{background:#ffdfdf;color:#991e30}.l2{background:#e5eefe;color:#365a99}
.entry h3{font-family:Consolas,ui-monospace,monospace;font-size:17px;margin:10px 0 1px;direction:ltr;unicode-bidi:isolate}
code{display:block;overflow-wrap:anywhere;word-break:break-word;unicode-bidi:isolate;color:#566b72;font-family:Consolas,monospace;direction:ltr}
.text{font-size:14px;margin:9px 0 0}.note{background:#e5f1ec;border-color:#cfe3da}
.note p{font-size:14px;line-height:1.8;margin:10px 0 0;color:#28564d}aside .panel p{font-size:14px}
.cell{padding:9px 0;font-size:13px;border-bottom:1px solid #e8ecef;gap:8px}.cell:last-child{border:none}.cell strong{text-align:right}
.cell code{flex:1;text-align:left}.cell .tag{font-size:12px}.pad h2{margin-bottom:8px}
details summary{cursor:pointer;font-size:15px;font-weight:650}details[open] summary{margin-bottom:12px}
.warn{background:#fff2e5;border:1px solid #efd3bd;margin-top:20px;color:#873625}
footer{display:flex;gap:12px;flex-wrap:wrap;border-top:1px solid #dce3e5;padding:18px 0 36px;font-size:13px}
@media(max-width:800px){.columns{grid-template-columns:1fr;gap:0}.num{padding:0 15px}.hero{padding-top:24px}.meta>span{display:none}}
@media(max-width:560px){nav{height:64px}.brand{font-size:17px}.numbers{grid-template-columns:1fr 1fr;padding:17px 0;row-gap:16px}
.num:nth-child(2){border:none}.num strong{font-size:25px}.cap,.pad,.entry{padding:16px}.cap b{font-size:16px}.row{flex-wrap:wrap}
.hero{padding-bottom:18px}.columns{margin-top:18px}.chip,.small,.tag{font-size:12px}code{font-size:12px}.entry h3{font-size:15px}}
@media print{.panel,.numbers,.entry{break-inside:avoid}.numbers{background:white;color:#122}.num span,.num:last-child strong{color:#123}.columns{display:block}}
"""


def link(source, label):
    return f'<a href="{esc(ref.SOURCES[source])}" rel="noopener noreferrer" target="_blank">{label}</a>'


def cell(left, right):
    return f'<div class="cell">{left}<strong>{right}</strong></div>'


def entry(path, hits, data):
    level = hits[0]["level"]
    tag = f'<span class="tag l{level}">{t(*CATEGORIES[level])}</span>'
    change = data["changes"].get(path)
    if change:
        tag += " " + t(*CHANGES[change])
    parts = path.split("/")
    if parts[0].isascii() and parts[0].isdigit():
        ids = f'App {esc(parts[0])} &nbsp;·&nbsp; ID {esc(parts[1])}'
    else:
        ids = t("附加检查", "Optional check")
    result = [f'<article class="entry"><div class="row"><div>{tag}</div><span class="small">{ids}</span></div>',
              f'<h3>{esc(parts[-1])}</h3><code>{esc(path)}</code>']
    reasons = {hit["reason"] for hit in hits}
    for hit in hits:
        reason = hit["reason"]
        if reason == "new_code" and ("launcher" in reasons or "disguise" in reasons):
            continue  # Already labelled "Added" above.
        zh, en, source = WHY[reason]
        more = " " + link(source, t("看原公告", "Source")) if source else ""
        result.append(f'<p class="text">{t(zh, en)}{more}</p>')
    fact = data["files"].get(path)
    if fact:
        result.append(f'<details><summary class="small">{t("查看文件指纹", "File fingerprints")}</summary>')
        result.append(f'<code>SHA-256 · {esc(fact["sha256"])}</code>')
        if "matched_md5" in fact:
            result.append(f'<code>MD5 · {esc(fact["matched_md5"])}</code>')
        result.append("</details>")
    return "".join(result) + "</article>"


def render(data):
    groups = {}
    for hit in data["findings"]:
        groups.setdefault(hit["path"], []).append(hit)
    n = len(groups)
    gaps, changes = data["gaps"], data["changes"]
    sha = base64.b64encode(hashlib.sha256(STYLE.encode()).digest()).decode()
    policy = (f"default-src 'none'; style-src 'sha256-{sha}'; img-src data:; "
              "base-uri 'none'; form-action 'none'; connect-src 'none'; script-src 'none'")
    badge = '<span class="chip demo">' + t("模拟数据 · 仅供演示", "Demo · synthetic files") + "</span>" if data["demo"] else ""
    badge += ' <span class="chip gap">' + t("部分未检查", "Incomplete check") + "</span>" if gaps else ""
    badge += ' <span class="chip">' + (t("与上次对比", "Compared with a snapshot") if data["compared"]
                                       else t("单次检查", "Single check")) + "</span>"
    if n:
        headline = t(f"有 {n:,} 处值得看一眼", f"{n:,} " + ("thing to check" if n == 1 else "things to check"))
    elif gaps:
        headline = t("还有地方没能查到", "Some files couldn’t be checked")
    else:
        headline = t("已读文件未命中这些规则", "No matches in the files read")
    intro = t("先看文件属于哪个模组，再对照更新说明。这里的线索不能单独证明中毒或安全。",
              "Start with the item ID and the author’s update notes. These checks can’t prove infection or rule it out.")
    parts = [f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{policy}"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Workshop Check · 工坊文件检查</title><link rel="icon" href="data:,"><style>{STYLE}</style></head>
<body id="en"><header id="zh"><nav><b class="brand">{LOGO}Workshop Check</b>
<div class="meta">{t("本地报告 · 只读", "Local report · read only")}
<a lang="zh-CN" href="#en">English</a><a lang="en" href="#zh">中文</a></div></nav></header>
<main><section class="hero">{badge}<h1>{headline}</h1><p class="muted">{intro}</p></section>
<section class="numbers">"""]
    for label, value in [
        (t("工坊条目", "Workshop items"), len(data["items"])),
        (t("已读文件", "Files read"), len(data["files"])),
        (t("可能含代码的文件", "Possible code files"), data["sizes"]["code"]),
        (t("有变动的路径", "Paths changed") if data["compared"] else t("未解包检查", "Unopened archives"),
         len(changes) if data["compared"] else data["sizes"]["packed"]),
    ]:
        parts.append(f'<div class="num">{label}<strong>{value:,}</strong></div>')
    parts.append("</section>")
    overflow = t("只列出前面一部分，完整记录在 snapshot.json。", "Showing a selection. See snapshot.json for the full record.")
    if gaps:
        parts.append('<section class="panel pad warn"><h2>' + t(f"有 {len(gaps):,} 处缺口", f"Gaps in coverage · {len(gaps):,}") + "</h2>")
        parts.append(t("以下内容未核实。这份快照不能用于下次比较。", "These entries weren’t verified. Don’t use this snapshot as a baseline."))
        for item in gaps[:12]:
            parts.append(cell("<code>" + esc(item["path"]) + "</code>", t(*GAPS[item["reason"]])))
        if len(gaps) > 12:
            parts.append(overflow)
        parts.append("</section>")
    parts.append('<div class="columns"><div><section class="panel"><div class="cap"><b>' +
                 t("需要核对的地方", "What to check") + '</b><span class="small">' +
                 t("按优先级排列", "Highest priority first") + "</span></div>")
    if not groups:
        parts.append('<div class="pad">' + t("暂时没有需要列出的线索。新样本、压缩包内的文件和已经运行过的代码仍可能有风险。",
                                             "Nothing to list here. New threats, files inside archives and previously run code can still be a risk.") + "</div>")
    for path in list(groups)[:300]:
        parts.append(entry(path, groups[path], data))
    if n > 300:
        parts.append('<p class="pad">' + overflow + "</p>")
    parts.append("</section>")
    if data["compared"]:
        parts.append('<details class="panel pad"><summary>' + t("全部变动", "All changes") + f" · {len(changes):,}</summary>")
        for key, val in sorted(changes.items())[:500]:
            parts.append(cell("<code>" + esc(key) + "</code>", t(*CHANGES[val])))
        if len(changes) > 500:
            parts.append(overflow)
        if gaps:
            parts.append(t("有缺口时不应把缺失的记录当成删除。", "Missing records may reflect gaps rather than deletions."))
        parts.append("</details>")
    if data["sizes"]["code"]:
        parts.append('<details class="panel pad"><summary>' +
                     t("哪些文件可能含代码？", "Which files might contain code?") + '</summary>')
        parts.append('<p class="muted">' + t("根据后缀和文件开头判断。许多正常模组也有这些文件。",
                      "Based on file names and opening bytes. Many perfectly ordinary mods include these files.") + "</p>")
        paths = sorted(k for k, v in data["files"].items() if v["code"])
        for name in paths[:500]:
            parts.append(cell("<code>" + esc(name) + "</code>", f'{data["files"][name]["size"]:,} B'))
        if len(paths) > 500:
            parts.append(overflow)
        parts.append("</details>")
    parts.append('</div><aside><section class="panel note pad"><h2>' +
                 t("弹窗让你扫码付款？", "Asked to pay to unlock Steam?") + "</h2><p>" +
                 t("先退出 Steam，别扫码或付款。用可信设备单独打开官方客服，核对账号状态。",
                   "Close Steam. Don’t scan a code or send money. On a trusted device, open Steam Support directly to check your account.") +
                 "</p><p>" + link("help", t("打开 Steam 客服 ↗", "Visit Steam Support ↗")) + "</p></section>")
    parts.append('<section class="panel pad"><h2>' + t("这次查了什么", "What was checked") + "</h2>")
    if data["compared"]:
        counts = Counter(changes.values())
        parts.append(cell(t("新增 / 变更 / 移除", "New / changed / gone"),
                          " / ".join(str(counts[k]) if k != "removed" or not gaps else "—" for k in CHANGES)))
    parts.append(cell(t("未解包检查", "Unopened archives"), str(data["sizes"]["packed"])))
    parts.append(cell(t("客户端路径", "Steam client path"), t(*EXTRA[data["extra"]["client"]])))
    parts.append(cell(t("假红信相关路径", "Fake alert file path"), t(*EXTRA[data["extra"]["profile"]])))
    parts.append(cell(t("规则日期", "Rules dated"), esc(data["rules"])))
    parts.append('<p class="muted">' + t("只读本地文件。没有打开压缩包、检查进程或清除任何东西。",
                                     "Files were read locally. No archives were unpacked, no running processes inspected and nothing removed.") + "</p></section>")
    parts.append('<section class="panel pad"><h2>' + t("下次怎么比", "Next time") + "</h2><p>" +
                 t("先确认这份文件清单可信，再保留 snapshot.json。更新后选同一文件夹，用它比较内容变化。快照包含文件名，请妥善保管。",
                   "Keep snapshot.json from a run you trust. After an update, pick the same folder and compare it with that snapshot. The file includes names, so keep it private.") +
                 "</p></section></aside></div>")
    parts.append('</main><footer><span>Workshop Check · ' + esc(data["finished"]) + '</span>' +
                 t("独立项目，与 Valve 无隶属关系", "Independent project. Not affiliated with Valve.") +
                 "</footer></body></html>")
    return "".join(parts)
