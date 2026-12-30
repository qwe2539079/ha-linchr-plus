# 领充 Plus

[ha-linchr-plus](https://github.com/qwe2539079/ha-linchr-plus) 是我为家用领充充电桩维护的 Home Assistant 自定义集成。我希望打开手机就能看清三件事：车有没有插枪、现在充了多少电、过去一段时间一共充了多少电。

> 本项目基于 [jhsm2010/ha-linchr v1.3.1](https://github.com/jhsm2010/ha-linchr/tree/416dddf9e762287f60f9db10ecefda02260f9d9a) 独立维护。感谢原作者 [@jhsm2010](https://github.com/jhsm2010) 的工作。原作版权归原权利人所有，沿用 [木兰宽松许可证第 2 版（MulanPSL-2.0）](LICENSE)。

## 1.3.2 解决了什么

| 使用场景 | 现在的表现 |
| --- | --- |
| 车停好后确认插枪 | 在五菱交流桩上，对照插枪前后的上报值，区分空闲和已插枪待机。 |
| 查流量卡有效期 | 同时显示到期时间和剩余天数。没有时区的领充时间按北京时间解析。 |
| 看历史电量 | 保留逐笔记录，按订单开始小时汇总到 HA 长期统计。同一小时的多笔订单相加。 |
| 让 HA 长期运行 | 正常轮询期间每 24 小时刷新一次历史，分页不完整时保留上一份完整缓存。 |

集成通过领充云端获取数据，需要网络连接。设备上报和云端同步有延迟。不同桩型、固件和共享账号的可用功能可能不同。

## 安装与升级

从 [main 下载源码](https://github.com/qwe2539079/ha-linchr-plus/archive/refs/heads/main.zip)，解压后找到 `custom_components/linchr`。

**首次安装**

1. 将整个 `linchr` 文件夹放到 HA 配置目录的 `custom_components` 下。检查最终路径为 `/config/custom_components/linchr/manifest.json`。
2. 重启 Home Assistant，在「设置 → 设备与服务 → 添加集成」搜索「领充 Plus」。
3. 使用能在领+ App 中看到充电桩的账号登录。输入普通密码时，保持「密码已是 MD5」未勾选。
4. 打开充电桩设备页，核对状态、功率和最近一单电量。首次拉取历史需要一些时间。

**从原版升级**

先备份 HA 配置和原插件目录。用新版完整替换原来的 `custom_components/linchr`，再重启 HA。保留原配置条目，不要删除设备或重复添加账号。两个版本共用 `linchr` 域，不能并排安装。升级后核对原面板、自动化引用和历史统计。

## 怎样判断当前状态

| 状态 | 含义 |
| --- | --- |
| 空闲 `idle` | 在本项目对照的五菱交流桩上，功率为零、`chargeStatus=0`、`gunStatus=4` 对应未插枪。 |
| 已插枪待机 `plugged` | 同样的待机条件下，`gunStatus=2` 对应已插枪。 |
| 充电中 `charging` | 结合桩端充电状态和输出功率判断。 |
| 充电完成 `finished`、故障 `fault` | 反映充电状态，不能单凭这两个值判断是否拔枪。 |

在「开发者工具 → 状态」查看状态实体的 `gun_status`、`charge_status` 和 `polled_at`。最后一项是 HA 轮询时间。若与车辆情况不一致，请先核对领+ App 和桩端实际状态。

充电开关、预约时间和其他控制项沿用领充云端接口。共享账号能读取设备不代表有权启停。实车启停和预约执行仍需按设备验证，建议保留领+ App 备用。

## 历史曲线和逐笔对账

以两笔订单为例，22:08 开始的一单充了 3.2 度，22:47 开始的一单充了 1.8 度，图表会把 5 度记到 22:00。即使第二笔跨过午夜，也按开始时间归类。这个口径适合看订单趋势，不能还原每小时实际用电量或计算峰谷电费。

启用 HA 的 `recorder` 后，在「开发者工具 → 统计」找到以 `linchr:` 开头、以 `_energy` 结尾的统计 ID，复制到下面的卡片配置中，替换示例值。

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

将 `period` 改为 `hour` 可看小时汇总。历史年限默认近 3 个自然年，填 0 会从设备入网年份开始查，缺少入网时间时回退到近 3 年。缩短年限会改变汇总范围，已写入 HA 的更早统计点会保留。

逐笔起止时间和电量缓存在 HA 本地，供后续核对。当前版本没有向飞书或其他记账平台发送订单的功能。

## 反馈问题

请在 [Issues](https://github.com/qwe2539079/ha-linchr-plus/issues) 说明 HA 和插件版本、充电桩型号、预期结果与实际表现。状态判断问题请附上同一时间的功率和两个状态码。请遮盖账号、设备编号、地址及订单信息，不要上传登录凭据、完整日志或 HA 备份。
