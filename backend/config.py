"""读取 .env 环境变量，拼接数据库连接串，配置上传参数。"""
import os
import urllib.parse
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Config:
    SECRET_KEY = os.environ["SECRET_KEY"]

    # MySQL 连接信息（必须从 .env 读取）
    DB_HOST = os.environ["DB_HOST"]
    DB_PORT = os.getenv("DB_PORT", "3306")
    DB_USER = os.environ["DB_USER"]
    DB_PASSWORD = os.environ["DB_PASSWORD"]
    DB_NAME = os.environ["DB_NAME"]

    # SQLAlchemy 连接串（pymysql 驱动 + utf8mb4）
    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{DB_USER}:{urllib.parse.quote_plus(DB_PASSWORD)}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        "?charset=utf8mb4"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False  # 设为 True 可在控制台打印每条 SQL

    # 文件上传配置
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    MAX_CONTENT_LENGTH = 20 * 1024 * 1024  # 最大 20 MB
    ALLOWED_EXTENSIONS = {"xlsx", "xls", "csv"}  # 允许的文件格式
