import multiprocessing

# 绑定地址和端口
bind = "0.0.0.0:8000"

# 工作进程数
workers = multiprocessing.cpu_count() * 2 + 1

# 工作模式
worker_class = "sync"

# 超时时间
timeout = 120

# 保持连接时间
keepalive = 5

# 最大请求数
max_requests = 1000
max_requests_jitter = 50

# 日志配置
accesslog = "/var/log/gunicorn/access.log"
errorlog = "/var/log/gunicorn/error.log"
loglevel = "info"

# 进程名称
proc_name = "lost_found"

# 守护进程模式
daemon = False
