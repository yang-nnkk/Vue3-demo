"""预测任务模型：记录每次 ARIMA 预测的参数、状态和结果。"""
from datetime import datetime
import json
from extensions import db

# 预测任务模型
class PredictionTask(db.Model):
    __tablename__ = "prediction_tasks"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)   # 主键
    task_name = db.Column(db.String(200), nullable=False)               # 任务名称
    file_id = db.Column(db.Integer, nullable=True)                      # 单次预测关联的文件 ID（合并预测为 NULL）
    prediction_type = db.Column(db.String(20), default="single")        # 预测类型: single=单文件 merge=多文件合并
    predict_days = db.Column(db.Integer, default=30)                    # 预测天数（7~90）
    product_count = db.Column(db.Integer, default=0)                    # 成功预测的商品数
    arima_params = db.Column(db.Text, nullable=True)                    # 各商品最优 ARIMA 参数（JSON 字符串）
    selected_product_ids = db.Column(db.Text, nullable=True)            # 用户选中的商品 ID 列表（JSON 数组）
    status = db.Column(db.SmallInteger, default=0)                      # 任务状态: 0=进行中 1=已完成 2=失败
    error_msg = db.Column(db.String(500), nullable=True)                # 失败原因
    start_time = db.Column(db.DateTime, default=datetime.now)           # 开始时间
    end_time = db.Column(db.DateTime, nullable=True)                    # 结束时间
    create_time = db.Column(db.DateTime, default=datetime.now)          # 创建时间

    def to_dict(self):
        """转为字典，供 JSON 接口返回。"""
        return {
            "id": self.id,
            "task_name": self.task_name,
            "file_id": self.file_id,
            "prediction_type": self.prediction_type,
            "predict_days": self.predict_days,
            "product_count": self.product_count,
            "arima_params": self.arima_params,
            "status": self.status,
            "error_msg": self.error_msg,
            "start_time": self.start_time.strftime("%Y-%m-%d %H:%M:%S") if self.start_time else None,
            "end_time": self.end_time.strftime("%Y-%m-%d %H:%M:%S") if self.end_time else None,
            "create_time": self.create_time.strftime("%Y-%m-%d %H:%M:%S") if self.create_time else None,
            "selected_product_ids": json.loads(self.selected_product_ids) if self.selected_product_ids else None,
        }
