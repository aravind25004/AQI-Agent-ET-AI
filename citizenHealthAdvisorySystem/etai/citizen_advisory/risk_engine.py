from typing import Dict


AQI_BANDS = [
    (0, 50, "Good", 0),
    (51, 100, "Satisfactory", 1),
    (101, 200, "Moderate", 2),
    (201, 300, "Poor", 3),
    (301, 400, "Very Poor", 4),
    (401, 500, "Severe", 5),
]


def classify_aqi(aqi: int) -> Dict[str, int | str]:
    for lower, upper, label, severity in AQI_BANDS:
        if lower <= aqi <= upper:
            return {"label": label, "severity": severity}
    return {"label": "Out of Range", "severity": 5}


def vulnerability_score(vulnerability: Dict[str, float]) -> float:
    # Weighted index tuned for demo behavior and can be calibrated with public-health data.
    score = 0.0
    score += min(vulnerability.get("hospitals", 0) / 10, 1.0) * 15
    score += min(vulnerability.get("schools", 0) / 50, 1.0) * 20
    score += min(vulnerability.get("elderly_percent", 0) / 15, 1.0) * 20
    score += min(vulnerability.get("outdoor_workers_estimate", 0) / 2000, 1.0) * 20
    score += min(vulnerability.get("respiratory_cases_per_10k", 0) / 300, 1.0) * 25
    return round(score, 2)


def compute_risk(aqi: int, vulnerability: Dict[str, float]) -> Dict[str, float | str]:
    aqi_bucket = classify_aqi(aqi)
    v_score = vulnerability_score(vulnerability)

    # AQI drives acute exposure risk while vulnerability index amplifies ward-level impact.
    risk_score = min(100.0, round((aqi_bucket["severity"] * 12) + (aqi / 500 * 45) + (v_score * 0.43), 2))

    if risk_score >= 75:
        level = "Critical"
    elif risk_score >= 60:
        level = "High"
    elif risk_score >= 40:
        level = "Elevated"
    else:
        level = "Moderate"

    return {
        "aqi_label": aqi_bucket["label"],
        "vulnerability_score": v_score,
        "risk_score": risk_score,
        "risk_level": level,
    }

