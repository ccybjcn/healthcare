# Health Reminder - 桌面健康提醒工具

一个轻量级的桌面健康提醒工具，通过监控用户行为来提醒适时休息。

## 功能特性

- 🎥 **人脸检测**：通过摄像头检测用户是否在电脑前
- ⌨️ **输入监控**：监控键盘鼠标活动判断使用状态
- ⏰ **智能提醒**：连续工作超过设定时间后弹出休息提醒
- 🔒 **隐私保护**：所有数据本地处理，不存储图像，不联网
- 💻 **跨平台**：支持 Windows 和 macOS

## 快速开始

### 安装依赖

```bash
pip install -e .
```

### 运行

```bash
# 方式1：使用模块运行
python -m health_reminder

# 方式2：使用安装的命令
health-reminder
```

## 配置说明

首次运行会在用户目录下创建配置文件 `~/.health_reminder/config.json`：

```json
{
    "work_duration_minutes": 60,
    "break_duration_minutes": 5,
    "face_detection_interval_seconds": 30,
    "away_timeout_minutes": 5,
    "enable_camera": true,
    "enable_input_monitor": true
}
```

### 配置项说明

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `work_duration_minutes` | 60 | 连续工作多少分钟后提醒休息 |
| `break_duration_minutes` | 5 | 建议休息时长 |
| `face_detection_interval_seconds` | 30 | 人脸检测间隔（秒） |
| `away_timeout_minutes` | 5 | 离开多少分钟后重置计时 |
| `enable_camera` | true | 是否启用摄像头检测 |
| `enable_input_monitor` | true | 是否启用输入设备监控 |

## 工作原理

1. **存在检测**：定期通过摄像头检测人脸，或通过键鼠活动判断用户是否在使用电脑
2. **会话追踪**：综合两种检测结果，记录连续工作时长
3. **智能提醒**：工作时长超过阈值时弹出系统通知
4. **自动重置**：用户离开超过设定时间后自动重置计时器

## 隐私声明

- ✅ 摄像头画面仅在内存中临时处理，不存储任何图像
- ✅ 仅保存布尔结果（是否检测到人脸），不保存生物特征
- ✅ 所有数据完全本地处理，无任何网络传输
- ✅ 不收集任何个人信息

## 系统要求

- Python >= 3.9
- 摄像头（可选，用于人脸检测）
- Windows 10+ / macOS 10.14+

## 开发
# source code:
https://github.ibm.com/caichuny/HealthCare.git

```bash
# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
pytest

# 类型检查
mypy health_reminder/

# 代码格式检查
ruff check health_reminder/
```

## 许可证

MIT License
