---
name: iterm2-themes
description: 为 iTerm2 生成、校验、预览配色方案。当用户说「给 iTerm 换配色」「做几套终端配色」「这个配色能不能看清」「iTerm 主题 / 配色 / 颜色方案」时使用。覆盖 plist 结构解析、内置默认模板 diff、WCAG 对比度校验、CIE76 色差去重、保色相明度自动修正、headless 渲染验证、一键写回 profile。
metadata:
  agent_created: true
---

# iTerm2 配色方案工坊

## 0. 配置文件在哪

| 用途 | 路径 |
|---|---|
| 全部偏好（含 profile 颜色） | `~/Library/Preferences/com.googlecode.iterm2.plist` |
| 内置默认 profile 模板（用于 diff） | `/Applications/iTerm.app/Contents/Resources/DefaultBookmark.plist` |
| 内置配色预设（反查主题名） | `/Applications/iTerm.app/Contents/Resources/ColorPresets.plist` |
| 版本号 | `~/Library/Application Support/iTerm2/version.txt` |
| 数据目录（DynamicProfiles / Scripts / SavedState） | `~/Library/Application Support/iTerm2/` |

**不要用 `defaults read`。** 一个 profile 有 130+ 个键、16 个 ANSI 色、Dark/Light 两套变体，输出上千行，读完也不知道改了什么。用 `plistlib` 解析后再筛选。

配色相关的键名是 `Ansi 0 Color` … `Ansi 15 Color`、`Background Color`、`Foreground Color`、`Cursor Color`、`Cursor Text Color`、`Bold Color`、`Selection Color`、`Selected Text Color`、`Link Color`、`Badge Color`、`Cursor Guide Color`。每个键都可能有三份：基础版、`(Dark)`、`(Light)`。

注意拼写是 `Ansi` 不是 `ANSI` —— 写错的话 iTerm2 读不到，而且不报错，只是配色不生效。

## 1. 判断「哪些是真被改过的」

拿 `DefaultBookmark.plist` 逐键 diff。它是内置默认模板，**键不全**（缺的键走 iTerm2 硬编码默认），所以 diff 结果要读成「明确写出来的差异」，缺失项不等于默认值。

反查配色方案名：把 profile 的 16 色 + bg/fg/cursor 拿去匹配 `ColorPresets.plist`。**必须同时比 base / (Dark) / (Light) 三套键** —— 只比 (Dark) 会让 Regular 和 Smoooooth 同时 100% 命中，需要再对比 `Badge Color` 和 `Cursor Guide Color` 才能区分。

## 2. 三条硬约束（必须由脚本强制，不能靠眼睛）

### 2.1 对比度 ≥ 4.5:1（WCAG 2.1 AA 正文）

ANSI 0（黑）和 ANSI 8（亮黑）豁免 —— 它们按设计贴合背景。

### 2.2 同色相的两个版本不能重合（CIE76 色差）

**亮度对比度测不出色相差异**，必须补色差。踩过的坑：浅色主题初版 ANSI 3 与 ANSI 11 色差 **0.0**（完全相同），只有色差检测能发现；亮度对比度检查完全放行。

判读：dE < 1 人眼不可辨，< 12 视觉接近，> 11 明显不同。同一色相的常规版与亮色版（如 ANSI 1 与 ANSI 9）天然接近，目标取 dE ≥ 14。

### 2.3 自动修正：保色相调明度，且「刚好达标」

**不是最大化差异。** 最大化会把颜色一路推到纯黑或纯白 —— 这是实际踩过的坑，第一次实现时 30 个颜色全被推成黑白。

正确做法：固定 H、S，只动 L，二分搜索**刚好吃到达标**的位置。

方向由背景亮度唯一决定，这样调整**只会抬高对比度，永远不会把已达标的颜色推出标准**：

- 深色背景 → 只能往亮推
- 浅色背景 → 只能往暗推

浅色主题里还有个结构性矛盾：ANSI 8–15（亮色版）在浅底上没法更亮。主流做法（One Light、Solarized Light）是让亮色版**更深** —— 语义上仍然一致（都是「更强视觉权重」）。所以浅色主题统一调亮色版压暗，深色主题统一调亮色版提亮。

## 3. 验证：不要靠肉眼

### 3.1 内嵌 JS 必须过 `node --check`

内联的配色脚本少一个引号，浏览器就是**整页白屏且不报可见错误**。踩过的坑：`['6,'16']` 漏了一个单引号，导致字符串 `'6,'` 把后面的 `16` 挤成裸数字；`repr()` 里 `['6,'16']` 和 `['6','16']` 视觉上几乎无法分辨，只有 `node --check` 和 hex dump 能定位。

生成脚本里直接内置校验，失败就中止：

```python
r = subprocess.run([node, "--check", tmp], capture_output=True, text=True)
if r.returncode != 0:
    raise SystemExit("生成中止：内嵌 JS 语法校验失败")
```

定位这类错误：逐行累加前缀测 `node --check`，报错行号会**滞后**于真正的错误行（引号错位会让后续内容整体错乱），所以要配合逐字符补丁和 hex dump。

### 3.2 HTML 用 Chrome headless 截图确认

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --headless=new --no-sandbox --disable-gpu --disable-dev-shm-usage \
  --hide-scrollbars --virtual-time-budget=4000 \
  --window-size=900,1400 --screenshot=/tmp/x.png "file://$PWD/preview.html"
```

`--no-sandbox` 是必需的：环境本身在沙箱里，嵌套沙箱会初始化失败。`CVDisplayLinkCreateWithCGDisplay failed` 这类报错无害，可以忽略。

**截图文件大小是快速信号**：空白页约 30 KB，正常渲染 180 KB 以上。

让预览页支持 URL 参数（`?t=<theme>&v=dark|light`），这样能脚本化批量截图验证每个组合。

### 3.3 预览内容必须来自真实环境，不能手编颜色

抽象色块看不出问题，所以要跑真实输出片段：`git status --short`、`ls -la`、编译报错、`git diff --stat`。**但颜色必须来自真实环境变量，凭印象写会给出错误结论。**

踩过的坑：预览页把 `ls` 的目录名硬写成 ANSI 4（蓝），而 macOS 默认 `LSCOLORS=Gxfxcxdxbxegedabagacad` 的 `di=Gx` 是 **bold cyan（ANSI 14）**。用户天天用 `ls`，一眼就发现预览和终端对不上。

BSD `LSCOLORS` 解析规则：

- 每两位一组，字段顺序固定：`di ln so pi ex bd cd su sg tw ow`
- 颜色字母 `a`–`h` 是普通色（对应 ANSI 0–7），`A`–`H` 是加粗色（ANSI 8–15），`x` 表示不着色
- **普通文件没有对应字段，因此不该着色** —— 权限位、owner、size、日期在真实 `ls` 里都是前景色，只有文件名着色

读取方式：`zsh -ic 'printf "%s" "$LSCOLORS"'`。

其他场景的着色事实（不要凭想象）：

- gcc/clang/nvcc：`error` = bold red、`warning` = **bold magenta**（不是黄色）、`note` = bold cyan
- git：由 `color.*` 配置决定，默认值确定，可以放心用（`status` 的 `M` 红 / `A` 绿 / `??` 红；`diff` 的 `+` 绿 `-` 红）
- **Python `logging` 默认无颜色** —— 不要给日志编造颜色。要么照实写纯文本，要么明确使用某个有确定配色的库（如 loguru）并在页面上标注

### 3.4 验证写入结果用像素采样，不靠肉眼

用户反馈「和预览不一样」时，最快的定位方式是直接量：把截图交给 PIL，统计终端内容区的颜色频率，再和候选配色做距离比对。背景采样到 `#000000` 即可确认深色配色生效；采样到 `#A2FFFF` 就能确认某个 ANSI 槽位的值确实被用上了。这比反复问用户「你看到的是什么颜色」高效得多。

## 4. 落地：优先装成预设，而不是直接改 profile

**推荐**：装成 Color Preset，写进 plist 顶层的 `Custom Color Presets` 键：

```bash
python3 install_presets.py <主题名>    # 不带参数则列出已装预设
```

预设**可复用、可切换**，在 Settings → Profiles → Colors → Color Presets 里选一次就写进 profile。

**不推荐**：把颜色直接写进 profile（`apply_theme.py` 做的事）。它立即生效，但只要用户在 UI 里点一下别的预设就会被覆盖 —— 实际踩过：写入高对比之后，一次 UI 操作就被换成了内置的 Solarized Dark，用户回来问「怎么不一样」。这条路径只在「iTerm2 已退出、且需要立刻改默认 profile」时使用。

装预设**可以在 iTerm2 运行时进行**：`Custom Color Presets` 是按需读取的。但写入流程必须先用 `defaults export` 取**内存中的当前状态**再改、再 `defaults import` 写回 —— 直接改磁盘上的 plist 会冲掉 iTerm2 尚未落盘的改动。

判断「颜色键写对了没」：拿自定义预设和内置的 `ColorPresets.plist` 比键集。自定义的是超集（多 `Badge Color` / `Cursor Guide Color` / `Link Color`），缺少内置的键才是问题。

## 5. 踩坑清单

- **`npm install` 会把包装到 home。** `npm prefix` 在 cwd 没有 `package.json` 时会一路上溯到 `$HOME`，在 `~/` 建出 `package.json` 和 `node_modules/`。**任何临时装包都要显式 `--prefix <可控路径>`**。清理时用 `find -newermt` 按时间戳筛出本次新增的包，移入 `~/.Trash` 而非删除。
- **zsh 不做单词分割。** `for p in $VAR` 在 zsh 里只会迭代一次（整个字符串当一个值），必须用 `"${arr[@]}"` 或 `${=VAR}`。第一版清理脚本因此静默跳过了全部 30 个包。
- **检查是否有隐藏字符没用。** 引号错位时，最该做的是 dump 字节和逐字符索引对比，而不是继续推理。
- **iTerm2 的 `Dev Null Mode`** 键在官方文档里没有说明，属于内部选项。遇到时如实标注不确定，别编解释。
