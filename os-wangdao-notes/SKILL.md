---
name: os-wangdao-notes
description: 整理考研库中的王道操作系统笔记。适用于「整理 os 2.3.2」、操作系统课件转笔记和关键图核对。定位合讲与分卷 PDF，优先更新已有合并笔记。
metadata:
  agent_created: "true"
---

# 操作系统王道笔记整理

## 先确认资料和目标

默认库为 `$HOME/Desktop/obsidian/考研`。先用 `obsidian vault=考研 eval code='app.vault.adapter.getBasePath()'` 核对实际库，检查 `.obsidian` 和 `04 操作系统/AGENTS.md`，读完课程规范再操作。库移动或课程编号变化时，从已注册库中按课程名、规范和课件目录交叉定位。候选不唯一时先询问，不按失效路径新建目录。

以下路径相对 `04 操作系统/`。先读目标笔记、同章相邻笔记和已有图片，按磁盘内容判断进度。只读检查时不写库。整理时保留用户原文、链接和已有图片，不改源资料，不碰同步临时目录。

- 课件在 `王道操作系统/第X章 …/`，课程规范中旧称「王道课件」。笔记在 `笔记/第X章 …/`，教材在 `教材/`。按章号分别定位，沿用目标笔记目录的实际章名。
- 解析文件开头的节号，按完整数字段匹配，区分 2.1.3 与 2.1.30。检查 `+` 连接的合讲节号和 `_1`、`_2` 等分卷。例如 2.1.2 在 `2.1.1+2.1.2 进程的概念、组成、特征.pdf`，2.3.2 有软件和硬件两份 PDF。
- 同时检索文件名、正文标题和课件短链。已有合并笔记时只更新对应小节，例如 `笔记/第2章 进程与线程/2.3 同步与互斥.md` 下的 `## 2.3.2 实现临界区互斥的基本方法`，保留同级其他小节，列全来源。没有目标时沿用同章粒度，同主题分卷合写，独立主题按已有拆分惯例处理。
- 图片放在目标 Markdown 同级的 `assets/<笔记文件名去掉扩展名>/`，合并笔记共用该目录。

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

逐页核对图片中的代码并转写为代码块。保留状态转换、甘特图、地址变换、资源分配、PV 流程等关键示意。图片名用 `第2章-P007-主题.png`，多卷加入原节号和卷号，如 `第2章-2.3.2_1-P007-主题.png`。

## 笔记结构

独立笔记按下例排版。已有合并笔记只补小节，沿用现有标题层级和文件级元数据。

```markdown
---
title: X.Y.Z 节标题            # 与文件名一致
tags: [操作系统, 王道, 章名, 核心概念1, 核心概念2]   # 4~6 个
---

# X.Y.Z 节标题

> [!info] 整理范围
> 本笔记依据 [[2.1.3 进程的状态与转换.pdf|2.1.3 进程的状态与转换]] 整理。

## 一、…（二级标题用「一、二、三」）
### 1. …（三级标题用阿拉伯数字）
```

- 重点用 `<font color="#ff0000">…</font>`，**克制使用**。
- callout：`[!important]` 易混/必考、`[!note]` 补充、`[!warning]` 易错、`[!summary]` 本节结论、`[!tip]` 一句话记忆。
- 图片引用 `![[文件名.png|700]]`；课件和图片均用最短可唯一解析的短链。
- 算法类必须保留步骤 / 计算过程 / 最终结果，按原题顺序逐步呈现，性能比较用表格。
- 内容以**课件为主**：只做转写 + 排版性归纳，不扩写背景、不新增考点。教材只用来核对术语和补一句简短的差异说明。
- 术语冲突时以课件为准，差异用 `[!note]` 点一句（例：Swap 指令课件用 `old`、复习指导用 `key`）。

## 收尾自查

1. 对照原材料和课程规范，检查标题层级、公式、关键图、计算步骤与原文保留情况。核对每处 `![[图片|宽度]]`，去掉宽度或别名后检查真实文件及图片可解码性。已有未引用图片只报告，不清理。
2. 用 `obsidian vault=考研 read path="库内相对路径"` 核实正文。通过 CLI 的 `eval` 获取 `app.metadataCache.getFileCache(file)`，遍历 links 和 embeds，用 `app.metadataCache.getFirstLinkpathDest(item.link, file.path)` 对照预期目标路径，避免同名误链。可用 `pandoc -f markdown+wikilinks_title_after_pipe -t html "$NOTE"` 离线核对标题、表格和图片数量（NOTE 为笔记的实际路径），链接归属以 Obsidian 解析为准，不用界面截图或滚动。CLI 不可用时明确说明仅完成的文件和离线检查。
3. 汇报实际笔记位置、课件覆盖、图片数量与未解决问题。只读任务不生成笔记或往库中写图。
