"""
Module 18: Mobile Server API
"""
from flask import Flask, jsonify, request

app = Flask(__name__)

@app.route('/status', methods=['GET'])
def get_status():
    return jsonify({"status": "JARVIS Active", "connected": True})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5050)
