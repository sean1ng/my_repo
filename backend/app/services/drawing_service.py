"""
Drawing service — generates DXF CAD drawings using ezdxf.

Output types:
- 管道平面布置图 (Plan View)
- 管道纵断面图 (Profile View)
"""

from __future__ import annotations

import io
import math
from typing import Any

import ezdxf
from ezdxf import units
from ezdxf.enums import TextEntityAlignment


class DrawingService:
    """CAD drawing generator using ezdxf.

    Conventions (civil engineering standard GB/T 50106):
    - 给水管线: 青色 (cyan)
    - 排水管线: 黄色 (yellow) or 棕色
    - 雨水管线: 绿色 (green) dashed
    - 污水管线: 红色 (red)
    - 管径标注: 白色
    - 地面线: 细实线 white
    - 管道纵断: 粗实线
    """

    # Layer definitions
    LAYERS: dict[str, dict[str, Any]] = {
        "PIPE-STORM": {"color": 3, "linetype": "DASHED", "lineweight": 30},   # 雨水管
        "PIPE-SEWAGE": {"color": 1, "linetype": "CONTINUOUS", "lineweight": 30},  # 污水管
        "MANHOLE": {"color": 7, "linetype": "CONTINUOUS", "lineweight": 18},
        "ANNOTATION": {"color": 7, "linetype": "CONTINUOUS", "lineweight": 0},
        "GROUND-LINE": {"color": 7, "linetype": "CONTINUOUS", "lineweight": 0},
        "PROFILE-PIPE": {"color": 1, "linetype": "CONTINUOUS", "lineweight": 35},
        "FRAME": {"color": 7, "linetype": "CONTINUOUS", "lineweight": 50},
    }

    def _create_doc(self) -> ezdxf.document.Drawing:
        """Create a fresh DXF document with standard setup."""
        doc = ezdxf.new(dxfversion="R2018")
        doc.units = units.MM

        # Setup layers
        for name, props in self.LAYERS.items():
            layer = doc.layers.add(name)
            layer.color = props["color"]
            layer.linetype = props["linetype"]
            layer.lineweight = props["lineweight"]

        return doc

    # ── Plan View (平面布置图) ──

    def generate_plan_view(
        self,
        project_name: str,
        scale: str,
        pipes: list[dict],
        manholes: list[dict],
    ) -> bytes:
        """
        Generate a plan view DXF showing pipe network layout.

        pipes: [{x1, y1, x2, y2, diameter, type(optional: storm/sewage)}]
        manholes: [{x, y, diameter, label, ground_elev, invert_elev}]
        """
        doc = self._create_doc()
        msp = doc.modelspace()

        # ── Title / Frame ──
        self._add_title_block(msp, project_name, scale)

        # ── Draw pipes ──
        for pipe in pipes:
            layer_name = "PIPE-STORM" if pipe.get("type", "storm") == "storm" else "PIPE-SEWAGE"
            msp.add_line(
                (pipe["x1"], pipe["y1"]),
                (pipe["x2"], pipe["y2"]),
                dxfattribs={"layer": layer_name},
            )
            # Annotate diameter at midpoint
            mid_x = (pipe["x1"] + pipe["x2"]) / 2
            mid_y = (pipe["y1"] + pipe["y2"]) / 2
            dia = pipe.get("diameter", 300)
            msp.add_text(
                f"DN{dia}",
                dxfattribs={
                    "layer": "ANNOTATION",
                    "height": 3.5,
                    "rotation": math.degrees(
                        math.atan2(pipe["y2"] - pipe["y1"], pipe["x2"] - pipe["x1"])
                    ),
                },
            ).set_placement((mid_x, mid_y + 1.5), align=TextEntityAlignment.CENTER)

        # ── Draw manholes ──
        for mh in manholes:
            cx, cy = mh["x"], mh["y"]
            r = mh.get("diameter", 1000) / 2 / 1000 * 2  # scale to drawing units
            msp.add_circle(
                (cx, cy),
                radius=max(r, 1.0),
                dxfattribs={"layer": "MANHOLE"},
            )
            # Label
            label = mh.get("label", "")
            if label:
                msp.add_text(
                    label,
                    dxfattribs={"layer": "ANNOTATION", "height": 2.5},
                ).set_placement((cx + 1.5, cy + 1.5), align=TextEntityAlignment.LEFT)

        return self._doc_to_bytes(doc)

    # ── Profile View (纵断面图) ──

    def generate_profile_view(
        self,
        project_name: str,
        pipes: list[dict],
    ) -> bytes:
        """
        Generate a profile (longitudinal section) DXF.

        pipes: [{chainage, ground_elev, invert_elev, diameter, slope, length}]
        """
        doc = self._create_doc()
        msp = doc.modelspace()

        self._add_title_block(msp, project_name, "H 1:100 V 1:200")

        if not pipes:
            return self._doc_to_bytes(doc)

        # ── Coordinate transform: chainage → X, elevation → Y ──
        scale_h = 0.1   # horizontal: 1mm = 10m → 1:100
        scale_v = 0.05  # vertical: 1mm = 5m → 1:200 (exaggerated)

        x_offset, y_offset = 50.0, 100.0  # margin from origin

        # Datum elevation (lowest invert minus buffer)
        all_elevs = [p["ground_elev"] for p in pipes] + [p["invert_elev"] for p in pipes]
        datum = min(all_elevs) - 2.0

        points_ground = []
        points_invert = []
        chainages = [0.0]
        cumulative = 0.0

        for i, pipe in enumerate(pipes):
            length = pipe.get("length", 0)

            if i == 0:
                x = x_offset
            else:
                x = x_offset + cumulative * scale_h

            # Ground line point
            gy = y_offset + (pipe["ground_elev"] - datum) * scale_v
            iy = y_offset + (pipe["invert_elev"] - datum) * scale_v
            points_ground.append((x, gy))
            points_invert.append((x, iy))

            cumulative += length
            chainages.append(cumulative)

        # Add last point
        last = pipes[-1]
        x_last = x_offset + cumulative * scale_h
        points_ground.append((x_last, y_offset + (last["ground_elev"] - datum) * scale_v))
        points_invert.append((x_last, y_offset + (last["invert_elev"] - datum) * scale_v))

        # ── Draw ground line (polyline) ──
        msp.add_lwpolyline(
            points_ground, dxfattribs={"layer": "GROUND-LINE"}
        )

        # ── Draw invert line ──
        msp.add_lwpolyline(
            points_invert, dxfattribs={"layer": "PROFILE-PIPE"}
        )

        # ── Draw pipe segments and annotate ──
        for i in range(len(points_invert) - 1):
            x1, iy1 = points_invert[i]
            x2, iy2 = points_invert[i + 1]
            pipe = pipes[i]

            # Vertical lines (ground → invert) at each chainage
            gx, gy = points_ground[i]
            msp.add_line((gx, gy), (gx, iy1), dxfattribs={"layer": "GROUND-LINE"})

            # Annotate pipe info at midpoint
            mid_x = (x1 + x2) / 2
            mid_y = iy1 - 10  # below invert line
            dia = pipe.get("diameter", 0)
            slope = pipe.get("slope", 0)
            length = pipe.get("length", 0)
            label = f"DN{dia} L={length}m i={slope:.3f}"
            msp.add_text(
                label,
                dxfattribs={"layer": "ANNOTATION", "height": 2.5},
            ).set_placement((mid_x, mid_y), align=TextEntityAlignment.CENTER)

        return self._doc_to_bytes(doc)

    # ── Helpers ──

    def _add_title_block(
        self, msp: Any, project_name: str, scale: str
    ) -> None:
        """Add a simple title and border."""
        msp.add_text(
            project_name,
            dxfattribs={"layer": "ANNOTATION", "height": 7.0},
        ).set_placement((10, 10), align=TextEntityAlignment.LEFT)

        msp.add_text(
            f"比例: {scale}",
            dxfattribs={"layer": "ANNOTATION", "height": 5.0},
        ).set_placement((10, 5), align=TextEntityAlignment.LEFT)

    def _doc_to_bytes(self, doc: ezdxf.document.Drawing) -> bytes:
        """Encode DXF document to bytes."""
        buf = io.StringIO()
        doc.write(buf)
        return buf.getvalue().encode("utf-8")
