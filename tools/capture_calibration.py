import cv2
import numpy as np
from pathlib import Path

COLS = 9
ROWS = 6

SQUARE_WIDTH = 0.020
SQUARE_HEIGHT = 0.019

WIDTH = 640
HEIGHT = 480

IMAGE_DIR = Path("dataset/calibration")
OUTPUT_DIR = Path("config")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

criteria = (
    cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER,
    30,
    0.001
)

objp = np.zeros((ROWS * COLS, 3), np.float32)

objp[:, :2] = np.mgrid[0:COLS, 0:ROWS].T.reshape(-1, 2)

objp[:, 0] *= SQUARE_WIDTH
objp[:, 1] *= SQUARE_HEIGHT

object_points = []
image_points = []

images = sorted(IMAGE_DIR.glob("*.jpg"))

print(f"Found {len(images)} calibration images")

for filename in images:

    image = cv2.imread(str(filename))

    if image is None:
        print(f"{filename.name}: Cannot read image")
        continue

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    if gray.shape != (HEIGHT, WIDTH):
        print(f"{filename.name}: Wrong resolution")
        continue

    found, corners = cv2.findChessboardCorners(
        gray,
        (COLS, ROWS),
        None
    )

    if found:

        corners = cv2.cornerSubPix(
            gray,
            corners,
            (11, 11),
            (-1, -1),
            criteria
        )

        object_points.append(objp.copy())
        image_points.append(corners)

        print(f"{filename.name}: OK")

    else:
        print(f"{filename.name}: FAILED")

valid_images = len(object_points)

print(f"\nValid images: {valid_images}/{len(images)}")

if valid_images < 8:
    print("ERROR: At least 8 valid images required.")
    raise SystemExit(1)

rms, K, dist, rvecs, tvecs = cv2.calibrateCamera(
    object_points,
    image_points,
    (WIDTH, HEIGHT),
    None,
    None
)

print("\n===== CAMERA CALIBRATION RESULTS =====")

print("\nCamera Matrix:")
print(K)

print("\nDistortion Coefficients:")
print(dist)

print("\nCamera Parameters:")

print(f"fx = {K[0, 0]:.4f}")
print(f"fy = {K[1, 1]:.4f}")
print(f"cx = {K[0, 2]:.4f}")
print(f"cy = {K[1, 2]:.4f}")

print(f"\nRMS Error: {rms:.4f} pixels")

if rms > 1.0:
    print("Calibration needs improvement.")
    print("Review the calibration images.")
    raise SystemExit(1)

np.savez(
    OUTPUT_DIR / "calib.npz",
    K=K,
    dist=dist,
    rms=rms,
    image_size=np.array([WIDTH, HEIGHT])
)

print("\nCalibration quality: GOOD")
print("Calibration completed successfully.")
print("Saved to config/calib.npz")
