# Workshop Check

[打开演示报告](https://321565.github.io/workshop-check/) · [Try the sample report](https://321565.github.io/workshop-check/#en) · [中文](#中文) · [English](#english)

**昨晚还好好的模组，今天更新后多了什么？**  
What did that Steam Workshop update change? Trace new files back to the mod they came from before you play.

## 中文

假设你订阅了一个汉化包。今天更新后，除了翻译文件，目录里还多了个 `cover.png.exe`。你可能想先弄明白两件事。它属于哪个模组？上次玩的时候就有吗？

Workshop Check 会把工坊编号、文件位置和变化放在一起。第一次用，可以看看目录里有哪些程序和脚本。以后拿上一次的记录来比，就能看到这次新增、改动和移除了什么。

![演示报告，4 个需要核对的位置中有一个双后缀文件](preview-zh.jpg)

### 先试一下

只想看看效果？[打开演示报告](https://321565.github.io/workshop-check/)，展开「全部变动」。里面有五处变化，四处需要留意。剩下的那一处是正常的翻译修改。页面只展示模拟文件，不会读取你的电脑。

想用自己的电脑跑一遍，按这三步来。

1. 在 GitHub 点 **Code → Download ZIP**，解压到工坊目录之外。需要 Python 3.10 或更新版本，无需安装第三方包。
2. Windows 上双击 `start.pyw`。如果系统没有关联这个后缀，可以在解压目录运行 `py -3 start.pyw`。窗口需要 Tk。
3. 点 **只看演示**，选一个文件夹放报告，再点 **打开报告**。演示只用临时创建的普通文本，不需要装 Steam。

演示中的工坊编号和文件内容都是虚构的，和真实作者无关。

### 检查自己的模组

先等工坊更新结束，关掉游戏。选游戏库里的 `steamapps/workshop/content`，也可以只选下面的某个游戏或模组编号目录。把报告存在工坊外面，点击 **开始检查**。

- **第一次**先看来源。许多模组本身就带 DLL 或 Lua 文件。检查说明和作者的更新记录，别靠双击可疑文件来确认用途。
- **下次更新后**选同一个目录，再选之前保留的 `snapshot.json`。工具会比较文件内容，大小和日期没变也能看出差异。只用你检查过并信任的旧记录作比较。
- **有缺口时**报告会写明原因。读不到的文件不会被当成已删除。有缺口的报告不能作为下一次比较的起点。
- **担心假红信时**可另选 Steam 客户端目录，并勾选 Windows 的附加检查。它们只查看调查提到的两个具体位置是否有同名文件，不会遍历你的个人目录。

**如果弹窗要求扫码、付款解封或付手续费退款，先退出客户端。** 别点弹窗里的链接。用可信设备自己打开 [Steam 客服](https://help.steampowered.com/zh-cn/)，并用更新过的安全软件排查电脑。[火绒调查](https://huorong.cn/document/tech/vir_report/2113)记录了这类假冒提示。

这个工具不会替你删文件、退订、启动游戏或修复已经受影响的系统。没命中也不能保证安全。报告里有相对路径、工坊编号和文件指纹，建议留在自己电脑上。

## English

You installed a translation mod. The next update brings new dialogue and a file called `cover.png.exe`. Which mod put it there? Was it there yesterday?

Workshop Check groups each finding by game, Workshop item and file path. On your first run you can see which files look like programs or scripts. Keep a snapshot you trust and the next report will show what arrived, changed or disappeared.

![Sample report with a new double extension and a separate file name match](preview.jpg)

### Try it without Steam

[Open the sample report](https://321565.github.io/workshop-check/#en) and expand **All changes**. The online example only shows fictional files. It has no access to your game library.

Download the ZIP from the **Code** menu and extract it outside your game library. Use Python 3.10 or later. The optional window uses Tk. There are no packages to install.

Run `python start.pyw`, pick **English**, then **Try a demo**. Choose a place to save the report and click **View report**. The demo writes harmless text fixtures to a temporary folder. Its IDs are examples.

The screenshot shows five changes but only four things to check. The translation edit is still there under **All changes**. An ordinary DLL update can be legitimate too. Look at the author’s notes before drawing conclusions.

### Check a library

Wait for Steam to finish updating, close the game, then select `steamapps/workshop/content` or a numbered game or item folder beneath it. Save the results somewhere else. If you have a previous `snapshot.json` from the same folder, select it before starting.

Open `report.html` to see what deserves attention. Keep the JSON private. It contains relative file names, item IDs, content fingerprints and a digest of the selected location. A snapshot records what was present when you ran the tool. It cannot tell you whether those files were trustworthy.

**An alert asking you to pay to unlock Steam?** Close the client. On a trusted device, go directly to [Steam Support](https://help.steampowered.com/). Avoid payment QR codes or links in the alert. Use current security software to check the computer. See [Valve’s scam guidance](https://help.steampowered.com/en/faqs/view/3195-9FFB-BA06-F25B).

### Command line

From the project directory, using a new output folder each time (replace the example path with yours).

```sh
python workshop_check.py --demo --out demo-report
python workshop_check.py "D:\SteamLibrary\steamapps\workshop\content" --out before
python workshop_check.py "D:\SteamLibrary\steamapps\workshop\content" --previous before/snapshot.json --out after
python -m unittest -v
```

Optional Windows checks are off by default. `--steam "C:\Program Files (x86)\Steam"` checks for one reported name next to `steam.exe`. `--local-alert` checks one specific location under LocalAppData. Neither searches the rest of your profile.

Exit codes are `0` for a completed check with no signals or a successful demo, `1` for findings, and `2` for an error or incomplete coverage. Always read the report if one was written. Findings can coexist with gaps.

### What the rules cover

| Evidence | What a match means |
| --- | --- |
| [Huorong, December 2026](https://huorong.cn/document/tech/vir_report/2113) | A name or optional location appeared in the fake Steam alert investigation. It may be a coincidence. No December file hashes are claimed here. |
| [Kaspersky Securelist, June 2026](https://securelist.com/dozens-of-malicious-wallpapers-found-on-steam-workshop/120186/) | The file matches one of 13 published MD5 values from a wallpaper campaign. MD5 is used only for these historical indicators. Snapshot comparisons use SHA-256. |
| [Project Zomboid, April 8, 2026](https://store.steampowered.com/news/posts/?enddate=1775663915&feed=steam_community_announcements) | A local folder matches one of 14 items in the Build 42 notice under game 108600. The folder does not prove you ran it. |

The rules are bundled in [references.py](references.py). The scanner does not fetch updates, run files, open archives, inspect processes, clean infections, or block Steam. External sources open only when you click a report link. A new threat may match nothing.

The scanner skips links, reparse points and hard-linked files. Limits include 1 GiB per file, 16 GiB in total, 150,000 entries and 48 levels. Use a smaller folder when a limit is reached. A scan is a walk through a live directory, so keep the folder still while it runs. If the PC is already compromised, results from that PC may be unreliable.

Personal project built with AI assistance. The screenshots and tests use synthetic files. Independent of Valve and the game studios.
