"""预测结果模型：存储 ARIMA 模型的拟合值和未来预测值。"""
from datetime import datetime
import math
from extensions import db

# 预测结果模型
class PredictionResult(db.Model):
    __tablename__ = "prediction_results"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)   # 主键
    task_id = db.Column(db.Integer, db.ForeignKey("prediction_tasks.id", ondelete="CASCADE"), nullable=False)   # 所属任务
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False)        # 对应商品
    product_name = db.Column(db.String(100), nullable=False)            # 商品名（冗余存储）
    date = db.Column(db.Date, nullable=False)                           # 该条结果对应的日期
    actual_value = db.Column(db.Numeric(12, 2), nullable=True)          # 实际销量（历史数据才有）
    predicted_value = db.Column(db.Numeric(12, 2), nullable=True)       # 预测/拟合值
    lower_bound = db.Column(db.Numeric(12, 2), nullable=True)           # 95% 置信区间下界
    upper_bound = db.Column(db.Numeric(12, 2), nullable=True)           # 95% 置信区间上界
    result_type = db.Column(db.String(20), nullable=False)              # 类型: history=历史拟合 forecast=未来预测
    create_time = db.Column(db.DateTime, default=datetime.now)          # 写入时间

    def to_dict(self):
        """转为字典，数值向上取整为整数。"""
        return {
            "date": self.date.strftime("%Y-%m-%d") if self.date else None,
            "actual_value": int(math.ceil(float(self.actual_value))) if self.actual_value is not None else None,
            "predicted_value": int(math.ceil(float(self.predicted_value))) if self.predicted_value is not None else None,
            "lower_bound": max(0, int(math.ceil(float(self.lower_bound)))) if self.lower_bound is not None else None,
            "upper_bound": max(0, int(math.ceil(float(self.upper_bound)))) if self.upper_bound is not None else None,
        }
