"""统一导出所有数据库模型，方便其他模块批量导入。"""
from .upload_file import UploadFile
from .product import Product
from .sales_data import SalesData
from .prediction_task import PredictionTask
from .prediction_result import PredictionResult
from .merge_task_file import MergeTaskFile

__all__ = [
    "UploadFile",
    "Product",
    "SalesData",
    "PredictionTask",
    "PredictionResult",
    "MergeTaskFile",
]
