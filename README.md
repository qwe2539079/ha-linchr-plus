<h1 align="center">⚡ 领充 Plus</h1>

<p align="center">
  将<strong>领+充电桩</strong>接入 Home Assistant，查看连接状态、实时功率和历史电量，管理充电与预约。
</p>

<p align="center">
  <a href="custom_components/linchr/manifest.json"><strong>v1.3.4</strong></a>
  &nbsp;·&nbsp; 开发基准 <code>HA Core 2026.12.4</code>
  &nbsp;·&nbsp; <a href="LICENSE">MulanPSL-2.0</a>
</p>

<p align="center">
  <a href="#安装"><kbd>安装</kbd></a>&nbsp;
  <a href="#首次使用"><kbd>首次使用</kbd></a>&nbsp;
  <a href="#数据与控制"><kbd>数据与控制</kbd></a>&nbsp;
  <a href="#历史电量图"><kbd>历史电量图</kbd></a>&nbsp;
  <a href="#版本与兼容性"><kbd>版本与兼容性</kbd></a>
</p>

## 安装

准备一个能在领+ App 中看到充电桩的账号。集成通过领充云端读取数据，Home Assistant 需要能访问互联网。

### 通过 HACS 安装

1. 在 HACS 右上角选择 **⋮ → 自定义仓库**。
2. 粘贴仓库地址 `https://github.com/qwe2539079/ha-linchr-plus`，类型选择 **集成（Integration）**，点击 **添加**。
3. 在 HACS 中搜索 **领充 Plus** 或 `ha-linchr-plus`，下载后重启 Home Assistant。

<details>
<summary><strong>手动安装（无需 HACS）</strong></summary>

1. [下载源码 ZIP](https://github.com/qwe2539079/ha-linchr-plus/archive/refs/heads/main.zip) 并解压。
2. 将解压后的 `custom_components/linchr` 整个目录复制到 HA 配置目录下的 `custom_components` 中。
3. 确认 `configuration.yaml` 和 `custom_components` 在同一级，重启 Home Assistant。

```text
config/
├── configuration.yaml
└── custom_components/
    └── linchr/
        ├── manifest.json
        ├── __init__.py
        └── …
```

</details>

> [!IMPORTANT]
> **从原版升级**时，请先备份 HA 配置和原插件目录。原版和 Plus 共用 `linchr` 域，只能安装其中一个。完整替换插件目录后重启，保留原配置条目和设备，检查已有实体与历史统计。

## 首次使用

1. **添加集成**　进入 **设置 → 设备与服务 → 添加集成**，搜索 **领充 Plus**。
2. **登录账号**　填写领+ App 的手机号和密码。使用普通密码时，保持“密码已是 MD5”未勾选。历史统计年限默认填 `3`。
3. **核对数据**　打开集成下的充电桩设备页，对照 App 查看充电状态、电压和实时功率。首次同步历史订单需要一些时间。
4. **添加到仪表盘**　编辑仪表盘，选择 **添加卡片 → 实体**，勾选充电状态、实时功率和本次充电电量，保存卡片。

需要调整轮询频率或历史范围时，在 **设置 → 设备与服务 → 领充 Plus** 打开集成选项。

| 选项 | 默认值 | 可选范围 |
| --- | --- | --- |
| 扫描间隔 | 30 秒 | 10–600 秒，仅影响实时数据的轮询频率 |
| 历史统计年限 | 3 年 | 1–20 个自然年，含当年。填 `0` 从设备入网年份开始，缺少入网时间时回退到近 3 年 |

## 数据与控制

每台充电桩提供 **29 个实体**，包括 21 个传感器、1 个二进制传感器、5 个开关和 2 个时间设置。可用数据和控制权限取决于桩型、固件及账号授权。

| 数据维度 | 可查看的内容 | 默认刷新间隔 |
| --- | --- | --- |
| 连接与运行 | 充电状态、是否正在充电、最近连接时间 | 30 秒 |
| 电气参数 | 实时功率（kW）、电压（V）、电流（A） | 30 秒 |
| 本次充电 | 电量（kWh）、已充时长、预计剩余时间、电池电量（SOC）、当前电价 | 30 秒 |
| 周期统计 | 云端统计周期内的电量、次数、平均电量 | 5 分钟 |
| 近期订单 | 近 7 天电量、近 7 天次数、最近一单电量 | 15 分钟 |
| 历史订单 | 所选年限内的累计电量、累计次数、分年汇总、按小时归集的电量 | 24 小时 |
| 物联网卡 | 到期时间、剩余天数 | 6 小时 |

刷新间隔指集成向云端读取数据的频率。桩端上报可能更慢。近 7 天数据取自近期订单接口的第一页，最多 30 笔。超过 30 笔时，近期电量和次数可能偏低。

### 连接状态与充电状态

**1.3.3 新增 `plug_state` 属性**，可单独判断充电枪是否连接。例如，已插枪待机和正在充电时，连接状态都可以是 `connected`。

打开 **开发者工具 → 状态**，找到“充电状态”实体即可查看以下字段。

| 字段 | 含义 |
| --- | --- |
| 实体状态 | `idle` 空闲 · `plugged` 已插枪待机 · `charging` 充电中 · `finished` 充电完成 · `fault` 故障 |
| `plug_state` | `connected` 已连接，`disconnected` 已断开。信号缺失或冲突时可能为空，不能据此判断已拔枪 |
| `gun_status`、`charge_status` | 云端返回的枪状态码和充电状态码 |
| `last_connect_time`、`polled_at` | 云端返回的连接时间和 HA 最近一次轮询时间。前者可能随上报变化，不能当作实际插枪时刻 |

### 控制与预约

- **充电开关**用于启动或停止充电。操作后查看“正在充电”和实时功率，确认桩端实际状态。
- **预约充电**提供开始时间和结束时间两个设置项。设置后核对“预约时段”，再按需启用预约开关。
- **其他开关**包括无感充电、设备锁定和本地充电。

## 历史电量图

集成保留逐笔订单的起止时间和电量，并将订单电量写入 HA 长期统计。打开“累计充电电量”实体的属性，可以查看分年汇总 `by_year`、统计年限 `window_years` 和更新时间 `updated`。

**查看最近 30 天的每日充电量**

1. 确认 HA 已启用 [Recorder](https://www.home-assistant.io/integrations/recorder/)，并等待历史订单同步完成。
2. 在 **开发者工具 → 统计** 中搜索 `linchr:`，复制对应充电桩以 `_energy` 结尾的统计 ID。
3. 在仪表盘选择 **编辑 → 添加卡片 → 手动**，粘贴以下配置，将 `linchr:example_energy` 替换为刚才复制的 ID。

```yaml
type: statistics-graph
title: 每日充电量
chart_type: line
period: day
days_to_show: 30
stat_types:
  - change
entities:
  - linchr:example_energy
```

将 `period` 改为 `hour` 可查看小时汇总。更多选项见 [HA 统计图卡片](https://www.home-assistant.io/dashboards/statistics-graph/)。

> [!NOTE]
> **订单按开始时间归集。** 例如，08:10 和 08:45 开始的两笔订单分别充了 3.2 和 1.8 kWh，08:00 这一小时就计入 5.0 kWh。归集采用北京时间，跨小时的订单也全额计入开始小时，因此曲线不能还原每小时的实际用电量。

## 版本与兼容性

领充 Plus 以 **Home Assistant Core 2026.12.4** 为开发基准。1.3.3 已在同版本 Home Assistant Container 中使用模拟设备验证统计升级和连接状态。[HACS 配置](hacs.json) 声明的最低版本为 2024.12.0，其他版本的实际兼容性尚未验证。

### 设备兼容性

每台桩单独记录型号、固件和验证方式。以下结果仅覆盖列出的设备和场景，同一型号的其他固件仍需验证。

| 样本 | 桩型与固件 | 实车验证 | 模拟验证 | 已知限制 |
| --- | --- | --- | --- | --- |
| [01](#样本-01) | 领+充电桩，型号和固件未知 | 1.3.2，HA Core 2026.12.4 | 1.3.3，状态判断函数 | 充电完成后仍插枪时误报故障 |

[提交设备兼容性反馈](https://github.com/qwe2539079/ha-linchr-plus/issues/new?template=device-compatibility.md) · [查看填写模板](.github/ISSUE_TEMPLATE/device-compatibility.md)

#### 样本 01

实车记录覆盖一次完整充电。下表用同一组状态码和功率对照 1.3.2 的现场显示与 1.3.3 的判断结果。

| 现场状态 | 枪码 / 充电码 | 1.3.2 实车显示 | 1.3.3 模拟结果（状态 · `plug_state`） |
| --- | --- | --- | --- |
| 已插枪，未充电 | `2 / 0` | 已插枪待机 | `plugged` · `connected` |
| 已插枪，充电中 | `1 / 1` | 充电中 | `charging` · `connected` |
| 充电完成，仍插枪 | `6 / 4` | 故障（误判） | `fault` · 连接状态未知 |
| 已拔枪 | `4 / 0` | 空闲 | `idle` · `disconnected` |

> [!WARNING]
> **充电完成后可能误报故障。** 本次充电结束后，功率降至 0 kW，状态码保持 `6 / 4` 直到拔枪。1.3.3 此时的 `plug_state` 为空，只监听 `connected → disconnected` 的自动化可能漏掉这次拔枪。请结合桩端提示和领+ App 核实故障，避免将所有充电码 `4` 都当作充电完成。

核对自己的设备时，可在 **开发者工具 → 状态** 中查看「充电状态」实体的 `gun_status` 和 `charge_status`，对照实际插拔过程和实时功率。这组数据的完整说明见[上游讨论 #1](https://github.com/jhsm2010/ha-linchr/issues/1)。

### 版本变化

| 版本 | 数据能力变化 |
| --- | --- |
| **1.3.4** | 新增只读订单查询动作。 |
| **1.3.3** | 新增独立的充电枪连接属性。恢复本次电量、周期电量、周期平均电量、近 7 天电量和最近一单电量的趋势统计，保留原实体 ID。 |
| **1.3.2** | 区分空闲和已插枪待机，修正物联网卡到期时间的时区，按订单开始小时合并同一小时内的多笔订单。 |

<details>
<summary><strong>升级后出现“不再具有状态类”怎么办？</strong></summary>

如果原版已生成统计，升级到 1.3.2 后可能出现此提示。更新到 1.3.3 后等待 HA 重新检查，再查看 **设置 → 修复**。如需保留旧统计，请勿点击“删除”。暂停采集期间缺失的采样点不会自动补齐。

这 5 项统计记录显示值的最小值、最大值和均值。计算某段时间的充电总量时，请使用 `linchr:` 订单统计，避免把滚动电量重复相加。

</details>

<details>
<summary><strong>为什么电池电量或预计剩余时间没有有效读数？</strong></summary>

这两项依赖设备和云端上报。部分充电桩可能返回空值或固定值。电池电量一直显示 0% 时，请以车辆实际显示为准。

</details>

## 来源与许可

本项目基于 [jhsm2010/ha-linchr v1.3.1](https://github.com/jhsm2010/ha-linchr/tree/416dddf9e762287f60f9db10ecefda02260f9d9a) 独立维护。感谢原作者 [@jhsm2010](https://github.com/jhsm2010) 的工作。原作版权归原权利人所有，沿用 [木兰宽松许可证第 2 版（MulanPSL-2.0）](LICENSE)。

[反馈问题](https://github.com/qwe2539079/ha-linchr-plus/issues)时，请附上 HA 版本、集成版本、桩型及复现步骤，并遮盖账号、设备编号和订单信息。

## 查询充电订单

调用 `linchr.get_orders` 并请求响应。用 `entity_id` 指定有读取权限的充电总开关，`start`、`end` 为带时区的 ISO 时间，最长 31 天。页码 `page` 和每页条数 `size` 均为 1–100。返回 `orders`、`total`、`page`、`size` 和 `complete`。依次取页直到 complete 为真，跨页重复或总数变化时重新核对。原始订单时间按北京时间解释，编号可为空。查询失败不会返回空列表冒充成功。
