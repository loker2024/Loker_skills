---
name: computer-network-notes
description: 整理考研库中的湖科大高军《计算机网络》笔记。适用于「整理湖科大计网 2.1」、已确认来源的计网多节整理和图片核对。区分王道与湖科大课件，按节匹配 PDF、笔记和插图。
metadata:
  agent_created: "true"
---

# 湖科大计网笔记整理

## 先确认资料和目标

默认库为 `$HOME/Desktop/obsidian/考研`。先用 `obsidian vault=考研 eval code='app.vault.adapter.getBasePath()'` 核对实际库，检查 `.obsidian` 和 `05 计算机网络/AGENTS.md`，读完课程规范再操作。库移动或课程编号变化时，从已注册库中按课程名、规范和课件目录交叉定位。候选不唯一时先询问，不按失效路径新建目录。

以下路径相对 `05 计算机网络/`。先读目标笔记、同章相邻笔记和已有图片，按磁盘内容判断进度。只读检查时不写库。整理时保留用户原文、链接和已有图片，不改源资料，不碰同步临时目录。

- 湖科大课件在 `湖科大计网/第X章 …/`，对应 `笔记/湖科大/第X章/`。教材在 `教材/`，只用来核对术语。王道计网另有 `王道计网/` 和 `笔记/王道/`，禁止混用。来源不明且两套都匹配时先根据上下文和目标文件判定，仍有歧义再询问。
- 例如 2.1 对应 `湖科大计网/第2章 物理层/2.1 物理层概述.pdf` 和 `笔记/湖科大/第2章/2-1 物理层概述.md`。图片在笔记同级的 `assets/2-1 物理层概述/`。
- 按文件名开头的完整节号匹配，2.1 不匹配 2.10。区分整章 PDF、3.2 总览和 3.2.1 子节。同号多卷（如 3.2.3）按卷号逐一核对。先查标题、别名和已有文件，沿用同章粒度，新建时一般每节一篇，文件名将节号中的点换成连字符。

## 课件提取和预览

在工作区运行。先以实际文件设置 `PDF` 和独立的临时目录 `OUT`，例如用 `OUT=$(mktemp -d)`。验证解释器能导入依赖，缺失时优先找已有环境，不做全局安装。

```bash
PY="$HOME/.workbuddy/binaries/python/envs/default/bin/python"
"$PY" -B - "$PDF" "$OUT" <<'PYTHON'
from pathlib import Path
import sys
import pymupdf
from PIL import Image

with pymupdf.open(sys.argv[1]) as doc:
    for i, page in enumerate(doc, 1):
        print(i, page.get_text())
        pix = page.get_pixmap(dpi=144, colorspace=pymupdf.csRGB, alpha=False)
        image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        image.thumbnail((1280, 960))
        image.save(Path(sys.argv[2]) / f"P{i:03d}.jpg", quality=85)
PYTHON
```

逐页检查 PDF 预览，文字层仅作索引。整理时用 `doc[页码 - 1].get_pixmap(dpi=144).save(目标PNG路径)` 从原 PDF 导出需要的高清图，优先复用已有图片。检查同名文件和库内重名，避免覆盖或误链。保留难用文字表达的图表，图文混合页同时转写文字。纯文字和可完整转写的表格用 Markdown。无关键图时说明原因。

湖科大课件的正文常在图片中。保留拓扑、协议栈、帧格式、时序、波形和转发过程等关键图。视频占位需目视确认，避免误删深色图。重复页保留信息完整的一张。图片沿用 `第二章-P011-光纤结构.png` 格式，按 PDF 实际页码命名，引用如 `![[第二章-P011-光纤结构.png]]`，重名时加最短可区分路径。

## 笔记结构

参考同章已完成的姊妹篇（如 `第1章/1-2 因特网概述.md`、`第2章/2-3 传输方式.md`）：

```markdown
---
title: 物理层概述
aliases:
  - 2.1 物理层概述
tags:
  - 计算机网络
  - 湖科大计网
  - 第2章
source: 湖南科技大学《计算机网络》2.1 物理层概述
---

# 2.1 物理层概述

## 一、…（二级标题用「一、二、三」）
### 1. …（三级标题用阿拉伯数字）
```

- 重点用 `<font color="#ff0000">…</font>`，**克制使用**（术语首现、关键结论）。
- callout：`[!note]` 易混/补充、`[!success]-` 真题答案解析（可折叠）、`[!summary]` 本节要点、`[!note]-` 知识点回顾挂图。
- 课件里的 **408 真题必须完整保留**（题干、选项、答案、解析）。
- 内容以**课件为主**：只做转写 + 排版性归纳，**不扩写背景、不新增考点**。术语用课件原话（例：课件说「传输媒体」就不要写成「传输介质」）。
- 结尾按样板收一个简短的对比/总结表格，但课件本身没有则不强加。

多节任务按节分开核对课件、笔记和图片。并行时明确各自的输入、输出路径及验收范围，避免同时编辑同一文件。逐节回查实际文件和正文，补齐中断部分。

## 收尾自查

1. 对照原材料和课程规范，检查标题层级、公式、关键图、计算步骤与原文保留情况。核对每处 `![[图片|宽度]]`，去掉宽度或别名后检查真实文件及图片可解码性。已有未引用图片只报告，不清理。
2. 用 `obsidian vault=考研 read path="库内相对路径"` 核实正文。通过 CLI 的 `eval` 获取 `app.metadataCache.getFileCache(file)`，遍历 links 和 embeds，用 `app.metadataCache.getFirstLinkpathDest(item.link, file.path)` 对照预期目标路径，避免同名误链。可用 `pandoc -f markdown+wikilinks_title_after_pipe -t html "$NOTE"` 离线核对标题、表格和图片数量（NOTE 为笔记的实际路径），链接归属以 Obsidian 解析为准，不用界面截图或滚动。CLI 不可用时明确说明仅完成的文件和离线检查。
3. 汇报实际笔记位置、课件覆盖、图片数量与未解决问题。只读任务不生成笔记或往库中写图。
