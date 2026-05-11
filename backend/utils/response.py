"""统一 JSON 响应格式：code=0 成功，code≠0 失败。"""
from flask import jsonify


def ok(data=None, msg="ok"):
    """成功响应: {"code": 0, "data": ..., "msg": "ok"}"""
    return jsonify({"code": 0, "data": data, "msg": msg})


def fail(msg="操作失败", code=-1, status=400):
    """失败响应: {"code": -1, "data": null, "msg": "..."}"""
    resp = jsonify({"code": code, "data": None, "msg": msg})
    resp.status_code = status
    return resp


def not_found(msg="资源不存在"):
    """404 响应: {"code": 404, "data": null, "msg": "..."}"""
    resp = jsonify({"code": 404, "data": None, "msg": msg})
    resp.status_code = 404
    return resp
