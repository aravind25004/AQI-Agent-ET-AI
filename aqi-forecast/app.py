from flask import Flask, jsonify, request,render_template

app = Flask(__name__)

print("imported!")
from data_ingest.cpcb_openaq import bp as cpcb_bp
from data_ingest.weather_wind import bp as wind_bp
from data_ingest.fire_hotspots import bp as fire_bp
from routes.forecast import bp as forecast_bp
from routes.windarrow import bp as windarrow_bp
app.register_blueprint(cpcb_bp)
app.register_blueprint(wind_bp)
app.register_blueprint(fire_bp)
app.register_blueprint(forecast_bp)
app.register_blueprint(windarrow_bp)

@app.route('/')
def home():
    return render_template("dashboard.html")

@app.route('/intro2')
def intro():
    return render_template("intro2.html")

@app.route('/conc')
def conc():
    return render_template("conclusion.html")

if __name__ == '__main__':
    print(app.url_map)
    app.run(debug=True)