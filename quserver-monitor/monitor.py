#!/usr/bin/env python3

import subprocess
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

SSH_HOST = "quserver"

SERVERS = [
    {
        "name": "树莓派",
        "desc": "上科大校园网，Tailscale 穿透",
        "host": "100.69.235.13",
        "user": "wq",
        "password": "152535",
        "port": 22,
        "proxy": None,
        "ssh_cmd": "ssh wq@100.69.235.13",
    },
    {
        "name": "QuServer",
        "desc": "上科大实验室服务器，经树莓派跳转",
        "host": "10.19.138.86",
        "user": "optics",
        "password": "qwer123456",
        "port": 22,
        "proxy": "树莓派 (100.69.235.13)",
        "ssh_cmd": "ssh -J wq@100.69.235.13 optics@10.19.138.86",
    },
]


def ssh_run(cmd):
    result = subprocess.run(
        ["ssh", "-o", "ConnectTimeout=5", SSH_HOST, cmd],
        capture_output=True, text=True
    )
    return result.stdout.strip()


def fetch_stats():
    raw = ssh_run("""
        echo '===CPU===';
        top -bn1 | grep 'Cpu(s)' | awk '{print $2}';
        echo '===MEM===';
        free -b | grep Mem;
        echo '===DISK===';
        df -B1 /;
        echo '===GPU===';
        nvidia-smi --query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw --format=csv,noheader,nounits;
    """)

    sections = {}
    current = None
    for line in raw.splitlines():
        if line.startswith('===') and line.endswith('==='):
            current = line.strip('=')
            sections[current] = []
        elif current:
            sections[current].append(line)

    stats = {}

    try:
        cpu_user = float(sections.get('CPU', ['0'])[0])
        stats['cpu'] = {'usage': round(cpu_user, 1)}
    except:
        stats['cpu'] = {'usage': 0}

    try:
        parts = sections.get('MEM', [''])[0].split()
        total, used = int(parts[1]), int(parts[2])
        stats['memory'] = {
            'total': total, 'used': used,
            'percent': round(used / total * 100, 1)
        }
    except:
        stats['memory'] = {'total': 0, 'used': 0, 'percent': 0}

    try:
        parts = sections.get('DISK', ['', ''])[1].split()
        total, used = int(parts[1]), int(parts[2])
        stats['disk'] = {
            'total': total, 'used': used,
            'percent': round(used / total * 100, 1)
        }
    except:
        stats['disk'] = {'total': 0, 'used': 0, 'percent': 0}

    gpus = []
    for line in sections.get('GPU', []):
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split(',')]
        if len(parts) >= 7:
            try:
                gpus.append({
                    'index': int(parts[0]),
                    'name': parts[1],
                    'utilization': float(parts[2]),
                    'memory_used': int(parts[3]),
                    'memory_total': int(parts[4]),
                    'temperature': float(parts[5]),
                    'power': float(parts[6]) if parts[6] != '[N/A]' else 0
                })
            except:
                pass
    stats['gpus'] = gpus
    return stats


HTML = """<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Server Dashboard</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: #0f1117; color: #e2e8f0; font-family: 'SF Pro Display', -apple-system, sans-serif; padding: 24px; }
  h1 { font-size: 20px; font-weight: 600; margin-bottom: 24px; color: #f8fafc; }
  h1 span { color: #64748b; font-weight: 400; font-size: 14px; margin-left: 12px; }

  /* Tabs */
  .tabs { display: flex; gap: 4px; margin-bottom: 24px; border-bottom: 1px solid #2d3148; padding-bottom: 0; }
  .tab { padding: 8px 20px; border-radius: 8px 8px 0 0; cursor: pointer; font-size: 14px; color: #64748b; border: 1px solid transparent; border-bottom: none; position: relative; bottom: -1px; }
  .tab.active { color: #f8fafc; background: #1e2130; border-color: #2d3148; }
  .tab-content { display: none; }
  .tab-content.active { display: block; }

  /* Cards */
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; margin-bottom: 16px; }
  .card { background: #1e2130; border-radius: 12px; padding: 20px; border: 1px solid #2d3148; }
  .card-title { font-size: 12px; color: #64748b; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 12px; }
  .big-number { font-size: 36px; font-weight: 700; line-height: 1; margin-bottom: 8px; }
  .sub { font-size: 12px; color: #64748b; margin-top: 4px; }
  .bar-wrap { background: #0f1117; border-radius: 6px; height: 8px; margin-top: 12px; overflow: hidden; }
  .bar { height: 100%; border-radius: 6px; transition: width 0.4s ease; }
  .green { color: #4ade80; } .bar.green { background: #4ade80; }
  .yellow { color: #facc15; } .bar.yellow { background: #facc15; }
  .red { color: #f87171; } .bar.red { background: #f87171; }
  .blue { color: #60a5fa; } .bar.blue { background: #60a5fa; }

  /* Server cards */
  .server-card { background: #1e2130; border-radius: 12px; padding: 24px; border: 1px solid #2d3148; margin-bottom: 16px; }
  .server-header { display: flex; align-items: center; gap: 12px; margin-bottom: 20px; }
  .server-name { font-size: 18px; font-weight: 700; }
  .server-desc { font-size: 13px; color: #64748b; margin-top: 2px; }
  .badge { font-size: 11px; padding: 3px 10px; border-radius: 20px; background: #1a2744; color: #60a5fa; border: 1px solid #1e3a6e; }
  .info-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 12px; margin-bottom: 20px; }
  .info-item { background: #0f1117; border-radius: 8px; padding: 12px 16px; }
  .info-label { font-size: 11px; color: #64748b; margin-bottom: 4px; text-transform: uppercase; letter-spacing: 0.05em; }
  .info-value { font-size: 14px; font-weight: 600; font-family: 'SF Mono', monospace; word-break: break-all; }
  .info-value.password { color: #f87171; }
  .cmd-box { background: #0f1117; border-radius: 8px; padding: 14px 16px; display: flex; align-items: center; justify-content: space-between; gap: 12px; border: 1px solid #2d3148; }
  .cmd-text { font-family: 'SF Mono', monospace; font-size: 13px; color: #4ade80; flex: 1; word-break: break-all; }
  .copy-btn { background: #2d3148; border: 1px solid #3d4168; color: #94a3b8; padding: 6px 14px; border-radius: 6px; cursor: pointer; font-size: 12px; white-space: nowrap; flex-shrink: 0; }
  .copy-btn:hover { background: #3d4168; color: #e2e8f0; }
  .copy-btn.copied { background: #14532d; border-color: #166534; color: #4ade80; }
  .section-label { font-size: 11px; color: #64748b; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 8px; }
  .proxy-badge { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; color: #94a3b8; background: #1e2130; border: 1px solid #2d3148; border-radius: 6px; padding: 4px 10px; }

  /* GPU cards */
  .gpu-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; margin-bottom: 16px; }
  .gpu-card { background: #1e2130; border-radius: 12px; padding: 20px; border: 1px solid #2d3148; }
  .gpu-name { font-size: 13px; font-weight: 600; margin-bottom: 16px; color: #94a3b8; }
  .gpu-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
  .gpu-label { font-size: 12px; color: #64748b; }
  .gpu-val { font-size: 13px; font-weight: 600; }

  .refresh-btn { background: #2d3148; border: 1px solid #3d4168; color: #94a3b8; padding: 8px 16px; border-radius: 8px; cursor: pointer; font-size: 13px; }
  .refresh-btn:hover { background: #3d4168; color: #e2e8f0; }
  .footer { margin-top: 16px; font-size: 12px; color: #374151; text-align: right; }
  #status { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #4ade80; margin-right: 6px; }
  #status.loading { background: #facc15; }
  #status.error { background: #f87171; }
</style>
</head>
<body>
<h1>Server Dashboard</h1>

<div class="tabs">
  <div class="tab active" onclick="switchTab('connections')">连接信息</div>
  <div class="tab" onclick="switchTab('monitor')">QuServer 监控 <span id="status" style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#4ade80;margin-left:6px;vertical-align:middle;"></span></div>
</div>

<!-- 连接信息 Tab -->
<div class="tab-content active" id="tab-connections">
  <div id="server-list"></div>
</div>

<!-- 监控 Tab -->
<div class="tab-content" id="tab-monitor">
  <div class="grid">
    <div class="card">
      <div class="card-title">CPU 使用率</div>
      <div class="big-number" id="cpu-val">--</div>
      <div class="sub">Intel Xeon Platinum 8352V · 72 核</div>
      <div class="bar-wrap"><div class="bar" id="cpu-bar" style="width:0%"></div></div>
    </div>
    <div class="card">
      <div class="card-title">内存</div>
      <div class="big-number blue" id="mem-val">--</div>
      <div class="sub" id="mem-sub">-- / 503 GB</div>
      <div class="bar-wrap"><div class="bar blue" id="mem-bar" style="width:0%"></div></div>
    </div>
    <div class="card">
      <div class="card-title">磁盘 /</div>
      <div class="big-number" id="disk-val">--</div>
      <div class="sub" id="disk-sub">-- / 1 TB</div>
      <div class="bar-wrap"><div class="bar" id="disk-bar" style="width:0%"></div></div>
    </div>
  </div>
  <div class="gpu-grid" id="gpu-grid"></div>
  <div class="footer">
    <button class="refresh-btn" onclick="refreshMonitor()">刷新</button>
    &nbsp; 自动刷新每 10 秒 &nbsp; <span id="last-update">loading...</span>
  </div>
</div>

<script>
const SERVERS = """ + json.dumps(SERVERS, ensure_ascii=False) + """;

function switchTab(name) {
  document.querySelectorAll('.tab').forEach((t, i) => {
    t.classList.toggle('active', ['connections','monitor'][i] === name);
  });
  document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
}

function copy(text, btn) {
  navigator.clipboard.writeText(text).then(() => {
    btn.textContent = '已复制';
    btn.classList.add('copied');
    setTimeout(() => { btn.textContent = '复制'; btn.classList.remove('copied'); }, 1500);
  });
}

function renderServers() {
  const el = document.getElementById('server-list');
  el.innerHTML = SERVERS.map(s => `
    <div class="server-card">
      <div class="server-header">
        <div>
          <div class="server-name">${s.name}</div>
          <div class="server-desc">${s.desc}</div>
        </div>
      </div>
      <div class="info-grid">
        <div class="info-item">
          <div class="info-label">主机地址</div>
          <div class="info-value">${s.host}</div>
        </div>
        <div class="info-item">
          <div class="info-label">用户名</div>
          <div class="info-value">${s.user}</div>
        </div>
        <div class="info-item">
          <div class="info-label">密码</div>
          <div class="info-value password">${s.password}</div>
        </div>
        <div class="info-item">
          <div class="info-label">端口</div>
          <div class="info-value">${s.port}</div>
        </div>
        ${s.proxy ? `<div class="info-item">
          <div class="info-label">跳板机</div>
          <div class="info-value" style="color:#94a3b8">${s.proxy}</div>
        </div>` : ''}
      </div>
      <div class="section-label">SSH 命令</div>
      <div class="cmd-box">
        <div class="cmd-text">${s.ssh_cmd}</div>
        <button class="copy-btn" onclick="copy('${s.ssh_cmd}', this)">复制</button>
      </div>
    </div>
  `).join('');
}

function fmt(bytes) {
  if (bytes > 1e12) return (bytes/1e12).toFixed(1) + ' TB';
  if (bytes > 1e9)  return (bytes/1e9).toFixed(1) + ' GB';
  return (bytes/1e6).toFixed(0) + ' MB';
}
function colorClass(pct) {
  if (pct < 60) return 'green';
  if (pct < 85) return 'yellow';
  return 'red';
}

function refreshMonitor() {
  document.getElementById('status').className = 'loading';
  fetch('/api/stats').then(r => r.json()).then(d => {
    document.getElementById('last-update').textContent = new Date().toLocaleTimeString('zh-CN') + ' 更新';
    document.getElementById('status').style.background = '#4ade80';
    document.getElementById('status').className = '';

    const cp = d.cpu.usage, cc = colorClass(cp);
    document.getElementById('cpu-val').textContent = cp + '%';
    document.getElementById('cpu-val').className = 'big-number ' + cc;
    const cb = document.getElementById('cpu-bar');
    cb.style.width = cp + '%'; cb.className = 'bar ' + cc;

    const mp = d.memory.percent;
    document.getElementById('mem-val').textContent = mp + '%';
    document.getElementById('mem-sub').textContent = fmt(d.memory.used) + ' / ' + fmt(d.memory.total);
    document.getElementById('mem-bar').style.width = mp + '%';

    const dp = d.disk.percent, dc = colorClass(dp);
    document.getElementById('disk-val').textContent = dp + '%';
    document.getElementById('disk-val').className = 'big-number ' + dc;
    document.getElementById('disk-sub').textContent = fmt(d.disk.used) + ' / ' + fmt(d.disk.total);
    const db = document.getElementById('disk-bar');
    db.style.width = dp + '%'; db.className = 'bar ' + dc;

    document.getElementById('gpu-grid').innerHTML = d.gpus.map(g => {
      const up = g.utilization, uc = colorClass(up);
      const mp2 = Math.round(g.memory_used / g.memory_total * 100), mc2 = colorClass(mp2);
      return `<div class="gpu-card">
        <div class="gpu-name">GPU ${g.index} · ${g.name}</div>
        <div class="gpu-row"><span class="gpu-label">计算占用</span><span class="gpu-val ${uc}">${up}%</span></div>
        <div class="bar-wrap"><div class="bar ${uc}" style="width:${up}%"></div></div><br>
        <div class="gpu-row"><span class="gpu-label">显存</span><span class="gpu-val ${mc2}">${g.memory_used} / ${g.memory_total} MiB</span></div>
        <div class="bar-wrap"><div class="bar ${mc2}" style="width:${mp2}%"></div></div><br>
        <div class="gpu-row"><span class="gpu-label">温度</span><span class="gpu-val">${g.temperature} °C</span></div>
        <div class="gpu-row"><span class="gpu-label">功耗</span><span class="gpu-val">${g.power.toFixed(0)} W</span></div>
      </div>`;
    }).join('');
  }).catch(() => {
    document.getElementById('status').style.background = '#f87171';
    document.getElementById('last-update').textContent = '连接失败';
  });
}

renderServers();
refreshMonitor();
setInterval(refreshMonitor, 10000);
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(HTML.encode())
        elif path == '/api/stats':
            try:
                data = fetch_stats()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(data).encode())
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(str(e).encode())
        else:
            self.send_response(404)
            self.end_headers()


if __name__ == '__main__':
    port = 8765
    server = HTTPServer(('127.0.0.1', port), Handler)
    print(f"Server Dashboard running at http://localhost:{port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
