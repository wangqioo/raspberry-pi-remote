# 树莓派连接管理 & QuServer 监控

SSH 连接脚本 + 实验室服务器监控 Dashboard，用于管理树莓派和上科大实验室服务器（QuServer）。

## 服务器信息

| 名称 | 地址 | 用户名 | 说明 |
|------|------|--------|------|
| 树莓派 | `100.69.235.13` | `wq` | Tailscale 虚拟 IP |
| QuServer | `10.19.138.86` | `optics` | 实验室内网，经树莓派跳转 |

## 前置要求：Tailscale

树莓派使用 Tailscale 内网穿透，IP `100.69.235.13` **只在 Tailscale 网络内可达**。

使用前需要：
1. 安装 [Tailscale](https://tailscale.com/download)
2. 联系网络管理员，将你的设备加入对应的 Tailscale 网络（或让管理员通过 Share 功能共享树莓派节点）
3. 登录 Tailscale 后即可访问

## 使用方法

### 连接树莓派

```bash
cd raspberry
./connect_pi.sh
```

也可以指定其他 IP：

```bash
./connect_pi.sh <IP_ADDRESS>
```

### 查看树莓派状态

```bash
cd raspberry
./check_pi_status.sh
```

输出 CPU、温度、内存、磁盘、系统负载等信息。

### 启动 QuServer 监控 Dashboard

```bash
cd quserver-monitor
python3 monitor.py
```

浏览器打开 [http://localhost:8765](http://localhost:8765)，包含两个页面：

- **连接信息**：所有服务器的 SSH 连接参数和一键复制命令
- **QuServer 监控**：实时 CPU、内存、磁盘、GPU 状态，每 10 秒自动刷新

### 直接 SSH 到 QuServer（经树莓派跳转）

```bash
ssh -J wq@100.69.235.13 optics@10.19.138.86
```

## 项目结构

```
.
├── raspberry/
│   ├── connect_pi.sh        # 连接树莓派
│   └── check_pi_status.sh   # 查看树莓派系统状态
└── quserver-monitor/
    └── monitor.py           # 服务器监控 Dashboard
```
