# 树莓派连接管理 & QuServer 监控

SSH 连接脚本 + 实验室服务器监控 Dashboard，通过 cpolar 内网穿透管理树莓派和上科大实验室服务器（QuServer）。

## 网络架构

```
任意设备 ──→ cpolar 公网隧道 ──→ 树莓派（实验室） ──→ QuServer（内网）
              1.tcp.cpolar.cn        100.69.235.13       10.19.138.86
                  :21585
```

树莓派部署在实验室，通过 cpolar 固定 TCP 隧道暴露 SSH 端口，无需 VPN 或账号登录即可从任意网络访问。

## 服务器信息

| 名称 | 地址 | 用户名 | 说明 |
|------|------|--------|------|
| 树莓派 | `1.tcp.cpolar.cn:21585` | `wq` | cpolar 固定隧道 |
| QuServer | `10.19.138.86` | `optics` | 实验室内网，经树莓派跳转 |

## 前置配置：SSH Config

将以下内容添加到 `~/.ssh/config`，之后所有连接都可用别名完成：

```
# 树莓派（cpolar 固定隧道）
Host raspi-cpolar
    HostName 1.tcp.cpolar.cn
    Port 21585
    User wq
    IdentityFile ~/.ssh/id_ed25519
    ServerAliveInterval 30
    ServerAliveCountMax 3

# QuServer（经树莓派跳转）
Host quserver-cpolar
    HostName 10.19.138.86
    User optics
    ProxyJump raspi-cpolar
    ServerAliveInterval 30
    ServerAliveCountMax 3

# Hermes WebUI（转发 8787 端口到本地）
Host hermes
    HostName 10.19.138.86
    User optics
    ProxyJump raspi-cpolar
    LocalForward 8787 localhost:8787
    ServerAliveInterval 30
    ServerAliveCountMax 3
```

## 使用方法

### 连接树莓派

```bash
./raspberry/connect_pi.sh
```

### 查看树莓派状态

```bash
./raspberry/check_pi_status.sh
```

### 连接 QuServer

```bash
ssh quserver-cpolar
```

### 访问 Hermes WebUI

```bash
ssh hermes -N &
```

浏览器打开 [http://localhost:8787](http://localhost:8787)

### 启动 QuServer 监控 Dashboard

```bash
cd quserver-monitor
python3 monitor.py
```

浏览器打开 [http://localhost:8765](http://localhost:8765)，实时显示 CPU、内存、磁盘、GPU（3× RTX 4090）状态，每 10 秒自动刷新。

## 项目结构

```
.
├── raspberry/
│   ├── connect_pi.sh        # 连接树莓派
│   └── check_pi_status.sh   # 查看树莓派系统状态
└── quserver-monitor/
    └── monitor.py           # QuServer 监控 Dashboard
```

## cpolar 隧道管理（树莓派上）

```bash
# 查看隧道状态
sudo systemctl status cpolar

# 重启隧道
sudo systemctl restart cpolar

# 查看分配的公网地址
sudo cat /var/log/cpolar/access.log | grep "Tunnel established"
```
