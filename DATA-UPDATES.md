# 从游戏文件更新特质图鉴

已确认的基线为《十字军之王 III》原版 1.21.2 Florin（Build 27406151），简体中文。图鉴工程版本为 `v0.1.2`。这两个版本号各自独立。直接重建已发布的数据请看[构建说明](BUILDING.md)，无需安装游戏。

## 本版复核要点

两版 `data/atlas.json` 除 `build` 以外一致。`proof` 仍记录 311 个特质、57 条经验轨道和 540 项条件。1066 年罗马礼的实机样本沿用既有记录，本轮没有另开存档重测。

## 1. 读取本机游戏

先完成一次仓库重建。更新需要本机原版游戏目录、简中本地化、图像和 Python 依赖。新增图像的压缩、交互回归默认使用 Chrome，也可传 `--channel msedge`。请在仓库根目录运行下列命令，将示例路径换成自己的安装目录。

```sh
python -m pip install -r requirements-tools.txt
python build.py
python tools/check.py
python tools/update.py --game "path/to/Crusader Kings III/game" --output work/review
```

- `--game` 可指向安装根或其中的 `game`。工具只读取原版目录，不启动游戏，不读存档或模组，也不改动安装文件。
- 默认从 Steam 的 `appmanifest_1158310.acf` 读取 Build。没有该文件时加 `--build 数字`，有清单但数字相冲突会报错。请用实际构建号。
- `--expect-same` 用于验证相同 Build 的条目及素材能否复现。更新到新版本时去掉它。`--reencode` 强制重新压缩全部图像。
- 每轮选择新的空目录，默认 `work/candidate/`。以下步骤沿用 `work/review/`。应用前仓库里的正式数据保持原样。

## 2. 查来源和差异

| 候选目录下的文件 | 检查内容 |
| --- | --- |
| `report.json` | 前后 Build、分类计数、文件级 SHA-256、图像变化和数据差异示例。示例最多 150 项，长文本会截断 |
| `sources.json` | 读取器登记的原版相对路径与 SHA-256，用来追溯具体输入，不作为整个游戏目录的散列 |
| `raw/` | 解析器中间产物、诊断和提取时使用的来源 |
| `atlas.json`、`data/`、`assets/` | 可与当前仓库逐文件核对的新数据、索引与素材 |
| `dist/` | 可直接双击检查的两份新 HTML 和两份校验文件 |

需要完整差异时可用 `git diff --no-index -- data/atlas.json work/review/data/atlas.json`，该命令发现差异时会返回 1。若读取中途遇到新脚本结构，保留本轮目录，检查报错所在的脚本与对应游戏文件。对照主体、触发、计量单位、作用对象和叠加方式，再改动转译规则，另开目录重试。新版本只要有一项语义不明，就不要仅凭数量相同推断其含义未变。

### 特质、经验与观察者

- `tools/engine/traits/inventory.py` 读取 `common/traits/` 和修正格式，`probe.py` 查文化及信仰参数，`effects.py` 解释名称、条件修正与单位。`generate.py` 汇总基础效果、经验轨道、各阶段、适用对象、相性与来源。候选在 `raw/traits/`。
- `tools/engine/faith/` 负责礼仪、信条和教义对特质的评价，从本机文件独立提取，不需要另一个图鉴仓库。`raw/faith/gaps.json` 中的素材查找记录来自这个中间步骤。不要把候选图标查找失败数当作特质缺项数量。
- `tools/engine/rules.py` 整理地形触发和美德、罪恶。`data/rules/roman1066.json` 仅保留 1066 年罗马礼下已记录的 7 项美德、7 项罪恶及权重。游戏版本更换时要复核这 14 项和同权重竞争。其余自选组合按脚本筛选，实际存档可以不同。

### 复核示例

查 `calm`，默认罗马礼下应读到美德权重 40。改为阿萨神族观察者时，核对观察者好感与角色自己的虔诚是否分开，随后检查 `wrathful` 的罪恶权重 40。最后把 `lifestyle_traveler` 的旅行经验设为 50，检查经验值与阶段效果。

## 3. 验证候选

```sh
python tools/check.py --source work/review
python tools/check_ui.py work/review/dist/CK3-Trait-Atlas.html
python tools/check_ui.py work/review/dist/CK3-Trait-Atlas-full.html
python tools/audit.py work/review/dist/CK3-Trait-Atlas.html work/review/dist/CK3-Trait-Atlas-full.html --reports work/review/ui
python tools/accept_update.py work/review
```

最后一条只核对清单、文件散列和白名单，并列出拟更新的文件。全条目测试包含 `tests/readings.json` 中的已知场景。游戏改动导致断言失败时，先用原版文件解释变更，再修订用例及相关文字。工具验证的是数据、浏览器行为及双版一致性。受角色、存档和引擎结算影响的情形仍需对应游戏场景确认。

## 4. 应用到本地并发布下一版

仅对自己生成并已审阅的候选执行下列命令。若提取后修改过源码数据或候选，请重新生成。工具不会安装候选中的 Python 文件、`raw/` 或发行 HTML。

```sh
python tools/accept_update.py work/review --apply
python build.py
python tools/check.py
python tests/test_tools.py
python tools/audit.py --reports work/after-apply
git status --short
```

有改动时会先把原文件备份到 `work/backups/` 下的独立目录，`restore.json` 记录前后散列。发生并发修改时停止写入，回滚本次已写且未被其他程序改动的文件。人工恢复时先核对当前文件与 `after` 值，只恢复属于本次更新的文件。完全一致时不会替换文件。

发布前在 `atlas.json` 中单独调整 `version`，更新文档的版本、范围和示例，重新执行双版构建与测试。提交源码、规则、配套数据和用例，标签指向该提交。发布这次构建的两份 HTML、`build-manifest.json` 和 `SHA256SUMS.txt`。请勿提交 `work/`、本机路径、游戏镜像、存档或截图。保留之前的标签和下载，最后从干净副本重建并对照下载件。
