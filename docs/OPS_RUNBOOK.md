# WebUI-HB 运维 Runbook（阿里云 ECS）

本文档记录在本项目（FastAPI + Celery + Redis + Vue）于 **阿里云 ECS Ubuntu 22.04** 上部署时的**踩坑与成功步骤**，便于在同一台或同类服务器上复现部署、避免重复犯错。

---

## 1. 环境与假设

- **系统**：Ubuntu 22.04 LTS
- **部署用户**：示例为 `davisy`（需具备 `sudo`）
- **项目路径（示例）**：`/home/davisy/webui-hb`
- **服务组件**：`backend`（Uvicorn）、`worker`（Celery）、`redis`、`frontend-web`（Vite 开发服务器，便于快速验证）
- **数据**：SQLite 文件 `backend/app.db`；图片目录 `backend/storage/original`、`backend/storage/result`

---

## 2. 常见错误与规避

### 2.1 部署账号无 sudo

- **现象**：`user is not in the sudoers file`
- **处理**：用 root 将用户加入 sudo 组，或直接使用具备 sudo 的账号部署。

### 2.2 Shell 脚本 CRLF 换行

- **现象**：`/usr/bin/env: 'bash\r': No such file or directory`
- **原因**：在 Windows 编辑的脚本以 CRLF 结尾。
- **处理**：在 Linux 上执行 `sed -i 's/\r$//' script.sh`，或编辑器统一保存为 LF；复杂命令可拆成多条 SSH 命令，避免大段脚本。

### 2.3 包名与发行版不匹配

- **现象**：`Unable to locate package docker-compose-plugin`
- **说明**：部分 Ubuntu 源中可能没有 `docker-compose-plugin`。
- **处理**：使用 `apt install docker.io docker-compose`（Compose v1，命令为 `docker-compose`），或按 Docker 官方文档安装 Docker CE 与 Compose v2。

### 2.4 拉取 Docker Hub 镜像超时

- **现象**：`TLS handshake timeout`、`i/o timeout`
- **处理**：配置 `/etc/docker/daemon.json` 中的 `registry-mirrors`（国内镜像加速），重启 Docker；可先单独 `docker pull` 基础镜像再执行 `docker-compose up`。

### 2.5 前端 API 写死 127.0.0.1

- **现象**：浏览器通过**公网 IP** 访问前端时，注册/登录失败（请求发到用户本机而非服务器）。
- **处理**：`frontend-web/src/api/client.js` 中 `baseURL` 应基于当前页面主机，例如：

  `const apiBaseUrl = \`${window.location.protocol}//${window.location.hostname}:8000/api/v1\`;`

  修改后需重新构建/同步文件并重启前端容器（或进程）。

### 2.6 SSH / 网络偶发断开

- **现象**：`Connection reset by peer`、命令执行中断。
- **处理**：大任务分步执行；网络不稳时重试；长时间任务可用 `screen`/`tmux` 或后台执行。

---

## 3. 成功部署步骤（推荐顺序）

### 3.1 安全组（阿里云控制台）

至少放行（按当前架构）：

- `22/tcp`：SSH
- `8000/tcp`：后端 API（生产建议仅内网或经 Nginx 反代后关闭公网直连）
- `5173/tcp`：前端开发服务器（生产建议改为 Nginx 静态站点后关闭）

`6379`（Redis）**不建议对公网开放**。

### 3.2 上传并解压项目

```bash
mkdir -p /home/davisy/webui-hb
cd /home/davisy/webui-hb
# 将打包文件上传到此目录后：
tar -xzf webui-hb.tar.gz --strip-components=1
```

### 3.3 初始化数据目录与数据库文件

```bash
mkdir -p backend/storage/original backend/storage/result
touch backend/app.db
```

### 3.4 安装 Docker 与 Compose（示例：docker.io + docker-compose）

```bash
sudo apt-get update -y
sudo apt-get install -y docker.io docker-compose
sudo systemctl enable --now docker
sudo usermod -aG docker davisy   # 可选，重新登录后生效
```

验证：

```bash
docker --version
docker-compose --version
```

### 3.5 配置 Docker 镜像加速（推荐）

```bash
sudo mkdir -p /etc/docker
sudo tee /etc/docker/daemon.json <<'EOF'
{"registry-mirrors":["https://docker.m.daocloud.io","https://hub-mirror.c.163.com"]}
EOF
sudo systemctl daemon-reload
sudo systemctl restart docker
```

### 3.6 （可选）预拉基础镜像

```bash
sudo docker pull redis:7-alpine
sudo docker pull python:3.12-slim
sudo docker pull node:22-alpine
```

### 3.7 启动全栈

在项目根目录（含 `docker-compose.yml`）：

```bash
cd /home/davisy/webui-hb
sudo docker-compose up -d --build
sudo docker-compose ps
```

预期：`backend`、`frontend-web`、`redis`、`worker` 均为 Up。

### 3.8 健康检查

在服务器本机：

```bash
curl -sS http://127.0.0.1:8000/health
curl -I -sS http://127.0.0.1:5173
```

浏览器（将 `<公网IP>` 替换为实际 ECS 公网 IP）：

- 前端：`http://<公网IP>:5173`
- API 文档：`http://<公网IP>:8000/docs`
- 健康检查：`http://<公网IP>:8000/health`

### 3.9 公网访问时修复前端 API 地址

若 `client.js` 仍指向 `http://127.0.0.1:8000`，按第 2.5 节修改后，同步到服务器并重启前端容器：

```bash
sudo docker-compose restart frontend-web
```

---

## 4. 常用运维命令

```bash
cd /home/davisy/webui-hb

# 查看状态
sudo docker-compose ps

# 查看日志
sudo docker-compose logs -f backend
sudo docker-compose logs -f worker
sudo docker-compose logs -f frontend-web

# 停止 / 启动
sudo docker-compose down
sudo docker-compose up -d
```

---

## 5. 生产环境建议（后续迭代）

- 修改默认管理员账号与强密码；更换 `SECRET_KEY`。
- 使用 **Nginx** 统一 `80/443`，前端静态构建产物 + 反代 `/api/`，关闭 `5173`、`8000` 公网暴露。
- 数据库由 SQLite 迁移至 **PostgreSQL**；做好 `app.db` 与 `backend/storage/` 的备份与恢复演练。

---

## 6. 默认账号（务必修改）

- 管理员用户名：`admin`
- 初始密码：`admin123`

上线前必须在系统中修改或通过环境初始化策略替换。

---

*文档版本：与仓库当前部署方式一致；若 `docker-compose.yml` 或前端构建方式变更，请同步更新本 Runbook。*
