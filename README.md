# CK3 特质图鉴

查角色特质、经验路线和条件加成。选择文化、信仰礼仪或观察者，比较同一个特质在不同角色身上的效果。

| 下载 v0.1.2 | 大小 | 适合 |
| --- | ---: | --- |
| **[轻量版 HTML](https://github.com/apo-so/ck3-trait-atlas/releases/download/v0.1.2/CK3-Trait-Atlas.html)** | 1.17 MiB | 日常查阅，图片经过压缩 |
| [完整版 HTML](https://github.com/apo-so/ck3-trait-atlas/releases/download/v0.1.2/CK3-Trait-Atlas-full.html) | 3.67 MiB | 保留较高画质，便于检查内嵌数据 |
| [工程源码 ZIP](https://github.com/apo-so/ck3-trait-atlas/archive/refs/tags/v0.1.2.zip) | | 修改界面、重建双版、从本机游戏更新数据 |

下载任意一份 HTML，双击后用近期版本的 Edge 或 Chrome 打开。两版的条目、条件、悬浮提示与试算功能相同，均可断网使用，无需安装模组或启动游戏。两版都不含实机截图。

[发行页](https://github.com/apo-so/ck3-trait-atlas/releases/tag/v0.1.2) · [文件校验值](https://github.com/apo-so/ck3-trait-atlas/releases/download/v0.1.2/SHA256SUMS.txt) · [构建清单](https://github.com/apo-so/ck3-trait-atlas/releases/download/v0.1.2/build-manifest.json) · [保留的 v0.1.0](https://github.com/apo-so/ck3-trait-atlas/releases/tag/v0.1.0)

收录 311 个特质条目。支持按名称与效果查找、调整经验、从效果行套用条件、撤销选择和并排对比。

## v0.1.2 更新内容

重新核对了 311 个特质和 57 条经验轨道。与 v0.1.1 相比，条目、数值和条件数据保持一致。页面和构建清单现已标明本次使用的原版 Build。

## 可以这样查

- **冷静**　默认 1066 年罗马礼下，冷静是美德。切换观察者礼仪，查看礼仪好感和角色自身虔诚怎样分别变化。
- **旅行者**　分别调整两条经验路线。把鼠标移到经验节点，查看本阶段新增的效果。
- **沙漠战士**　随机获得时对文化所在省份的地形有要求。已有特质时，战斗效果另按对应地形判断。

## 资料范围

适用《十字军之王 III》简体中文原版 **1.21.2 Florin（Build 27406151）**。图鉴不读取或修改存档。1066 年罗马礼的 7 项美德和 7 项罪恶保留该场景的实际读数。其他礼仪或自选组合按配置试算。个人信条、存档变化及同权重竞争可能影响实际结果。

## 接手开发

解压工程源码，在仓库根目录运行 `python build.py`，Windows 用户也可以双击 `build.cmd`。`dist/` 内会生成两份 HTML、构建清单和 SHA-256 校验值。使用仓库自带的数据重建只需要 Python 3.10 或更高版本。

- [工程结构、构建、压缩与回归测试](BUILDING.md)
- [读取本机游戏、检查差异和升级数据](DATA-UPDATES.md)

[查看上一版 v0.1.1](https://github.com/apo-so/ck3-trait-atlas/releases/tag/v0.1.1)

[反馈问题](https://github.com/apo-so/ck3-trait-atlas/issues)时，请附上条目名称、游戏版本、所选条件以及实际与预期的差异。请勿附带隐私信息或完整存档。

## 相关图鉴

[文化图鉴](https://github.com/apo-so/ck3-culture-atlas) · [宗教与信仰图鉴](https://github.com/apo-so/ck3-faith-atlas) · [领地工作台 · 区划与建筑](https://github.com/apo-so/ck3-domain-workbench)

本项目为非官方玩家工具。游戏名称、图像和相关文本的权利归相应权利人所有。
