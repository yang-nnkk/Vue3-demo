"""销售数据模型：存储从 Excel/CSV 解析出的每日销售明细。"""
from datetime import datetime
from extensions import db

# 销售数据模型
class SalesData(db.Model):
    __tablename__ = "sales_data"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)   # 主键
    file_id = db.Column(db.Integer, db.ForeignKey("upload_files.id", ondelete="CASCADE"), nullable=False)       # 来源文件 ID
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False)        # 商品 ID
    product_name = db.Column(db.String(100), nullable=False)            # 商品名（冗余存储，方便查询）
    sale_date = db.Column(db.Date, nullable=False)                      # 销售日期
    sale_quantity = db.Column(db.Numeric(10, 2), default=0)             # 销售数量
    sale_amount = db.Column(db.Numeric(12, 2), default=0)              # 销售金额（元）
    create_time = db.Column(db.DateTime, default=datetime.now)          # 入库时间
