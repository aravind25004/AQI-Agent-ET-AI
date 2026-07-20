from flask import Flask, request, jsonify
from services.feature_builder import build_features
from services.attribution_engine import calculate_sources
from services.recommendation_engine import generate_recommendations
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "service": "Source Attribution API",
        "status": "Running"
    })


@app.route("/predict", methods=["POST"])
def predict():

    try:
        data = request.get_json()

        if not data:
            return jsonify({"error": "Request body is required"}), 400

        if "latitude" not in data or "longitude" not in data:
            return jsonify({"error": "latitude and longitude are required"}), 400

        lat = float(data["latitude"])
        lon = float(data["longitude"])

        features = build_features(lat, lon)

        sources = calculate_sources(features)

        recommendations = generate_recommendations(sources)

        response = {
            "location": {
                "latitude": lat,
                "longitude": lon
            },
            "features": features,
            "source_contribution": sources,
            "recommendations": recommendations
        }

        return jsonify(response)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)