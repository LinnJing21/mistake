#!/bin/bash

# 阿里云ECS部署脚本

APP_NAME="lost_found"
APP_DIR="/var/www/$APP_NAME"
USER="www-data"

echo "===== 开始部署 $APP_NAME ====="

# 1. 更新系统
echo "[1/8] 更新系统..."
sudo apt-get update -y
sudo apt-get upgrade -y

# 2. 安装依赖
echo "[2/8] 安装系统依赖..."
sudo apt-get install -y python3 python3-pip python3-venv nginx git supervisor

# 3. 创建应用目录
echo "[3/8] 创建应用目录..."
sudo mkdir -p $APP_DIR
sudo chown -R $USER:$USER $APP_DIR

# 4. 克隆代码（或者上传代码）
echo "[4/8] 部署代码..."
# 如果是git仓库，取消下面注释
# git clone https://github.com/LinnJing21/mistake.git $APP_DIR
# 或者使用scp/rsync上传代码到 $APP_DIR

cd $APP_DIR

# 5. 创建虚拟环境并安装依赖
echo "[5/8] 安装Python依赖..."
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn

# 6. 初始化数据库
echo "[6/8] 初始化数据库..."
export FLASK_APP=run.py
flask db upgrade 2>/dev/null || true
python -c "from app import create_app, db; app = create_app(); app.app_context().push(); db.create_all()"

# 7. 配置Supervisor
echo "[7/8] 配置Supervisor..."
sudo tee /etc/supervisor/conf.d/$APP_NAME.conf > /dev/null <<EOF
[program:$APP_NAME]
directory=$APP_DIR
command=$APP_DIR/venv/bin/gunicorn -c gunicorn.conf.py run:app
user=$USER
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/gunicorn/$APP_NAME.log
EOF

sudo mkdir -p /var/log/gunicorn
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start $APP_NAME

# 8. 配置Nginx
echo "[8/8] 配置Nginx..."
sudo cp nginx.conf /etc/nginx/sites-available/$APP_NAME
sudo ln -sf /etc/nginx/sites-available/$APP_NAME /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl restart nginx
sudo systemctl enable nginx

echo "===== 部署完成 ====="
echo "应用地址: http://你的服务器IP"
echo ""
echo "常用命令:"
echo "  查看日志: sudo tail -f /var/log/gunicorn/$APP_NAME.log"
echo "  重启应用: sudo supervisorctl restart $APP_NAME"
echo "  重启Nginx: sudo systemctl restart nginx"
