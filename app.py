"""
BB Strategy - Flask App
Run: python app.py
Open: http://localhost:5002
"""
from flask import Flask, render_template
from flask_cors import CORS
from routes.api_routes_bb import bb_bp

app = Flask(__name__)
CORS(app)
app.register_blueprint(bb_bp)

@app.route('/')
def index():
    return render_template('bb_strategy.html')

if __name__ == '__main__':
    print()
    print('=' * 45)
    print('  BB Strategy System')
    print('  http://localhost:5002')
    print('=' * 45)
    print()
    app.run(host='0.0.0.0', port=5002, debug=False)
