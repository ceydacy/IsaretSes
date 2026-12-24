"""Bütün API'lerin kullandığı ortak JSON yanıt biçimi."""
from flask import jsonify


def success_response(data=None, message="İşlem başarılı.", status=200):
    body = {
        "success": True,
        "message": message,
        "data": {} if data is None else data,
    }
    return jsonify(body), status


def error_response(message, error_code, status, data=None):
    body = {"success": False, "message": message, "error_code": error_code}
    if data is not None:
        body["data"] = data
    return jsonify(body), status
