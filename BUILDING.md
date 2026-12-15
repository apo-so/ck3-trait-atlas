# 构建 CK3 特质图鉴

请用 Python 3.10 或更新版本。构建过程只使用标准库，无需联网或安装游戏。进入仓库根目录后，Windows 用户可以双击 `build.cmd`，也可以用命令行。

```sh
python build.py
python tools/check.py
```

生成的 `dist/CK3-Trait-Atlas.html` 可单独打开。`dist/build-manifest.json` 记录版本、文件大小、条目数及 SHA-256。`dist/SHA256SUMS.txt` 用于核对发布附件。`python build.py --output <目录>` 可指定其他输出目录。

## 哪些文件决定页面内容

| 文件 | 内容 |
| --- | --- |
| `atlas.json` | 游戏 Build、发行版本、输出文件名和预期条目数 |
| `src/page.html`、`src/style.css` | 页面和样式 |
| `src/app.js` | 本地数据加载、目录、悬浮、搜索和条件试算 |
| `data/atlas.json` | 本版条目、效果、前置条件及关联数据 |
| `data/icons.json`、`assets/webp.json` | 图标名到压缩资源的索引和去重后的 WebP 数据 |

构建脚本将当前版整理后的数据和资源封装成一个文件。更新游戏时，需要重新核对对应的原版定义、脚本数值、作用对象和简中本地化。此仓库不含完整游戏文件或通用的游戏数据提取器。

## 核对示例 · 冷静的礼仪效果

data/atlas.json 中 A.calm 记录特质本身的效果。reading.virtues 提供礼仪来源，reading.roman 保存 1066 年的场景读数。查看 src/app.js 中 newLedger、decision、finalVow。切换观察者礼仪只应改变相应评价，角色自身的虔诚由角色礼仪决定。多项来源不能重复累加同一份修正。

## 验证

`tools/check.py` 解压生成的 HTML 并逐项对比仓库数据、脚本、样式和图标映射。检查其他文件时可传入 HTML 路径。

可选的交互回归需要 Playwright 和浏览器。以下命令使用已安装的 Chrome，在断网浏览器上下文中分别检查桌面和窄屏。

```sh
python -m pip install playwright
python tools/check_ui.py --channel chrome
```

也可以用 `--channel msedge`，或安装 Playwright 的 Chromium 后用 `--channel chromium`。脚本接受一个 HTML 路径参数。

## 更新版本

1. 按原版标识核对变化的条目、通用修正、下游调用与显示文案。维护同一对象的条件分支和旧名称检索。
2. 更新数据、相关视图、回归用例和 `atlas.json` 中的版本与计数。游戏版本号需与 `data/atlas.json` 内的 build 保持一致。
3. 重新构建并跑数据检查和界面回归。把 HTML 单独移到空目录离线打开，复测本次变化及原有条件。
4. 发布相同构建生成的 HTML、清单和校验值。下载文件时请按对应版本的校验值核对。不同 Python 或压缩库版本可能改变打包字节。

本版发行构建使用 Python 3.13.3 和 zlib 1.3.1。
