# 构建 CK3 特质图鉴

## 从干净源码生成两份离线页面

下载 [v0.1.2 源码 ZIP](https://github.com/apo-so/ck3-trait-atlas/archive/refs/tags/v0.1.2.zip) 并解压，或从 GitHub 检出发行标签。以下命令都在仓库根目录执行。

```sh
git clone --branch v0.1.2 --depth 1 https://github.com/apo-so/ck3-trait-atlas.git
cd ck3-trait-atlas
python build.py
python tools/check.py
```

Windows 也可双击 `build.cmd`。构建与静态核验只用 Python 3.10+ 标准库和仓库内的数据，不读取游戏目录，不需要联网。可用 `python build.py --output out` 和 `python tools/check.py --dist out` 指定另一个输出目录。

| `dist/` 中的文件 | 用途 |
| --- | --- |
| `CK3-Trait-Atlas.html` | 轻量版，压缩 JSON 和 WebP，适合日常查阅 |
| `CK3-Trait-Atlas-full.html` | 完整版，直接嵌入 JSON 和压缩前的图鉴素材，便于检查内容 |
| `build-manifest.json` | 图鉴版本、游戏 Build、条目数、去重后的素材数、两版文件名、大小及 SHA-256 |
| `SHA256SUMS.txt` | 两份 HTML 与构建清单的 SHA-256 |

每份 HTML 都是独立文件，可单独复制到空文件夹使用。完整版保留的是图鉴使用的高画质素材，不包含原始 DDS、存档或游戏截图。游戏文件的读取步骤见[数据更新](DATA-UPDATES.md)。

## 哪些内容在哪里改

| 路径 | 作用 |
| --- | --- |
| `atlas.json` | 图鉴版本、游戏 Build、栏目计数与输出文件名 |
| `src/page.html`、`src/style.css`、`src/app.js` | 两版共用的页面、样式和交互逻辑 |
| `src/load-full.js`、`src/load-lite.js` | 加载内嵌 JSON 或解压轻量数据后启动同一页面 |
| `data/atlas.json`、`data/icons.json` | 可重建的条目、条件和素材索引 |
| `data/rules/` | 需要人工复核的规则、示例或素材登记 |
| `assets/full.json` | 以 Base64 保存的去重 WebP 素材 |
| `assets/webp.json`、`assets/codec.json` | 轻量 WebP 缓存及每对原图与压缩图的 SHA-256 |
| `tools/engine/` | 游戏脚本解析、简中本地化、数值和条件整理 |
| `tools/pipeline.py`、`tools/encode_art.py` | 生成、解包、素材校验与重新编码 |
| `tests/readings.json`、`tests/test_tools.py` | 页面内容断言、错误输入与可恢复更新测试 |

修改交互时只改一份共享源码。修改数值来源时，优先调整读取器或规则，再按更新流程重新取数。直接在 `dist/` 中改动的内容会在下一次构建时丢失。

## 完整版转轻量版

```sh
python tools/compact.py dist/CK3-Trait-Atlas-full.html -o work/compact.html
python tools/check.py work/compact.html
```

转换直接解包输入 HTML 中的数据与图像，按原图 SHA-256 查找并验证压缩缓存。普通重建沿用已固定的图像，因此无需浏览器。只接受本项目相同格式的完整版。添加或更换图像、强制重编码和浏览器测试时才需要下面的可选依赖。

```sh
python -m pip install -r requirements-tools.txt
python tools/compact.py dist/CK3-Trait-Atlas-full.html -o work/reencoded.html --reencode --channel chrome
```

默认使用本机 Chrome。已安装 Edge 可选 `--channel msedge`，也可先运行 `python -m playwright install chromium` 再选 `--channel chromium`。发布样本使用 Python 3.13.3 和 Pillow 12.3.0。不同 zlib 或浏览器编码器可能生成字节不同的压缩文件。核验发布文件请用同一发行页的 SHA-256，跨环境还应比对解包内容与实际页面。

从 v0.1.2 起，构建程序按当前数据的 `game_build` 填写页面页脚。旧版候选仍按原格式校验。

## 回归测试

```sh
python tools/check.py
python tests/test_tools.py
python tools/check_ui.py dist/CK3-Trait-Atlas.html
python tools/check_ui.py dist/CK3-Trait-Atlas-full.html
python tools/audit.py --smoke
python tools/audit.py
```

1. `check.py` 对照仓库数据，核对两版的条目、索引、图像、界面代码、清单与校验值。也支持单独指定一份 HTML。
2. `test_tools.py` 在临时目录中修改一个条目，验证安装、备份与压缩，同时测试缺失条目、损坏的图像、错误校验值、越界路径和并发修改。它不会修改真实项目数据。
3. `check_ui.py` 在 1440×1000 与 390×844 下离线打开实际文件，检查特质悬浮提示、观察者礼仪与旅行经验。浏览器报错、外部请求或页面横向越界都会使测试失败。
4. `audit.py` 默认逐个点击两版各 311 个条目，悬浮实际目录项，检查详情与提示，执行 71 组文本用例。最后逐条对照两版的页面摘要与交互结果。`--smoke` 只抽取每栏开头两项。可传入两个 HTML 路径核对下载件。

详细结果默认在 `work/reports/`，可用 `--reports 目录` 分开保留多轮报告。检查命令返回非零退出码时请先检查报错和对应条目。目录覆盖、数据一致和浏览器交互通过，仍不能证明每种存档组合的游戏内结算。`work/` 和 `dist/` 均由 Git 忽略。
