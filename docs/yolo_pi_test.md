YOLO-Pose live test on Raspberry Pi (13 Dec)
Model: best_ncnn_model, imgsz 416, ~166 ms/frame on CPU
Default conf 0.25: duplicate/wrong labels (watch_box also seen as perfume_box)
Fix: conf=0.7 + agnostic_nms=True -> all 3 objects labelled correctly
Keypoints: rough, some off-corner; may need more epochs
