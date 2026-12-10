"""Live preview capture: SPACE = save photo, q = quit.
Usage: python3 tools/capture_preview.py perfume_box_1"""
import sys, os, cv2
name = sys.argv[1]
out = os.path.join("dataset", "raw", name)
os.makedirs(out, exist_ok=True)
n = len(os.listdir(out))
cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)   # same as calibration
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
while True:
    ok, frame = cap.read()
    if not ok:
        continue
    view = frame.copy()
    cv2.putText(view, f"{name}: {n} saved  SPACE=save q=quit", (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    cv2.imshow("capture", view)
    k = cv2.waitKey(1) & 0xFF
    if k == ord(" "):
        n += 1
        cv2.imwrite(os.path.join(out, f"{name}_{n:04d}.jpg"), frame)
        print("saved", n)
    elif k == ord("q"):
        break
cap.release(); cv2.destroyAllWindows()
