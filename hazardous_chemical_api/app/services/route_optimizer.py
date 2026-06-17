import math
import random
from typing import Dict, Any, List

from app.models.transport import TransportPlan


def recommend_route(plan: TransportPlan) -> Dict[str, Any]:
    origin_lng, origin_lat = plan.origin_lng, plan.origin_lat
    dest_lng, dest_lat = plan.dest_lng, plan.dest_lat

    direct_distance = haversine_distance(origin_lat, origin_lng, dest_lat, dest_lng)

    restricted_segments = _get_restricted_segments(plan.cargo_category)

    num_waypoints = max(3, int(direct_distance / 5000))
    route_coords = _generate_route_coords(
        origin_lng, origin_lat, dest_lng, dest_lat, num_waypoints, restricted_segments
    )

    actual_distance = _calculate_route_distance(route_coords)
    estimated_duration = actual_distance / 50000 * 60

    route_geojson = {
        "type": "LineString",
        "coordinates": route_coords,
    }

    restriction_notes = None
    if restricted_segments:
        notes = []
        for seg in restricted_segments:
            notes.append(f"{seg['area']}: {seg['reason']} ({seg['time_restriction']})")
        restriction_notes = "; ".join(notes)

    return {
        "route_geojson": route_geojson,
        "restricted_segments": restricted_segments,
        "estimated_duration_minutes": round(estimated_duration, 1),
        "estimated_distance_km": round(actual_distance / 1000, 1),
        "restriction_notes": restriction_notes,
    }


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371000
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def _get_restricted_segments(cargo_category: str) -> List[Dict[str, Any]]:
    restrictions = {
        "explosive": [
            {"area": "市中心区域", "coordinates": [[116.35, 39.90], [116.45, 39.95]], "reason": "禁止爆炸品通行", "time_restriction": "全天禁止"},
            {"area": "学校周边500米", "coordinates": [[116.38, 39.91], [116.42, 39.93]], "reason": "敏感区域", "time_restriction": "7:00-18:00禁止"},
        ],
        "flammable": [
            {"area": "隧道桥梁", "coordinates": [[116.40, 39.88], [116.42, 39.90]], "reason": "易燃品限行", "time_restriction": "7:00-9:00,17:00-19:00禁止"},
        ],
        "toxic": [
            {"area": "水源保护区", "coordinates": [[116.36, 39.87], [116.40, 39.89]], "reason": "有毒物质禁入水源区", "time_restriction": "全天禁止"},
            {"area": "居民密集区", "coordinates": [[116.38, 39.92], [116.43, 39.94]], "reason": "有毒物质限行", "time_restriction": "6:00-22:00禁止"},
        ],
        "corrosive": [
            {"area": "主要桥梁", "coordinates": [[116.41, 39.89], [116.43, 39.91]], "reason": "腐蚀品限行", "time_restriction": "高峰时段禁止"},
        ],
    }
    return restrictions.get(cargo_category, [])


def _generate_route_coords(
    origin_lng: float, origin_lat: float,
    dest_lng: float, dest_lat: float,
    num_points: int,
    restricted_segments: List[Dict[str, Any]]
) -> List[List[float]]:
    coords = [[origin_lng, origin_lat]]

    for i in range(1, num_points):
        t = i / num_points
        lng = origin_lng + (dest_lng - origin_lng) * t
        lat = origin_lat + (dest_lat - origin_lat) * t

        for seg in restricted_segments:
            seg_center_lng = sum(c[0] for c in seg["coordinates"]) / len(seg["coordinates"])
            seg_center_lat = sum(c[1] for c in seg["coordinates"]) / len(seg["coordinates"])
            dist = math.sqrt((lng - seg_center_lng) ** 2 + (lat - seg_center_lat) ** 2)
            if dist < 0.01:
                offset = 0.01 * (1 if random.random() > 0.5 else -1)
                lng += offset
                lat += offset * 0.5

        coords.append([round(lng, 6), round(lat, 6)])

    coords.append([dest_lng, dest_lat])
    return coords


def _calculate_route_distance(coords: List[List[float]]) -> float:
    total = 0.0
    for i in range(len(coords) - 1):
        total += haversine_distance(coords[i][1], coords[i][0], coords[i + 1][1], coords[i + 1][0])
    return total
