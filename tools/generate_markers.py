import cv2
import numpy as np
from pathlib import Path

OUTPUT_DIR = Path("markers")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

dictionary = cv2.aruco.getPredefinedDictionary(
    cv2.aruco.DICT_5X5_100
)

MARKER_SIZE = 600
MARGIN = 100

objects = {
    0: "diary",
    1: "blush_box"
}

for marker_id, object_name in objects.items():

    if hasattr(cv2.aruco, "generateImageMarker"):
        marker = cv2.aruco.generateImageMarker(
            dictionary,
            marker_id,
            MARKER_SIZE
        )
    else:
        marker = cv2.aruco.drawMarker(
            dictionary,
            marker_id,
            MARKER_SIZE
        )

    canvas = np.full(
        (MARKER_SIZE + 2 * MARGIN,
         MARKER_SIZE + 2 * MARGIN),
        255,
        dtype=np.uint8
    )

    canvas[
        MARGIN:MARGIN + MARKER_SIZE,
        MARGIN:MARGIN + MARKER_SIZE
    ] = marker

    filename = OUTPUT_DIR / f"{object_name}_id{marker_id}.png"

    cv2.imwrite(str(filename), canvas)

    print(f"Generated: {filename}")

print("All ArUco markers generated successfully.")
