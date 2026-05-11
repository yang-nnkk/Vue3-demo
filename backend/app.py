"""
Flask 应用入口：创建实例、注册路由、初始化数据库。

启动: cd backend && python app.py
"""
import os
import logging
from flask import Flask
from config import Config
from extensions import db, cors


def create_app(config_class=Config) -> Flask:
    """Flask 工厂函数，创建并配置应用实例。"""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 上传目录不存在就创建
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # 日志格式: 时间 [级别] 模块: 消息
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    # 注册 SQLAlchemy 和 CORS 扩展
    db.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": os.getenv("CORS_ORIGINS", "http://localhost:5173")}})

    # 注册三个蓝图路由
    from routes.file_routes import file_bp
    from routes.task_routes import task_bp
    from routes.dashboard_routes import dashboard_bp
    from routes.product_routes import product_bp

    app.register_blueprint(file_bp)       # 文件上传/删除
    app.register_blueprint(task_bp)       # 预测任务管理
    app.register_blueprint(dashboard_bp)  # 首页统计数据
    app.register_blueprint(product_bp)    # 商品管理

    # 启动时自动建表（表已存在则跳过）
    with app.app_context():
        db.create_all()
        # 清理孤立商品（没有对应销售数据的商品记录）
        from models.product import Product
        from models.sales_data import SalesData
        from sqlalchemy import func as sa_func
        try:
            referenced = db.session.query(SalesData.product_id).distinct().subquery()
            deleted = Product.query.filter(~Product.id.in_(referenced)).delete(synchronize_session=False)
            if deleted:
                db.session.commit()
                app.logger.info("启动时清理孤立商品: %d 条", deleted)
        except Exception:
            db.session.rollback()

    app.logger.info("✅ Flask 应用启动成功 — 监听端口 5000")
    return app


if __name__ == "__main__":
    flask_app = create_app()
    # use_reloader=False 避免 watchdog 版本冲突
    flask_app.run(host="127.0.0.1", port=5000, debug=os.getenv("FLASK_DEBUG", "false").lower() == "true", use_reloader=False)
