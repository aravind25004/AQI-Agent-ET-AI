from flask import Flask, jsonify, request

app = Flask(__name__)

print("imported!")
from data_ingest.cpcb_openaq import bp as cpcb_bp
from data_ingest.weather_wind import bp as wind_bp
from data_ingest.fire_hotspots import bp as fire_bp
app.register_blueprint(cpcb_bp)
app.register_blueprint(wind_bp)
app.register_blueprint(fire_bp)

@app.route('/')
def home():
    return "Welcome to the Flask API tutorial!"

if __name__ == '__main__':
    print(app.url_map)
    app.run(debug=True)