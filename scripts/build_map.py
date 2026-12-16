"""Build the bundled map from the Natural Earth data shipped with QGIS.

Run with a Python installation that includes GDAL and pass world_map.gpkg.
The map uses an equirectangular projection matching the pins in the template.
"""
import sys
from pathlib import Path
from osgeo import ogr


def project(point):
    longitude, latitude, *_ = point
    return (longitude + 180) * 2.5, (82 - latitude) * 2.5


def polygon_path(polygon):
    if polygon.GetEnvelope()[3] < -60:
        return ""
    rings = []
    for ring in polygon:
        points = [project(ring.GetPoint(i)) for i in range(ring.GetPointCount())]
        if len(points) < 4:
            continue
        rings.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in points) + "Z")
    return "".join(rings)


def main():
    source = ogr.Open(sys.argv[1])
    layer = source.GetLayerByName("countries")
    paths = []
    for feature in layer:
        geometry = feature.GetGeometryRef()
        if not geometry:
            continue
        geometry = geometry.SimplifyPreserveTopology(0.65)
        if geometry.GetGeometryName() == "POLYGON":
            paths.append(polygon_path(geometry))
        elif geometry.GetGeometryName() == "MULTIPOLYGON":
            paths.extend(polygon_path(part) for part in geometry)
    grid = "".join(f'<path d="M{x} 0v355"/>' for x in range(0, 901, 75))
    grid += "".join(f'<path d="M0 {y}h900"/>' for y in range(30, 356, 50))
    land = "".join(f'<path d="{path}"/>' for path in paths if path)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 355">
<rect width="900" height="355" fill="#f9f1f4"/>
<g fill="none" stroke="#eddee5" stroke-width=".7">{grid}</g>
<g fill="#ead9e1" stroke="#d6bac8" stroke-width=".55" stroke-linejoin="round" fill-rule="evenodd">{land}</g>
</svg>'''
    Path("agency/static/agency/images/world.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
