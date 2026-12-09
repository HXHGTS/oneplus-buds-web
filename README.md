# OnePlus Buds Pro 2 网页控制台

用浏览器直接控制一加 / OPPO 耳机，不需要装 App、不需要本地服务、不需要 Electron。

纯静态单文件 `index.html`，**零依赖、零构建**。靠 **Web Serial API + 蓝牙 RFCOMM** 直连耳机，
走的是欢律（HeyMelody）自己那套 **OPOv1** 私有协议。

> 状态：协议字节来自欢律 117.6.6 的实测抓包，**浏览器侧链路尚未在真机验证**。
> 首次使用请按「排查」一节定位问题。

---

## 为什么纯网页能行

| 方案 | 结论 | 原因 |
|---|---|---|
| Web Bluetooth `navigator.bluetooth` | ❌ | 只覆盖 BLE GATT，管不了经典蓝牙 RFCOMM |
| **Web Serial `navigator.serial`** | ✅ | Chrome 117 起支持经典蓝牙 RFCOMM，并允许指定厂商自定义 Service Class ID |
| 本地 Python 桥 + WebSocket | 兜底 | 能走系统 SPP/COM 口，但要装 Python |

Chrome 的蓝牙黑名单只封 SIG 基础 UUID（`…-0000-1000-8000-00805f9b34fb` 结尾）。
OPO 的服务 UUID `0000079A-D102-11E1-9B23-00025B00A5A5` 的厂商段不在其中，
所以在 `allowedBluetoothServiceClassIds` 里显式白名单即可使用。

Google 自家 Pixel Buds 网页版就是这条路。

---

## 先决条件

1. **桌面版 Chrome / Edge >= 117**（Firefox 需手动装权限扩展，Safari 完全不支持）
2. 耳机已在系统蓝牙设置里**配对**
3. 手机上的**欢律必须完全退出** —— 一副耳机同时只接受一个控制客户端，抢连接时不会报错，只会静默超时
4. 耳机处于连接状态（先播几秒音乐，让系统建立 SDP 缓存）

**必须用 http(s) 打开，`file://` 不行**（Web Serial 要求 secure context，`localhost` 算）：

```bash
python3 -m http.server 8848
# 浏览器打开 http://localhost:8848/
```

或直接部署到任意静态托管（GitHub Pages / Cloudflare Pages 均可，HTTPS 天然满足）。

---

## 用法

点「连接耳机」-> 浏览器弹出串口选择框 -> 选中耳机 -> 自动握手 -> 全部控件就绪。

| 板块 | 内容 |
|---|---|
| 电量 | 左耳 / 右耳 / 电池盒，带进度条、低电变色、充电标志，15 秒自动刷新 |
| 降噪 | 深度降噪 / 通透 / 关闭，当前档位高亮回读 |
| 音效 | 均衡 / 低音增强 / 人声清晰 / 饱满 |
| 设置 | 游戏模式开关、型号 ID（识别到 `0x062014` 会打勾）、固件版本 |
| 原始帧 | 实时 TX/RX 双色日志 + 自定义命令台 |

命令台格式：`0106` 或 `0404:010102`（命令号 4 位十六进制，冒号后是紧凑载荷 hex）。
改协议、试未知命令，直接在这儿敲。

---

## 手机上能用吗

分情况，且**不能只看浏览器版本**。

| 平台 | 结论 |
|---|---|
| **Windows / macOS / Linux 桌面 Chrome ≥117** | ✅ 首选，稳定 |
| **Android Chrome 138–154** | ✅ 理论可用（蓝牙 RFCOMM 从 M137 落地，138 正式） |
| **Android Chrome ≥155** | ⚠️ **有已知回归**：某些设备上列表为空，见下 |
| **Android 其他浏览器**（微信/夸克/vivo 自带/UC 等） | ❌ 内核没有 Web Serial，打不开 |
| **iOS 任何浏览器** | ❌ 全部是 WebKit，Safari 明确不支持 |

### Android 155+ 的坑（2026-10 报告）

Chromium 在 M149 把 Android 的 Web Serial 转成"完整支持"，依赖一个新的
**Android Serial API**，而该服务只在部分设备的新固件里存在。
在没有这个服务的设备上，**原本能用的蓝牙 RFCOMM 端口也一起枚举不出来了** ——
同一台机器 Chrome 140 正常、Chrome 155 全空，回退系统 Chrome 立刻恢复。

所以：**能不能用取决于你的手机固件有没有那个服务，不是单纯版本号。**
唯一可靠的判断方式是实测。

### 先跑自检页

```
https://ikunattackerz.uk/oneplus-buds-web/diagnose.html
```

它会检查安全上下文、`navigator.serial` 是否存在、已授权端口、
并按 Chrome 版本给出预判；再点一次按钮做真机实测（能否枚举到蓝牙端口、能否打开）。

选择框里出现耳机 = 能用；空列表 = 浏览器读不到，别再折腾操作步骤。

### 手机上还有一层额外障碍

手机上耳机本身就是系统的音频输出，控制连接有多个竞争者：

1. **欢律**（如果装着）—— 必须完全退出
2. 厂商系统自带的耳机设置页（OPPO/一加/真我的系统设置里可能有）
3. Chrome 需要「附近设备」权限（`BLUETOOTH_CONNECT` / `BLUETOOTH_SCAN`）

### 手机上更实际的选择

如果自检页显示不可用，按这个顺序试：

| 方案 | 成本 |
|---|---|
| 用电脑（同一个局域网都不需要，USB 蓝牙就行） | 零 |
| 手机装 Kiwi Browser 或 Edge Canary 试一次（同为 Chromium，版本可能不同） | 低 |
| Termux 里跑 `python3 -m http.server` + 本地 Python 桥走系统 SPP | 中，要写几十行 |
| 退回用欢律 | 零，就是没有这个页面好看 |

---

## 协议速查

```
外层帧:  AA | LEN(7bit varint LE) | control | reserved | inner...
内层包:  cmd(u16 LE) | seq(u8) | plen(u16 LE) | payload
```

- `LEN = 2 + 5 + payload.length`（control + reserved + inner 头 + 载荷）
- **没有 CRC，没有校验和**
- 回包命令号 = 请求命令号 `| 0x8000`；匹配键 = `(cmd & 0x7FFF) + seq`
- 回包 payload 首字节是状态码，`0x00` 为成功
- seq 每次连接从 0 递增，重连会重置

握手顺序（欢律实测）：

| # | 命令 | 载荷 | 含义 |
|---|---|---|---|
| 1 | `0100` | — | 读远端能力位 |
| 2 | `0102` | `FFFF` | vendor id |
| 3 | `0200` | — | 读支持的推送事件 |
| 4 | `0205` | `count + codes` | **注册推送**（不注册收不到耳上手势引起的状态变化） |
| 5 | `0106` | — | 电量 |
| 6 | `0103` | — | product id（`06 20 14` = Buds Pro 2） |
| 7 | `0101` | `0002` | MTU 交换 |

核心写命令：

| 功能 | 命令 | 载荷 |
|---|---|---|
| 降噪：ANC / 通透 / 关闭 | `0404` | `01 01 02` / `01 01 04` / `01 01 01` |
| EQ：均衡 / 低音 / 人声 / 饱满 | `0406` | `00` / `01` / `02` / `03` |
| 游戏模式 开 / 关 | `0403` | `06 01` / `06 00` |
| 降噪状态回读 | `010C` | `01 01` |
| 通用开关读 | `010D` | 特性 id 列表 |

> 注意：网上流传最广的那篇 OPOv1 逆向博客（Nord Buds 3 Pro / macOS）写的是 `HELLO` + `REGISTER` +
> token `B5 50 A0 69` 的认证流程。**欢律 117.6.6 这套里没有 key/challenge，没有 REGISTER**，
> 两者不要混用。

---

## 坑：UUID 必须全小写

`requestPort()` 里所有蓝牙 UUID（`allowedBluetoothServiceClassIds` 和
`filters[].bluetoothServiceClassId`）**必须全小写**，否则直接抛：

```
TypeError: Failed to execute 'requestPort' on 'Serial':
  Invalid Bluetooth service class ID value.
```

原因在 Chromium 源码里写死：

```cpp
// third_party/blink/renderer/platform/wtf/uuid.h
// "A valid UUID is a string made out of 5 groups of lower case
//  hexadecimal characters separated by hyphens, in the form 8-4-4-4-12."

bool IsValidUuid(const String& uuid) {
  return base::Uuid::ParseLowercase(utf8.AsStringView()).is_valid();
}
```

`ParseLowercase` 见到大写字母就返回 invalid，`GetBluetoothUUIDFromV8Value()`
于是返回空串，`serial.cc` 检查空串后抛 TypeError。

```js
// ✗ 错
navigator.serial.requestPort({
  allowedBluetoothServiceClassIds: ["0000079A-D102-11E1-9B23-00025B00A5A5"],
});

// ✓ 对
navigator.serial.requestPort({
  allowedBluetoothServiceClassIds: ["0000079a-d102-11e1-9b23-00025b00a5a5"],
});
```

`tests/verify_uuids.py` 会扫描页面里所有 UUID 字面量，拦下这类错误。

另外：**不要传 `filters`**。只给 `allowedBluetoothServiceClassIds` 就够了 ——
SPP 端口本来就是隐式允许的，而 `filters` 会把不匹配的端口（比如只暴露 SPP 的机型）
从选择框里滤掉，白白缩小命中范围。

---

## 排查

| 现象 | 原因 |
|---|---|
| `navigator.serial` 是 undefined | 浏览器不对，换 Chrome/Edge >= 117 |
| 弹框里没有耳机 | 系统没建立 SDP 缓存 -> 先播几秒音乐再试 |
| `port.open()` 报错 | 手机上欢律还连着 |
| 连上了但 `0100` 超时 | 传输层通了协议层不通 -> 看 `chrome://device-log` |
| 全部失败 | 改走 GATT 路径（见下） |

**`chrome://device-log`** 是排查蓝牙问题唯一可靠的信息源，比 JS 异常详细得多。

GATT 兜底路径：`navigator.bluetooth`，写特征 `0100079A-…`（必须 `writeValueWithoutResponse`），
通知特征 `0200079A-…`，且 `FE2C` 服务也要一起订通知，否则会出现"命令生效但收不到回包"。

---

## 未实现

自定义 EQ（`0418`）、降噪细分档位（type 5 children）、触控手势改写（`0401`）、
双设备连接、听力测试、固件 OTA。

这些命令号能从协议里读到，但**没有真机回包验证**，按"不猜着实现"的原则留空。

---

## 测试

```bash
python3 tests/verify_frames.py
```

用欢律对虚拟 Buds Pro 2 实际发出的帧回放，逐字节校验帧编解码（含 11 字节载荷的
`010D` 长帧与 varint 长度处理）。

---

## 致谢

协议事实来自这些项目与作者把逆向结果公开出来的工作：

- [PairFree](https://github.com/Omega-Destroyer/PairFree)（GPL-3.0）— 对欢律 117.6.6 的静态分析与虚拟耳机实测，
  本文命令表与帧格式的事实依据。**本仓库未包含其任何代码**，只用了协议事实。
- [Aasheesh Rathour 的 OPOv1 逆向](https://aasheesh.vercel.app/blog/oneplus-buds) 与
  [cracked-oneplus-buds](https://github.com/AasheeshLikePanner/cracked-oneplus-buds) — 最早把这套协议公开出来的工作。
- [Gadgetbridge](https://gadgetbridge.org/gadgets/headphones/oppo/) 的 OPPO 文档 — 交叉印证。

事实（命令号、哪个字节是哪档降噪）不归任何人所有；代码是本仓库自己写的。

本项目与一加、OPPO、OPLUS 无任何隶属关系。"OnePlus"、"Buds" 等名称与商标归其各自所有者。

## License

MIT
