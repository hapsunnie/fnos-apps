# fnos-apps

hapsunnie 的飞牛 fnOS 第三方应用源 —— 按 **FnDepot V2** 规范，索引文件就是仓库根目录的 [`fnpack.json`](fnpack.json)。

## 添加源

在支持第三方源的客户端里粘贴以下任一地址（客户端会识别为应用源）：

```
https://raw.githubusercontent.com/hapsunnie/fnos-apps/main/fnpack.json
https://github.com/hapsunnie/fnos-apps
```

## 收录的应用

| appname | 显示名 | 最新版 | 架构 | 安装位置 | 包从哪来 |
|---|---|---|---|---|---|
| `fnclash` | Clash 代理 | 1.0.20 | all | 系统空间 | fnClash Release |
| `fnfonts` | 文档字体 | 0.2.13 | all | 系统空间 | fnfonts Release |
| `cupsprint` | 网络打印 | 1.3.2 | all | 系统空间 | fnos-CUPS-printer Release |
| `FNvideo-HDMI` | 影视投屏到HDMI | 2.0.20 | arm | 存储空间 | FNvideo-HDMI Release |
| `s2hwctl` | S2 硬件管家（wocyber 衍生） | 2.0.8 | arm | 存储空间 | 仓库 `pkg/`（raw） |
| `s2npufix` | S2 NPU 修复（RK3568） | 1.1.0 | arm | 存储空间 | 仓库 `pkg/`（raw） |

六款全部 `run_as = root`。`s2hwctl` / `s2npufix` 只适用智小惠/Wocyber S2 与 升腾铁牛 Tero1 NAS（RK3568），其他机型不要装。

索引键名严格等于 FPK manifest 里的 `appname`（`FNvideo-HDMI` 的大小写就按 manifest 来），客户端靠它判断已装与可更新，改名会让用户被当成装了另一个应用。

## 维护

发新版时只改 `fnpack.json`：

1. 在对应应用的 `releases` 下加一个版本键（`"x.y.z": { ... }`），旧版本保留，客户端自动取最高可用版本；
2. 填 `packages.<arch>.download_url`、`sha256`、`size`（Bytes，整数），建议同时填 `changelog` 与 `updated_at`；
3. 图标或预览图变了，替换 `icons/`、`previews/` 下同名文件。

```bash
python tool/check-fnpack.py            # 结构 + 分类/架构白名单 + 本地图标存在性
python tool/check-fnpack.py --remote   # 再 HEAD 每个下载地址，比对 Content-Length 与 size
```

`--remote` 在本机走代理时常常连不上 GitHub，这类失败只报提示、不算索引错误；发布前最好在能直连的环境再跑一次。

## 目录

```
fnpack.json          索引（V2：schema_version "2" + source_info + apps）
icons/<app>.PNG      应用图标（相对 fnpack.json 解析）
previews/*.jpg       应用预览图（fnfonts 两张界面截图）
tool/check-fnpack.py 索引校验器
```

## 说明

- 九个固定分类里，本项目用到的是 `系统工具`、`影音娱乐`、`硬件驱动`（原 moo.json 的「实用效率」「网络工具」「驱动」在这里按固定分类归并）。
- 各应用源码、打包脚本与成品仍留在各自仓库；这里只放索引与图标，不重复存二进制。
- 许可：MIT。
