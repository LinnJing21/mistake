import sys
import os
# 使用系统已安装的包（lib中的numpy等与Python 3.12不兼容）
# sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'lib'))

from app import create_app, db
from app.models import User, ItemType, Location

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {'db': db, 'User': User, 'ItemType': ItemType, 'Location': Location}

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        # 初始化物品类型
        if not ItemType.query.first():
            item_types = ['手机', '钱包', '证件', '钥匙', '书包', '电脑', '耳机', '其他']
            for name in item_types:
                db.session.add(ItemType(name=name))
        
        # 初始化地点
        if not Location.query.first():
            locations = [
                {'name': '图书馆', 'category': '学习场所'},
                {'name': '教学楼A座', 'category': '教学场所'},
                {'name': '教学楼B座', 'category': '教学场所'},
                {'name': '食堂', 'category': '餐饮场所'},
                {'name': '体育馆', 'category': '体育场所'},
                {'name': '宿舍区', 'category': '住宿场所'},
                {'name': '校门口', 'category': '出入口'},
                {'name': '操场', 'category': '体育场所'},
                {'name': '实验室', 'category': '教学场所'},
                {'name': '办公楼', 'category': '办公场所'}
            ]
            for loc in locations:
                db.session.add(Location(name=loc['name'], category=loc['category']))
        
        # 创建默认管理员
        if not User.query.filter_by(user_id='admin001').first():
            admin = User(
                user_id='admin001',
                name='管理员',
                email='admin@example.com',
                role='admin',
                department='信息中心'
            )
            admin.set_password('admin123')
            db.session.add(admin)
        
        # 创建普通用户账号
        if not User.query.filter_by(user_id='2021001').first():
            user = User(
                user_id='2021001',
                name='张三',
                email='zhangsan@example.com',
                role='student',
                department='计算机学院',
                phone='13800138001'
            )
            user.set_password('user123')
            db.session.add(user)
        
        if not User.query.filter_by(user_id='2021002').first():
            user2 = User(
                user_id='2021002',
                name='李四',
                email='lisi@example.com',
                role='student',
                department='软件学院',
                phone='13800138002'
            )
            user2.set_password('user123')
            db.session.add(user2)
        
        db.session.commit()
    
    app.run(host='0.0.0.0', port=5000, debug=True)
