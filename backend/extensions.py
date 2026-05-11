"""初始化 SQLAlchemy（ORM）和 CORS（跨域）两个 Flask 扩展。"""
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS

db = SQLAlchemy()    # 数据库操作对象，所有模型继承此对象
cors = CORS()        # 允许前端跨域调用后端接口
