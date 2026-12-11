import cv2, sys
from pathlib import Path
name = sys.argv[1]
out = Path("dataset/raw") / name
out.mkdir(parents=True, exist_ok=True)
i = len(list(out.glob("*.jpg"))) + 1
cap = cv2.VideoCapture(0)
cap.set(3, 640)
cap.set(4, 480)
while True:
    ok, frame = cap.read()
    if not ok:
        print("Camera not found")
        break
    view = frame.copy()
    cv2.putText(view, name + " next " + str(i) + " SPACE=save q=quit", (10, 25), 0, 0.6, (0, 255, 0), 2)
    cv2.imshow("capture", view)
    k = cv2.waitKey(1) & 0xFF
    if k == 32:
        f = out / (name + "_" + str(i).zfill(4) + ".jpg")
        cv2.imwrite(str(f), frame)
        print("saved", f)
        i += 1
    elif k == ord("q"):
        break
cap.release()
cv2.destroyAllWindows()
