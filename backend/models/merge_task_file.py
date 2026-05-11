"""合并任务文件关联模型：记录合并预测任务用到了哪些文件。"""
from datetime import datetime
from extensions import db

# 合并预测模型
class MergeTaskFile(db.Model):
    __tablename__ = "merge_task_files"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)   # 主键
    task_id = db.Column(db.Integer, db.ForeignKey("prediction_tasks.id", ondelete="CASCADE"), nullable=False)   # 关联任务
    file_id = db.Column(db.Integer, db.ForeignKey("upload_files.id", ondelete="CASCADE"), nullable=False)       # 关联文件
    create_time = db.Column(db.DateTime, default=datetime.now)          # 创建时间
