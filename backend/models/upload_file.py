"""上传文件模型：记录用户上传的 Excel/CSV 文件信息。"""
from datetime import datetime
from extensions import db

# 上传文件模型
class UploadFile(db.Model):
    __tablename__ = "upload_files"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)   # 主键
    file_name = db.Column(db.String(255), nullable=False)               # 原始文件名
    file_path = db.Column(db.String(500), nullable=False)               # 磁盘存储路径
    file_type = db.Column(db.String(20), nullable=False)                # 文件格式: xlsx / xls / csv
    file_size = db.Column(db.BigInteger, default=0)                     # 文件大小（字节）
    record_count = db.Column(db.Integer, default=0)                     # 解析出的销售记录条数
    product_count = db.Column(db.Integer, default=0)                    # 涉及的商品种类数
    status = db.Column(db.SmallInteger, default=1)                      # 解析状态: 1=成功 0=失败
    error_msg = db.Column(db.String(500), nullable=True)                # 解析失败原因
    upload_time = db.Column(db.DateTime, default=datetime.now)          # 上传时间
    remark = db.Column(db.String(500), nullable=True)                   # 用户备注

    def to_dict(self):
        """转为字典，供 JSON 接口返回。"""
        return {
            "id": self.id,
            "file_name": self.file_name,
            "file_type": self.file_type,
            "file_size": self.file_size,
            "record_count": self.record_count,
            "product_count": self.product_count,
            "status": self.status,
            "error_msg": self.error_msg,
            "upload_time": self.upload_time.strftime("%Y-%m-%d %H:%M:%S") if self.upload_time else None,
            "remark": self.remark or "",
        }
