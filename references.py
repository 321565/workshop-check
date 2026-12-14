"""Offline references. No sample files, binaries, update service or reputation API."""

RULESET = "2026-12-15"
BIDI = frozenset("\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
SOURCES = {
    "dec": "https://huorong.cn/document/tech/vir_report/2113",
    "jun": "https://securelist.com/dozens-of-malicious-wallpapers-found-on-steam-workshop/120186/",
    "apr": "https://store.steampowered.com/news/posts/?enddate=1775663915&feed=steam_community_announcements",
    "help": "https://help.steampowered.com/",
}

# Huorong, Dec 2026. These names alone are weak evidence. The last two
# *locations* are only checked on request, outside the Workshop scan.
NAMES = frozenset({"metrolineextensions.dll", "steamalertcore.dat", "steamalertcore.dll"})
CLIENT_TRACE = ("steam_real.exe",)
PROFILE_TRACE = ("SteamAlertDemo", "Application Frame Host.exe")

# Project Zomboid, April 8, Build 42. Match (app, item), not title or author.
ZOMBOID_APP = "108600"
ZOMBOID_IDS = frozenset("""
3681934105 3681810963 3681765529 3681764942
3681756112 3681755051 3681719339 3681718339
3681477980 3681476976 3681339955 3681335952
3681334251 3680972796
""".split())

# Securelist, June 16. The publisher listed MD5, not SHA-256. Never treat
# absence from this short list or an MD5 result as a clean bill of health.
WALLPAPER_MD5 = frozenset("""
95856f2ce428c728d9781d3296558068
af080780cca2acd1d082ce01e7cc346a
c133c3dd9f7d6934598025047df41abf
d1693bbff456ae8fa3360446706df6da
8c2cc585ad8a13a72a704c0fda0c9854
b9fa763a53da3eea742d0f3c845a8c09
ded08ae5df7f1b12e5fdb767dbbed0b1
20965254e29104986e11939decd39549
18dedc0009f0927cba6425c84cce9883
0f4f01c6d495abb37403072dd017ce8d
5620f01284329f561b1839a36be55355
fe1f6485013cd5e6d5cf718049b0b8d6
74414ed4b63aadec039b603c32762b80
""".split())

LAUNCHERS = frozenset("""
.exe .com .scr .lnk .pif .bat .cmd .ps1 .psm1 .psd1 .vbs .vbe .wsf .wsh
.hta .msi .msp .reg .url .desktop .appref-ms .jse .sh .command
""".split())
COMPONENTS = frozenset("""
.dll .so .dylib .asi .jar .class .lua .luac .js .cjs .mjs .jsx .ts .py
.pyw .pyd .rpy .cs .csx .wasm .gd .gdc .rb .nut .amxx .smx .node
""".split())
CONTAINERS = frozenset("""
.zip .7z .rar .jar .pak .vpk .bundle .assets .gz .tar .xz .bz2 .rpa .pck
""".split())
MEDIA = frozenset("""
.png .jpg .jpeg .bmp .gif .webp .svg .dds .mp3 .wav .ogg .flac .mp4 .mov
.txt .md .pdf .json .xml .ini
""".split())

# Order within a section is stable and machine-readable. Keep reasons separate
# from recommendations so a name match cannot become a "confirmed infection".
LEVELS = {
    "digest": 0, "item": 0, "trace": 0,
    "name": 1, "launcher": 1, "disguise": 1, "direction": 1,
    "new_code": 2, "changed_code": 2, "removed_code": 2,
}
