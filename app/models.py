from datetime import datetime
from app import db, login_manager
from flask_login import UserMixin

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='student')
    department = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    claims = db.relationship('Claim', backref='claimant', lazy=True)
    
    def set_password(self, password):
        from app import bcrypt
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
    
    def check_password(self, password):
        from app import bcrypt
        return bcrypt.check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role == 'admin'
    
    def is_staff(self):
        return self.role == 'staff'
    
    def is_student(self):
        return self.role == 'student'

class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_code = db.Column(db.String(50), unique=True, nullable=False)
    item_type = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(200), nullable=False)
    found_time = db.Column(db.DateTime, nullable=False)
    photo_path = db.Column(db.String(200))
    status = db.Column(db.String(20), nullable=False, default='pending')
    finder_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    rfid_tag = db.Column(db.String(50), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)
    
    finder = db.relationship('User', foreign_keys=[finder_id], backref='found_items')
    owner = db.relationship('User', foreign_keys=[owner_id], backref='owned_items')
    claims = db.relationship('Claim', backref='item', lazy=True)
    logs = db.relationship('OperationLog', backref='item', lazy=True)
    
    STATUSES = ['pending', 'found', 'claimed', 'returned', 'lost']

class Claim(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('item.id'), nullable=False)
    claimant_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    claim_time = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), nullable=False, default='pending')
    verification_info = db.Column(db.Text)
    admin_note = db.Column(db.Text)
    verified_at = db.Column(db.DateTime)
    
    # 防冒领字段
    item_color = db.Column(db.String(50))  # 物品颜色
    item_brand = db.Column(db.String(100))  # 物品品牌
    item_features = db.Column(db.Text)  # 特殊特征描述
    proof_path = db.Column(db.String(200))  # 凭证照片路径
    risk_score = db.Column(db.Float, default=0.0)  # 风险评分(0-100, 越高越可疑)
    risk_level = db.Column(db.String(20), default='unknown')  # 风险等级: low/medium/high
    pickup_rfid_verified = db.Column(db.Boolean, default=False)  # RFID领取验证
    pickup_time = db.Column(db.DateTime)  # 实际领取时间
    
    STATUSES = ['pending', 'verified', 'approved', 'rejected', 'completed']

class OperationLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('item.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    operation_type = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    related_item_id = db.Column(db.Integer, db.ForeignKey('item.id'))
    related_claim_id = db.Column(db.Integer, db.ForeignKey('claim.id'))
    
    user = db.relationship('User', backref='notifications', lazy=True)

class MatchRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    found_item_id = db.Column(db.Integer, db.ForeignKey('item.id'))
    lost_item_id = db.Column(db.Integer, db.ForeignKey('item.id'))
    score = db.Column(db.Float, nullable=False)
    matched_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_notified = db.Column(db.Boolean, default=False)

class Location(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), unique=True, nullable=False)
    code = db.Column(db.String(50), unique=True)
    category = db.Column(db.String(50))

class ItemType(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    icon = db.Column(db.String(100))
