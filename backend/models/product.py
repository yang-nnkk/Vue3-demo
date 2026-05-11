"""商品模型：去重记录每种商品名称，新建商品时自动注册。"""
from datetime import datetime
from extensions import db

# 商品模型
class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)                   # 主键
    product_name = db.Column(db.String(100), nullable=False, unique=True)               # 商品名（唯一）
    category = db.Column(db.String(50), default="通用")                                  # 所属分类
    first_appear_file_id = db.Column(db.Integer, nullable=True)                          # 首次出现的文件 ID
    create_time = db.Column(db.DateTime, default=datetime.now)                           # 创建时间
    update_time = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)    # 最后更新时间

    def to_dict(self):
        """转为字典，供 JSON 接口返回。"""
        return {
            "id": self.id,
            "product_name": self.product_name,
            "category": self.category,
            "create_time": self.create_time.strftime("%Y-%m-%d %H:%M:%S") if self.create_time else None,
        }
