def generate_recommendations(sources):
    recommendations = []

    if sources.get("Traffic", 0) >= 30:
        recommendations.append({
            "source": "Traffic",
            "severity": "High",
            "recommendation": "Reduce vehicle movement during peak hours, promote public transport and optimize traffic signals."
        })
    elif sources.get("Traffic", 0) >= 15:
        recommendations.append({
            "source": "Traffic",
            "severity": "Medium",
            "recommendation": "Monitor congestion and encourage carpooling."
        })

    if sources.get("Industry", 0) >= 30:
        recommendations.append({
            "source": "Industry",
            "severity": "High",
            "recommendation": "Inspect nearby industries, enforce emission norms and reduce stack emissions."
        })
    elif sources.get("Industry", 0) >= 15:
        recommendations.append({
            "source": "Industry",
            "severity": "Medium",
            "recommendation": "Monitor industrial emissions regularly."
        })

    if sources.get("Fire", 0) >= 20:
        recommendations.append({
            "source": "Fire",
            "severity": "High",
            "recommendation": "Investigate fire hotspots immediately and issue public health advisories."
        })
    elif sources.get("Fire", 0) >= 10:
        recommendations.append({
            "source": "Fire",
            "severity": "Medium",
            "recommendation": "Monitor nearby fire activity."
        })

    if sources.get("Weather", 0) >= 20:
        recommendations.append({
            "source": "Weather",
            "severity": "Medium",
            "recommendation": "Unfavourable weather may trap pollutants. Monitor AQI closely."
        })

    if sources.get("Urban", 0) >= 20:
        recommendations.append({
            "source": "Urban",
            "severity": "Medium",
            "recommendation": "Increase urban green buffers and improve ventilation corridors."
        })

    if sources.get("Green", 0) >= 20:
        recommendations.append({
            "source": "Green",
            "severity": "Positive",
            "recommendation": "Green spaces are helping reduce pollution. Preserve and expand them."
        })

    if sources.get("Atmospheric", 0) >= 15:
        recommendations.append({
            "source": "Atmospheric",
            "severity": "Medium",
            "recommendation": "Elevated atmospheric pollutants detected. Continue monitoring satellite indicators."
        })

    if not recommendations:
        recommendations.append({
            "source": "General",
            "severity": "Low",
            "recommendation": "Air quality appears stable. Continue routine monitoring."
        })

    return recommendations


if __name__ == "__main__":
    sample = {
        "Industry": 57.48,
        "Fire": 34.00,
        "Atmospheric": 8.50,
        "Weather": 0.01,
        "Traffic": 0.00,
        "Urban": 0.00,
        "Green": 0.00
    }

    from pprint import pprint
    pprint(generate_recommendations(sample))