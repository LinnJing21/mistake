# 阿里云ECS部署指南

## 方案一：手动部署（推荐）

### 1. 购买阿里云ECS
- 推荐配置：2核4G，CentOS 8 / Ubuntu 22.04
- 开放端口：22(SSH), 80(HTTP), 443(HTTPS)

### 2. 连接服务器
```bash
ssh root@你的服务器IP
```

### 3. 安装依赖
```bash
# Ubuntu/Debian
apt-get update
apt-get install -y python3 python3-pip python3-venv nginx git supervisor

# CentOS
yum update -y
yum install -y python3 python3-pip nginx git
pip3 install supervisor
```

### 4. 上传代码
```bash
# 本地执行，将代码上传到服务器
scp -r . root@你的服务器IP:/var/www/lost_found/

# 或者使用git克隆
git clone https://github.com/LinnJing21/mistake.git /var/www/lost_found
```

### 5. 运行部署脚本
```bash
cd /var/www/lost_found
chmod +x deploy.sh
sudo ./deploy.sh
```

### 6. 配置环境变量（可选）
```bash
# 编辑环境变量
sudo tee /var/www/lost_found/.env > /dev/null <<EOF
SECRET_KEY=your-secret-key-here
FLASK_ENV=production
EOF
```

### 7. 访问应用
打开浏览器访问：`http://你的服务器IP`

---

## 方案二：Docker部署

### 1. 安装Docker
```bash
curl -fsSL https://get.docker.com | sh
systemctl enable docker
systemctl start docker
```

### 2. 安装Docker Compose
```bash
pip3 install docker-compose
```

### 3. 上传代码
```bash
scp -r . root@你的服务器IP:/var/www/lost_found/
```

### 4. 启动服务
```bash
cd /var/www/lost_found
docker-compose up -d
```

### 5. 初始化数据库
```bash
docker-compose exec web python -c "from app import create_app, db; app = create_app(); app.app_context().push(); db.create_all()"
```

---

## 方案三：使用阿里云轻量应用服务器

1. 购买轻量应用服务器（选择应用镜像：WordPress或空白系统）
2. 连接服务器后按"方案一"步骤部署
3. 在阿里云控制台配置防火墙，开放80端口

---

## 常用维护命令

```bash
# 查看应用日志
sudo tail -f /var/log/gunicorn/lost_found.log

# 重启应用
sudo supervisorctl restart lost_found

# 重启Nginx
sudo systemctl restart nginx

# 查看应用状态
sudo supervisorctl status

# 更新代码后重启
cd /var/www/lost_found
git pull
sudo supervisorctl restart lost_found
```

---

## 配置HTTPS（SSL证书）

使用Certbot免费证书：

```bash
sudo apt-get install -y certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

---

## 注意事项

1. **数据库**：生产环境建议使用MySQL/PostgreSQL替代SQLite
2. **SECRET_KEY**：务必修改生产环境的SECRET_KEY
3. **防火墙**：确保阿里云安全组开放80/443端口
4. **备份**：定期备份数据库和上传文件
