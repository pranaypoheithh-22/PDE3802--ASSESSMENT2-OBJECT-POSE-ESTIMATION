"""Live ArUco detection and 3D pose test (PDE3802 Assessment 2, Steps 10.3-10.7)."""
import argparse
import csv
import math
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

MARKER_OBJECTS = {0: "diary", 1: "blush_box"}
WIDTH, HEIGHT = 640, 480


def load_calibration(path):
    data = np.load(path)
    K = data["K"].astype(np.float64)
    dist = data["dist"].astype(np.float64).reshape(-1, 1)
    if "image_size" in data.files:
        w, h = (int(v) for v in data["image_size"])
        if (w, h) != (WIDTH, HEIGHT):
            raise SystemExit(f"Calibration is for {w}x{h}, but this script runs at "
                             f"{WIDTH}x{HEIGHT}. Recalibrate or change WIDTH/HEIGHT.")
    return K, dist


def make_detector(dict_name):
    dictionary = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, dict_name))
    if hasattr(cv2.aruco, "ArucoDetector"):
        params = cv2.aruco.DetectorParameters()
        params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
        detector = cv2.aruco.ArucoDetector(dictionary, params)
        return lambda gray: detector.detectMarkers(gray)[:2]
    params = cv2.aruco.DetectorParameters_create()
    params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    return lambda gray: cv2.aruco.detectMarkers(gray, dictionary, parameters=params)[:2]


def marker_object_points(length):
    h = length / 2.0
    return np.array([[-h,  h, 0.0],
                     [ h,  h, 0.0],
                     [ h, -h, 0.0],
                     [-h, -h, 0.0]], dtype=np.float64)


def rotation_to_quaternion(R):
    tr = np.trace(R)
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        w, x = 0.25 * s, (R[2, 1] - R[1, 2]) / s
        y, z = (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2
        w, x = (R[2, 1] - R[1, 2]) / s, 0.25 * s
        y, z = (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2
        w, x = (R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s
        y, z = 0.25 * s, (R[1, 2] + R[2, 1]) / s
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2
        w, x = (R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s
        y, z = (R[1, 2] + R[2, 1]) / s, 0.25 * s
    q = np.array([x, y, z, w])
    return q / np.linalg.norm(q)


def rotation_to_rpy_deg(R):
    sy = math.hypot(R[0, 0], R[1, 0])
    if sy > 1e-6:
        roll = math.atan2(R[2, 1], R[2, 2])
        pitch = math.atan2(-R[2, 0], sy)
        yaw = math.atan2(R[1, 0], R[0, 0])
    else:
        roll, pitch, yaw = math.atan2(-R[1, 2], R[1, 1]), math.atan2(-R[2, 0], sy), 0.0
    return np.degrees([roll, pitch, yaw])


def estimate_poses(gray, detect, lengths, K, dist):
    corners, ids = detect(gray)
    poses = []
    if ids is None:
        return corners, ids, poses
    for c, marker_id in zip(corners, ids.flatten()):
        marker_id = int(marker_id)
        if marker_id not in MARKER_OBJECTS:
            continue
        img_pts = c.reshape(4, 2).astype(np.float64)
        obj_pts = marker_object_points(lengths[marker_id])
        ok, rvec, tvec = cv2.solvePnP(obj_pts, img_pts, K, dist,
                                      flags=cv2.SOLVEPNP_IPPE_SQUARE)
        if not ok:
            continue
        proj, _ = cv2.projectPoints(obj_pts, rvec, tvec, K, dist)
        reproj = float(np.sqrt(np.mean(np.sum((proj.reshape(4, 2) - img_pts) ** 2, axis=1))))
        R, _ = cv2.Rodrigues(rvec)
        t = tvec.flatten()
        poses.append({
            "id": marker_id, "name": MARKER_OBJECTS[marker_id],
            "rvec": rvec, "tvec": tvec, "t": t, "dist_m": float(np.linalg.norm(t)),
            "quat": rotation_to_quaternion(R), "rpy": rotation_to_rpy_deg(R),
            "reproj_px": reproj, "valid": t[2] > 0 and reproj < 5.0,
        })
    return corners, ids, poses


def annotate(frame, corners, ids, poses, K, dist, lengths):
    if ids is not None and len(ids):
        cv2.aruco.drawDetectedMarkers(frame, corners, ids)
    for i, p in enumerate(poses):
        cv2.drawFrameAxes(frame, K, dist, p["rvec"], p["tvec"], lengths[p["id"]] * 0.75)
        x, y, z = p["t"] * 100
        colour = (0, 200, 0) if p["valid"] else (0, 0, 255)
        cv2.putText(frame, f'{p["name"]}: x={x:.1f} y={y:.1f} z={z:.1f} cm  err={p["reproj_px"]:.2f}px',
                    (10, 25 + 22 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.55, colour, 2)
    return frame


def print_poses(poses, true_distance=None):
    for p in poses:
        x, y, z = p["t"] * 100
        r, pi, ya = p["rpy"]
        line = (f'[{p["name"]:9s} id{p["id"]}] X={x:7.2f} Y={y:7.2f} Z={z:7.2f} cm  '
                f'|t|={p["dist_m"] * 100:6.2f} cm  rpy=({r:6.1f},{pi:6.1f},{ya:6.1f}) deg  '
                f'reproj={p["reproj_px"]:.2f} px')
        if true_distance:
            line += f'  Z error={(p["t"][2] - true_distance) * 100:+.2f} cm'
        if not p["valid"]:
            line += "  <-- REJECT (Z<=0 or reprojection > 5 px)"
        print(line)


def open_log(path):
    if not path:
        return None, None
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    f = open(path, "a", newline="")
    w = csv.writer(f)
    if new:
        w.writerow(["time", "id", "name", "x_m", "y_m", "z_m", "dist_m",
                    "qx", "qy", "qz", "qw", "reproj_px", "true_distance_m", "valid"])
    return f, w


def log_poses(writer, poses, true_distance):
    if writer is None:
        return
    now = datetime.now().isoformat(timespec="milliseconds")
    for p in poses:
        writer.writerow([now, p["id"], p["name"], *np.round(p["t"], 5), round(p["dist_m"], 5),
                         *np.round(p["quat"], 5), round(p["reproj_px"], 3),
                         true_distance if true_distance else "", int(p["valid"])])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--calib", default="config/calib.npz")
    ap.add_argument("--dict", default="DICT_5X5_100")
    ap.add_argument("--length0", type=float, required=True)
    ap.add_argument("--length1", type=float, required=True)
    ap.add_argument("--device", type=int, default=0)
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--true-distance", type=float, default=None)
    ap.add_argument("--log", default=None)
    ap.add_argument("--out", default="results/aruco_frames")
    ap.add_argument("--images", nargs="*")
    args = ap.parse_args()

    for L in (args.length0, args.length1):
        if not 0.005 < L < 0.5:
            raise SystemExit("Marker lengths must be in metres (e.g. 0.050 for 5 cm).")
    lengths = {0: args.length0, 1: args.length1}
    K, dist = load_calibration(args.calib)
    detect = make_detector(args.dict)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    log_file, writer = open_log(args.log)
    print(f"OpenCV {cv2.__version__} | fx={K[0, 0]:.1f} fy={K[1, 1]:.1f} "
          f"cx={K[0, 2]:.1f} cy={K[1, 2]:.1f} | lengths={lengths}")

    try:
        if args.images:
            for name in args.images:
                frame = cv2.imread(name)
                if frame is None:
                    print(f"{name}: cannot read"); continue
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                corners, ids, poses = estimate_poses(gray, detect, lengths, K, dist)
                print(f"--- {name}: {len(poses)} known marker(s)")
                print_poses(poses, args.true_distance)
                log_poses(writer, poses, args.true_distance)
                result = out_dir / (Path(name).stem + "_pose.jpg")
                cv2.imwrite(str(result), annotate(frame, corners, ids, poses, K, dist, lengths))
                print(f"saved {result}")
            return

        cap = cv2.VideoCapture(args.device)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
        if not cap.isOpened():
            raise SystemExit("Cannot open camera (is another program or container using it?)")
        detected_frames, last_save, t0, n, fps, frame = 0, 0.0, time.time(), 0, 0.0, None
        print("Running. " + ("Ctrl+C to stop." if args.headless else "Press s to save, q to quit."))
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                print("Camera read failed"); break
            if frame.shape[:2] != (HEIGHT, WIDTH):
                raise SystemExit(f"Camera gave {frame.shape[1]}x{frame.shape[0]}, expected {WIDTH}x{HEIGHT}")
            n += 1
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            corners, ids, poses = estimate_poses(gray, detect, lengths, K, dist)
            annotate(frame, corners, ids, poses, K, dist, lengths)
            fps = n / max(time.time() - t0, 1e-6)
            cv2.putText(frame, f"{fps:.1f} FPS", (WIDTH - 110, HEIGHT - 12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 0), 2)
            if poses:
                detected_frames += 1
                print_poses(poses, args.true_distance)
                log_poses(writer, poses, args.true_distance)
            if args.headless:
                if time.time() - last_save > 1.0:
                    cv2.imwrite(str(out_dir / "latest.jpg"), frame)
                    last_save = time.time()
            else:
                cv2.imshow("ArUco pose test", frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                if key == ord("s"):
                    name = out_dir / f"aruco_{datetime.now():%Y%m%d_%H%M%S}.jpg"
                    cv2.imwrite(str(name), frame); print(f"saved {name}")
            if args.frames and detected_frames >= args.frames:
                break
        cap.release()
        if frame is not None:
            cv2.imwrite(str(out_dir / "last.jpg"), frame)
        print(f"Frames: {n}, with detections: {detected_frames}, mean FPS {fps:.1f}")
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        if log_file:
            log_file.close()
        if not args.headless and not args.images:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
