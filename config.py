import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///lost_found.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
    QR_CODE_FOLDER = os.path.join(os.path.dirname(__file__), 'qrcodes')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024

    # 校园认证配置
    CAMPUS_ID_PREFIX = '202'
    STAFF_ID_PREFIX = '100'
    
    # 匹配阈值配置
    LOCATION_WEIGHT = 0.4
    TIME_WEIGHT = 0.3
    TYPE_WEIGHT = 0.3
    MATCH_THRESHOLD = 0.7

class ProductionConfig(Config):
    """生产环境配置"""
    DEBUG = False
    SECRET_KEY = os.environ.get('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///lost_found.db'
    
class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
