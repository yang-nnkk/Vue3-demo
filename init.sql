-- ============================================================
-- 超市饮料销售预测系统 - 数据库初始化脚本
-- 目标数据库: MySQL (beverage_forecast)
-- ============================================================

CREATE DATABASE IF NOT EXISTS `beverage_forecast`
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_general_ci;

USE `beverage_forecast`;

-- ============================================================
-- 1. upload_files（上传文件表）
--    存储用户上传的 Excel/CSV 文件元信息
-- ============================================================
CREATE TABLE IF NOT EXISTS `upload_files` (
    `id`            INT            NOT NULL AUTO_INCREMENT                           COMMENT '主键',
    `file_name`     VARCHAR(255)   NOT NULL                                          COMMENT '原始文件名',
    `file_path`     VARCHAR(500)   NOT NULL                                          COMMENT '磁盘存储路径（UUID前缀）',
    `file_type`     VARCHAR(20)    NOT NULL                                          COMMENT '文件格式: xlsx / xls / csv',
    `file_size`     BIGINT         NOT NULL DEFAULT 0                                COMMENT '文件大小（字节）',
    `record_count`  INT            NOT NULL DEFAULT 0                                COMMENT '解析出的销售记录条数',
    `product_count` INT            NOT NULL DEFAULT 0                                COMMENT '涉及的商品种类数',
    `status`        SMALLINT       NOT NULL DEFAULT 1                                COMMENT '解析状态: 1=成功 0=失败',
    `error_msg`     VARCHAR(500)   DEFAULT NULL                                      COMMENT '解析失败原因',
    `upload_time`   DATETIME       DEFAULT CURRENT_TIMESTAMP                         COMMENT '上传时间',
    `remark`        VARCHAR(500)   DEFAULT NULL                                      COMMENT '用户备注',
    PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='上传文件表';

-- ============================================================
-- 2. products（商品表）
--    去重记录每种商品名称，上传文件解析时自动创建
-- ============================================================
CREATE TABLE IF NOT EXISTS `products` (
    `id`                    INT            NOT NULL AUTO_INCREMENT                           COMMENT '主键',
    `product_name`          VARCHAR(100)   NOT NULL                                          COMMENT '商品名称（唯一）',
    `category`              VARCHAR(50)    NOT NULL DEFAULT '通用'                            COMMENT '所属分类',
    `first_appear_file_id`  INT            DEFAULT NULL                                      COMMENT '首次出现的文件ID',
    `create_time`           DATETIME       DEFAULT CURRENT_TIMESTAMP                         COMMENT '创建时间',
    `update_time`           DATETIME       DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '最后更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_product_name` (`product_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='商品表';

-- ============================================================
-- 3. sales_data（销售数据表）
--    解析后的逐日销售明细，是 ARIMA 预测的数据源
-- ============================================================
CREATE TABLE IF NOT EXISTS `sales_data` (
    `id`            INT            NOT NULL AUTO_INCREMENT                           COMMENT '主键',
    `file_id`       INT            NOT NULL                                          COMMENT '来源文件ID (FK → upload_files.id)',
    `product_id`    INT            NOT NULL                                          COMMENT '商品ID (FK → products.id)',
    `product_name`  VARCHAR(100)   NOT NULL                                          COMMENT '商品名（冗余存储，方便查询）',
    `sale_date`     DATE           NOT NULL                                          COMMENT '销售日期',
    `sale_quantity` DECIMAL(10,2)  NOT NULL DEFAULT 0.00                             COMMENT '销售数量',
    `sale_amount`   DECIMAL(12,2)  NOT NULL DEFAULT 0.00                             COMMENT '销售金额（元）',
    `create_time`   DATETIME       DEFAULT CURRENT_TIMESTAMP                         COMMENT '入库时间',
    PRIMARY KEY (`id`),
    KEY `idx_sales_file_id`    (`file_id`),
    KEY `idx_sales_product_id` (`product_id`),
    KEY `idx_sales_date`       (`sale_date`),
    CONSTRAINT `fk_sales_file`    FOREIGN KEY (`file_id`)    REFERENCES `upload_files` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_sales_product` FOREIGN KEY (`product_id`) REFERENCES `products`     (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='销售数据表';

-- ============================================================
-- 4. prediction_tasks（预测任务表）
--    记录每次 ARIMA 预测任务的参数、状态和结果
-- ============================================================
CREATE TABLE IF NOT EXISTS `prediction_tasks` (
    `id`                    INT            NOT NULL AUTO_INCREMENT                           COMMENT '主键',
    `task_name`             VARCHAR(200)   NOT NULL                                          COMMENT '任务名称',
    `file_id`               INT            DEFAULT NULL                                      COMMENT '来源文件ID（合并预测为NULL）',
    `prediction_type`       VARCHAR(20)    NOT NULL DEFAULT 'single'                         COMMENT '预测类型: single=单文件 merge=多文件合并',
    `predict_days`          INT            NOT NULL DEFAULT 30                               COMMENT '预测天数（7~90）',
    `product_count`         INT            NOT NULL DEFAULT 0                                COMMENT '成功建模的商品数',
    `arima_params`          TEXT           DEFAULT NULL                                      COMMENT '各商品最优ARIMA参数（JSON字符串）',
    `selected_product_ids`  TEXT           DEFAULT NULL                                      COMMENT '用户选中的商品ID列表（JSON数组）',
    `status`                SMALLINT       NOT NULL DEFAULT 0                                COMMENT '任务状态: 0=运行中 1=已完成 2=失败',
    `error_msg`             VARCHAR(500)   DEFAULT NULL                                      COMMENT '失败原因',
    `start_time`            DATETIME       DEFAULT CURRENT_TIMESTAMP                         COMMENT '开始时间',
    `end_time`              DATETIME       DEFAULT NULL                                      COMMENT '结束时间',
    `create_time`           DATETIME       DEFAULT CURRENT_TIMESTAMP                         COMMENT '创建时间',
    PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='预测任务表';

-- ============================================================
-- 5. prediction_results（预测结果表）
--    存储每个商品每天的历史拟合值和未来预测值
-- ============================================================
CREATE TABLE IF NOT EXISTS `prediction_results` (
    `id`              INT            NOT NULL AUTO_INCREMENT                           COMMENT '主键',
    `task_id`         INT            NOT NULL                                          COMMENT '所属任务ID (FK → prediction_tasks.id)',
    `product_id`      INT            NOT NULL                                          COMMENT '商品ID (FK → products.id)',
    `product_name`    VARCHAR(100)   NOT NULL                                          COMMENT '商品名（冗余存储）',
    `date`            DATE           NOT NULL                                          COMMENT '该条结果对应的日期',
    `actual_value`    DECIMAL(12,2)  DEFAULT NULL                                      COMMENT '实际销量（历史数据才有）',
    `predicted_value` DECIMAL(12,2)  DEFAULT NULL                                      COMMENT '预测/拟合值',
    `lower_bound`     DECIMAL(12,2)  DEFAULT NULL                                      COMMENT '95%置信区间下界',
    `upper_bound`     DECIMAL(12,2)  DEFAULT NULL                                      COMMENT '95%置信区间上界',
    `result_type`     VARCHAR(20)    NOT NULL                                          COMMENT '类型: history=历史拟合 forecast=未来预测',
    `create_time`     DATETIME       DEFAULT CURRENT_TIMESTAMP                         COMMENT '写入时间',
    PRIMARY KEY (`id`),
    KEY `idx_result_task_id`    (`task_id`),
    KEY `idx_result_product_id` (`product_id`),
    KEY `idx_result_date`       (`date`),
    CONSTRAINT `fk_result_task`    FOREIGN KEY (`task_id`)    REFERENCES `prediction_tasks` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_result_product` FOREIGN KEY (`product_id`) REFERENCES `products`         (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='预测结果表';

-- ============================================================
-- 6. merge_task_files（合并任务-文件关联表）
--    多文件合并预测时的关联记录（多对多中间表）
-- ============================================================
CREATE TABLE IF NOT EXISTS `merge_task_files` (
    `id`          INT      NOT NULL AUTO_INCREMENT       COMMENT '主键',
    `task_id`     INT      NOT NULL                      COMMENT '预测任务ID (FK → prediction_tasks.id)',
    `file_id`     INT      NOT NULL                      COMMENT '上传文件ID (FK → upload_files.id)',
    `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP     COMMENT '创建时间',
    PRIMARY KEY (`id`),
    KEY `idx_mtf_task_id` (`task_id`),
    KEY `idx_mtf_file_id` (`file_id`),
    CONSTRAINT `fk_mtf_task` FOREIGN KEY (`task_id`) REFERENCES `prediction_tasks` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_mtf_file` FOREIGN KEY (`file_id`) REFERENCES `upload_files`   (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='合并任务文件关联表';
