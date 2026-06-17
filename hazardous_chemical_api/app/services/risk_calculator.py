import math
from typing import List, Dict, Any

from sqlalchemy.orm import Session

from app.models.enterprise import SensitivePoint
from app.models.permit import RiskLevel


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371000
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def calculate_risk_level(
    db: Session,
    process_score: float,
    enterprise_lng: float,
    enterprise_lat: float,
) -> Dict[str, Any]:
    sensitive_points = db.query(SensitivePoint).all()
    nearby = []
    for sp in sensitive_points:
        dist = haversine_distance(enterprise_lat, enterprise_lng, sp.latitude, sp.longitude)
        if dist <= sp.radius_meters:
            nearby.append({
                "id": sp.id,
                "name": sp.name,
                "type": sp.point_type,
                "distance_meters": round(dist, 1),
            })

    sensitivity_penalty = 0
    for np_item in nearby:
        if np_item["type"] in ("school", "hospital"):
            sensitivity_penalty += 20
        elif np_item["type"] in ("residential", "water_source"):
            sensitivity_penalty += 15
        else:
            sensitivity_penalty += 10

    adjusted_score = max(0, process_score - sensitivity_penalty)

    if adjusted_score >= 80:
        risk_level = RiskLevel.LOW
    elif adjusted_score >= 60:
        risk_level = RiskLevel.MEDIUM
    elif adjusted_score >= 40:
        risk_level = RiskLevel.HIGH
    else:
        risk_level = RiskLevel.EXTREME

    conditions = _generate_conditions(risk_level, len(nearby))

    return {
        "risk_level": risk_level.value,
        "safety_assessment_score": adjusted_score,
        "nearby_sensitive_points": nearby,
        "recommended_conditions": conditions,
    }


def _generate_conditions(risk_level: RiskLevel, nearby_count: int) -> List[str]:
    conditions = []
    if risk_level == RiskLevel.EXTREME:
        conditions.extend([
            "必须安装在线监控系统，24小时实时监测",
            "必须配备专职安全管理人员不少于3人",
            "必须每季度进行一次应急演练",
            "生产区域必须设置双重泄漏检测装置",
            "必须与周边敏感点保持不少于500米安全距离",
        ])
    elif risk_level == RiskLevel.HIGH:
        conditions.extend([
            "必须安装在线监控系统",
            "必须配备专职安全管理人员不少于2人",
            "必须每半年进行一次应急演练",
            "生产区域必须设置泄漏检测装置",
        ])
    elif risk_level == RiskLevel.MEDIUM:
        conditions.extend([
            "必须配备专职安全管理人员",
            "必须每年进行一次应急演练",
            "定期进行安全检查",
        ])
    else:
        conditions.extend([
            "按要求进行日常安全管理",
            "定期进行安全检查",
        ])

    if nearby_count > 0:
        conditions.append("需制定周边敏感点专项安全保护方案")

    return conditions
