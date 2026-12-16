# PDE3802 Assessment 2: Object Detection and 3D Pose Estimation with ROS 2

**Group:** Pranay Poheith and Wandana Seetapah
**Module:** PDE3802 AI in Robotics, Middlesex University Mauritius
**Submission:** 16 December 2026
**Group members:**
- Pranay Poheith (M01013276)
- Wandanahshree Seetapah (M01013587)

This repository contains our system for detecting five objects with a Raspberry Pi and Pi Camera, estimating each object's 3D position and orientation relative to the camera, and publishing one uniquely named TF frame per object to ROS 2 so the objects can be seen moving in RViz.

| # | Object | Detection method | TF frame |
|---|---|---|---|
| 1 | Diary | ArUco marker, ID 0 (DICT_5X5_100) | `diary` |
| 2 | Blush box | ArUco marker, ID 1 (DICT_5X5_100) | `blush_box` |
| 3 | Perfume box 1 | YOLO11n-pose (class `perfume_box_a`), 6 corner keypoints | `perfume_box_1` |
| 4 | Perfume box 2 | YOLO11n-pose (class `perfume_box_b`), 6 corner keypoints | `perfume_box_2` |
| 5 | Watch box | YOLO11n-pose (class `watch_box_1`), 6 corner keypoints | `watch_box` |

This meets the brief: 2 objects with ArUco tags, 3 objects without tags, each with its own TF frame relative to the camera frame, shown in RViz. Several objects can be detected and shown at the same time.

---

## 1. System architecture

```
 Pi Camera (640x480)
        |
        v
 pose node (ROS 2 Jazzy, package pde3802_pose)
        |
        +--> ArUco detector --------> 4 marker corners (pixels) --+
        |                                                          |
        +--> YOLO11n-pose (NCNN) ----> box + 6 corner keypoints ---+--> cv2.solvePnP
                                                                   |   (camera matrix K + distortion from calib.npz,
                                                                   |    3D model points from config/objects.yaml)
                                                                   v
                                                        rotation + translation of each object
                                                                   |
                                                                   v
                     TF:  camera_link -> camera_optical_frame -> <object frame>   --> RViz
                          (static)         (one dynamic frame per detected object)
```

- **Hardware:** Raspberry Pi with Pi Camera, running everything locally.
- **Software:** ROS 2 Jazzy inside a Docker container (`ros_dev`, image `pde3802/ros:jazzy-yolo`), OpenCV (ArUco + solvePnP), Ultralytics YOLO11n-pose exported to NCNN for fast CPU inference.
- **Base code:** the ROS 2 package `pde3802_pose` is based on the official Week 11 starter (`pose_utils.py`, `pose_demo.launch.py`, `config/objects.yaml`, calibration tools), which we extended with our objects, model and thresholds.
- **Frames:** a static transform `camera_link -> camera_optical_frame` is published by the launch file. Every object pose is published as `camera_optical_frame -> <object>`. The optical frame uses the OpenCV convention (X right, Y down, Z out of the lens, metres).

---

## 2. Repository layout

> Paths below match our repo. If anything has moved, update this table before submission.

| Path | Contents |
|---|---|
| `ros2_ws/src/pde3802_pose/` | ROS 2 package: pose node, `pose_utils.py`, launch file, `pose.rviz` |
| `ros2_ws/src/pde3802_pose/launch/pose_demo.launch.py` | Starts camera/pose node and static TF, optionally RViz |
| `ros2_ws/src/pde3802_pose/pose.rviz` | Saved RViz config (Fixed Frame `camera_link`, TF display) |
| `ros2_ws/src/pde3802_pose/config/objects.yaml` | Object list, ArUco IDs, marker sizes, box dimensions (metres), YOLO class names, thresholds |
| `ros2_ws/src/pde3802_pose/config/calib.npz` | Camera matrix and distortion coefficients |
| `ros2_ws/src/pde3802_pose/models/best_ncnn_model/` | Trained YOLO11n-pose model (dataset v3) exported to NCNN (used on the Pi) |
| `markers/` | Printable ArUco markers (ID 0 and ID 1, DICT_5X5_100) |
| `tools/` | Image capture, camera calibration, marker generation, ArUco and keypoint PnP test scripts |
| `notebooks/` | Colab notebook used to train the YOLOv8-pose model |
| `docs/screenshots/` | RViz and terminal screenshots used as evidence |

---

## 3. Installation

The system runs on the Raspberry Pi inside the `ros_dev` Docker container.

```bash
# 1. Clone the repository on the Pi
git clone https://github.com/pranaypoheithh-22/PDE3802--ASSESSMENT2-OBJECT-POSE-ESTIMATION
cd PDE3802--ASSESSMENT2-OBJECT-POSE-ESTIMATION

# 2. Start the container (already created on our Pi)
docker start ros_dev
docker exec -it ros_dev bash

# 3. Inside the container: Python packages (already in our committed image)
pip install --break-system-packages ultralytics ncnn pyyaml

# 4. Build the ROS 2 workspace
cd <repo>/ros2_ws
colcon build --symlink-install
source install/setup.bash
```

On our Pi the live workspace is `~/ros2_ws`, mounted in the container as `/root/ros2_ws`. After changing the model or `objects.yaml`, rebuild with `colcon build --packages-select pde3802_pose` and `source install/setup.bash`.

`rviz2` was installed into the container and saved with `docker commit`, giving the image `pde3802/ros:jazzy-yolo`.

---

## 4. How to run

**Step 1, on the Pi desktop (host) terminal, once per login.** This lets the container open RViz windows:

```bash
xhost +local:
xhost +SI:localuser:root
```

**Step 2, inside the container, start the pose system:**

```bash
cd /root/ros2_ws && colcon build --packages-select pde3802_pose && source install/setup.bash
ros2 launch pde3802_pose pose_demo.launch.py
```

**Step 3, RViz.** The launch file also tries to start RViz. If it fails with `could not connect to display`, open a new terminal on the Pi desktop (host, not SSH) and run:

```bash
xhost + && docker exec -it -e DISPLAY=$DISPLAY ros_dev bash -c "unset XAUTHORITY; source /opt/ros/jazzy/setup.bash; rviz2 -d /root/ros2_ws/src/pde3802_pose/pose.rviz"
```

Afterwards run `xhost -` to restore access control. RViz needs the Pi's own screen; it cannot open over SSH.

**Useful checks:**

```bash
ros2 run tf2_ros tf2_echo camera_optical_frame diary      # live pose of one object
ros2 topic echo /tf                                        # all object frames being published
ros2 run tf2_tools view_frames                             # PDF of the TF tree
```

---

## 5. Expected output

- **Terminal:** the node starts, loads the NCNN model and calibration, and logs detections.
- **RViz** (Fixed Frame `camera_link`): one labelled set of axes for each object in view (`diary`, `blush_box`, `perfume_box_1`, `perfume_box_2`, `watch_box`). Moving or rotating an object moves its axes. When an object leaves the view its frame stops updating and fades out.
- **tf2_echo:** prints the translation (metres) and rotation of the object. For example the diary at about 27 cm from the camera shows Z ≈ 0.27.

Evidence (in `docs/screenshots/`, taken 15 Dec with the retrained model):

| Evidence | Shows |
|---|---|
| RViz, diary | `diary` frame relative to `camera_link` |
| RViz, blush box | `blush_box` frame |
| RViz, perfume box 1 | `perfume_box_1` frame |
| RViz, perfume box 2 | `perfume_box_2` frame |
| RViz, watch box | `watch_box` frame |
| RViz, diary + blush box together | two object frames at once (optional extra) |
| Terminal logs | per-object translation `t=(x, y, z)` in metres and reprojection error |

---|---|
| RViz, diary | `docs/evidence/rviz_diary.png` <!-- TODO: add --> |
| RViz, blush box | `docs/evidence/rviz_blush_box.png` <!-- TODO: add --> |
| RViz, perfume box 1 | `docs/evidence/rviz_perfume_box_1.png` <!-- TODO: add --> |
| RViz, perfume box 2 | `docs/evidence/rviz_perfume_box_2.png` <!-- TODO: add after retrain --> |
| RViz, watch box | `docs/evidence/rviz_watch_box.png` <!-- TODO: add after retrain --> |
| RViz, several objects at once | `docs/evidence/rviz_multi.png` <!-- TODO: add --> |
| TF tree | `docs/evidence/frames.pdf` <!-- TODO: add --> |
| tf2_echo log | `docs/evidence/tf_echo_diary.txt` <!-- TODO: add --> |

---

## 6. Method

### 6.1 Camera calibration
We calibrated the Pi Camera at 640x480 with a chessboard using the starter's `tools/calibrate_camera.py`. The result (camera matrix K and distortion coefficients) is stored in `config/calib.npz`.

- RMS reprojection error: **0.418 px** (below 1 px, so a good calibration).
- The distortion terms are large, so poses near the image edges are less accurate than near the centre.

Calibration is needed because solvePnP converts pixel positions into real distances using the focal length and principal point. Without it the distances would be wrong.

### 6.2 ArUco objects (diary, blush box)
- Markers from `DICT_5X5_100`, ID 0 on the diary and ID 1 on the blush box, printed at a measured size (side length stored in `objects.yaml`, in metres).
- OpenCV detects the 4 marker corners. These 4 image points and the known square model go into `cv2.solvePnP` (IPPE square method), giving the marker's rotation and translation in the camera optical frame.

### 6.3 Box objects without markers (perfume box 1, perfume box 2, watch box)
- A **YOLOv8-pose** model detects each box and predicts **6 corner keypoints** (`k0..k5`): front face bottom-left, bottom-right, top-right, top-left, then back top-left and back top-right.
- Each box's real dimensions (W, D, H, measured with a ruler) are in `objects.yaml`, which gives the matching 6 corner points in 3D.
- Keypoints below the keypoint confidence threshold are ignored. With at least 4 good keypoints, `cv2.solvePnP` estimates the box pose.
- Detections below the box confidence threshold are ignored.

### 6.4 Thresholds (`config/objects.yaml`)

| Setting | Value | Note |
|---|---|---|
| `conf` (detection confidence) | 0.5 | |
| `kpt_conf` (keypoint confidence) | 0.5 | |
| `imgsz` | 416 | Must match the training image size |

With the first model we had to lower these to 0.35 / 0.3 to see some boxes. After retraining on the re-annotated dataset, 0.5 / 0.5 detects all objects, which means fewer false detections.

### 6.5 Publishing to ROS 2
Each pose (rotation vector converted to a quaternion, translation in metres) is sent as a `TransformStamped` from `camera_optical_frame` to the object's frame name. Only detected objects are published, so RViz only shows objects that are actually in view.

---

## 7. Dataset and training

| Item | Detail |
|---|---|
| Images | Captured on the Pi Camera, 640x480; extra photos of perfume box 2 and watch box taken on 15 Dec |
| Labelling | Roboflow keypoint project `pde3802_box`, 3 classes (`perfume_box_a`, `perfume_box_b`, `watch_box_1`), 6-point skeleton `k0..k5`. On 15 Dec we found the first labels had errors (wrong corner order), so **the whole dataset was re-annotated**. |
| Dataset version | Roboflow v3: 282 source images, resized 640x640; augmentation without flips |
| Splits | Validation 54 images, test 28 images (rest training) |
| Model | Ultralytics **YOLO11n-pose**, trained from the pretrained `yolo11n-pose.pt` (not from the old model, so the wrong labels were not carried over) |
| Training | Google Colab, Tesla T4 GPU, `imgsz=416`, `batch=16`, up to 150 epochs, `patience=30`, `fliplr=0`, `flipud=0`, `degrees=10`, `hsv_v=0.3`. Early stopping at epoch 94; best weights from epoch 64 (12 minutes). |
| Deployment | `best.pt` exported to NCNN (`best_ncnn_model`) for faster CPU inference on the Pi |

**Results on the held-out test set (28 images):**

| Class | Box mAP50 | Pose mAP50 | Pose mAP50-95 |
|---|---|---|---|
| perfume_box_a | 1.000 | 1.000 | 0.747 |
| perfume_box_b | 1.000 | 0.893 | 0.742 |
| watch_box_1 | 0.782 | 0.782 | 0.654 |
| **All** | **0.927** | **0.892** | **0.714** |

Validation set (54 images): box mAP50 1.00, pose mAP50 0.845. Watch box recall on test was 0.79 (11 of 14 found), so it is the weakest class.

---

## 8. Results

**Tuesday 15 Dec morning (first model):** diary, blush box and perfume box 1 detected; perfume box 2 and watch box missed even with lowered thresholds.

**Tuesday 15 Dec evening (retrained model, conf 0.5 / kpt_conf 0.5):**

| Object | Detected | TF in RViz | Notes (from terminal log) |
|---|---|---|---|
| Diary (ArUco 0) | Yes | Yes | z ≈ 0.24–0.33 m, reprojection error mostly 1.7–2.5 px |
| Blush box (ArUco 1) | Yes | Yes | Very stable: z = 0.259 m held still, reprojection 0.5–1.5 px |
| Perfume box 1 | Yes | Yes | z ≈ 0.37–0.65 m, reprojection 0.6–7 px |
| Perfume box 2 | Yes | Yes | z ≈ 0.33–0.59 m, reprojection 0.9–6 px |
| Watch box | Yes | Yes | z ≈ 0.32–0.56 m, reprojection 1.3–7.9 px |
| Two objects at once | Yes | Yes | Diary and blush box shown together |

ArUco objects have lower reprojection error than the keypoint boxes, as expected: marker corners are detected precisely, while box corners are predicted by the network.

---

## 9. Troubleshooting

| Problem | Cause and fix |
|---|---|
| RViz: `could not connect to display` | Run `xhost +local:` and `xhost +SI:localuser:root` on the host. If still failing, copy `$XAUTHORITY` into the container and set `DISPLAY=:0` (see Section 4). |
| RViz: `Fixed Frame [camera_link] does not exist` | The launch file is not running or has crashed. Check the first terminal and restart the launch. |
| RViz shows no frame for an object | The object is not detected or keypoints are below threshold. Improve lighting, keep 25–80 cm from the camera, face the box towards the camera. |
| `Cannot open camera` | Another process is using the camera (a capture script or an old node). Stop it, or restart the container. |
| Pi becomes very slow / hot | Duplicate nodes running or overheating. `docker stop ros_dev`, let it cool, then restart. Shut the Pi down when not in use. |
| `Package 'pde3802_pose' not found` | Run `source install/setup.bash` in that terminal. |
| Launch/config/model changes have no effect | Rebuild: `colcon build --packages-select pde3802_pose && source install/setup.bash`. Check you edited `~/ros2_ws` (the copy the container uses). |
| Container won't start: `/dev/video0: no such file` | The camera is unplugged or not detected. Reconnect it and check `ls /dev/video*`. |
| Commands like `ros2`/`colcon` not found | You are on the host, not in the container. Run `docker exec -it ros_dev bash` first. |
| `xhost: unable to open display` | You are in an SSH session. Run display commands in a terminal on the Pi desktop. |
| Wrong box label (watch box shown as perfume box 2) | The two boxes look similar. Retrain with more images of both, or raise `conf`. |
| Distance wrong by a constant factor | Marker size or box dimensions in `objects.yaml` are not in metres. |
| Axes flip or sit on the wrong corner | Keypoint order in the labels differs from `objects.yaml`, or the box is seen straight on (ambiguous pose). |

---

## 10. Limitations and future work

**Limitations**
- **Label quality and dataset size.** Our first model was trained on labels with mistakes and a small dataset, so perfume box 2 and watch box failed on Tuesday morning. Re-annotating and retraining fixed this, but the watch box is still the weakest class (test mAP50 0.78).
- **Similar-looking objects.** The watch box and perfume box 2 have similar shapes and colours, so the model sometimes confused them.
- **Lighting sensitivity.** Detection quality changed with room lighting and background.
- **Keypoint accuracy.** Box corner keypoints are less precise than ArUco corners, so box poses are noisier than marker poses.
- **Lens distortion.** Calibration showed strong distortion, so poses near image edges are less accurate.
- **Hardware limits.** The Pi runs YOLO on CPU only, which limits frame rate, and it overheated during long sessions.

**Future work**
- Collect more images across different lighting, backgrounds, distances and angles, including hard negatives (one box next to the other).
- Use stronger augmentation (brightness, blur) but still no horizontal flips.
- Add temporal smoothing and tracking to reduce jitter.
- Use a depth camera, or fuse ArUco and keypoints, for more stable box poses.
- Add a cooling fan for the Pi.

---

## 11. Notes for the viva

- **Why solvePnP?** It finds the rotation and translation that best map known 3D points on the object onto the detected 2D image points, using the camera calibration.
- **Why do we need at least 4 points?** Fewer points do not give a unique pose. ArUco gives exactly 4 corners; for boxes we use up to 6 keypoints and require at least 4 confident ones.
- **Why calibrate?** solvePnP needs the focal length, principal point and distortion to turn pixels into metric distances.
- **Why no horizontal flip augmentation?** Flipping swaps left and right keypoints, which would teach the model the wrong corner order.
- **Why NCNN?** It runs faster than PyTorch on the Pi's ARM CPU.
- **What is `camera_optical_frame` vs `camera_link`?** OpenCV uses Z forward, Y down (optical frame); ROS uses X forward, Z up (`camera_link`). The static transform converts between them.
- **What does reprojection error mean?** The pixel distance between detected points and the 3D model projected back with the estimated pose. Lower is better; our diary was 1.6–3.1 px.
- **Why did two boxes fail on Tuesday morning?** The first labels had errors and the dataset was small. We took more photos, re-annotated everything, and retrained from the pretrained YOLO11n-pose. Test pose mAP50 then reached 0.892 and all 5 objects were detected live.

---

## 12. Team contributions

| Task | Pranay Poheith | Wandana Seetapah |
|---|---|---|
| Camera calibration | ✔ | |
| Measuring objects / `objects.yaml` | ✔ | ✔ |
| ArUco markers (printing, diary + blush box) | ✔ | ✔ |
| Dataset photos | ✔ | ✔ |
| Roboflow keypoint annotation | ✔ | ✔ |
| Colab training + NCNN export | ✔ | |
| Docker / ROS 2 setup on the Pi | ✔ | |
| ROS node (`object_pose_node`) + launch file | ✔ | ✔ |
| RViz setup and fixes | ✔ | |
| Live testing + evidence screenshots | ✔ | |
| README and documentation | | ✔ |
| Viva slides | ✔ | ✔ |

Both members committed to the repository throughout the project (see the commit history).

---

## 13. References
- PDE3802 Week 11 lecture slides and lab starter code (keypoints to 3D pose, ROS 2 TF and RViz).
- OpenCV documentation: ArUco detection and `solvePnP`.
- Ultralytics YOLOv8 pose documentation.
- ROS 2 Jazzy documentation: tf2 and RViz.

- cd ~/PDE3802--ASSESSMENT2-OBJECT-POSE-ESTIMATION && cat >> README.md <<'EOF'

---

## 14. AI Use Declaration

**Module:** PDE3802 AI in Robotics, Assessment 2 (Object Detection and 3D Pose Estimation with ROS 2)
**Group:** Pranay Poheith, Wandana Seetapah
**AI tool used:** Claude (Anthropic)
**Date:** 15 December 2026

### How we used AI

| # | Area | What the AI did | What we did ourselves |
|---|---|---|---|
| 1 | Understanding the brief | Explained the assessment requirements (2 ArUco objects, 3 objects without markers, one TF frame per object, RViz) and the Week 11 material on keypoints and solvePnP. | Read the brief and lecture material, and decided on our objects and approach. |
| 2 | Keypoint design | Helped us define the 6 corner keypoints (k0 to k5) and their order on each box, and explained why the order must match the 3D model points. | Measured the boxes and annotated every image in Roboflow. |
| 3 | Annotation errors | Helped us find that the first labels had errors (wrong corner order) and explained how to re-annotate consistently. | Re-annotated the whole dataset ourselves. |
| 4 | Debugging | Helped interpret error messages and suggested fixes, for example: Docker and camera errors, RViz display errors (`xhost`), file paths, SSH and file transfer, git push. | Ran all commands on our Raspberry Pi, tested the fixes, and confirmed the system worked live. |
| 5 | Training guidance | Explained the Colab training steps and settings (no flip augmentation, image size, early stopping) and reviewed our training notebook. | Captured the photos, created the Roboflow dataset, ran the training, and evaluated the results. |
| 6 | Checking requirements | Compared our work with the coursework requirements (README content, commits from all members, evidence, public repository, demo video). | Completed the missing items and made the final decisions. |
| 7 | Documentation | Drafted the structure and wording of the README from our results, screenshots and contributions table. | Provided all results and screenshots, checked the README and edited it. |

### Declaration

We confirm that:

- AI was used as a support tool, for explanation, debugging and checking, as described above.
- All data collection, annotation, model training, testing on the Raspberry Pi, and the final live demonstration were carried out by us.
- We take full responsibility for the work submitted.

| Name | Signature | Date |
|---|---|---|
| Pranay Poheith | | |
| Wandana Seetapah | | |
EOF
tail -5 README.md


## 12. Team contributions

| # | Task | Pranay Poheith | Wandana Seetapah | Details |
|---|---|---|---|---|
| 1 | Camera calibration | ✔ | | Chessboard calibration at 640x480, RMS 0.418 px, saved to `calib.npz` |
| 2 | Measuring objects / `objects.yaml` | ✔ | ✔ | Measured W, D, H of each box and the marker sizes, entered in metres |
| 3 | ArUco markers | ✔ | ✔ | Printed DICT_5X5_100 IDs 0 and 1, attached to the diary and blush box, tested detection |
| 4 | Dataset photos | ✔ | ✔ | Captured images of the 3 boxes on the Pi Camera, plus extra photos on 15 Dec |
| 5 | Roboflow annotation | ✔ | ✔ | Labelled 6 corner keypoints (k0 to k5) per box, then re-annotated the full dataset |
| 6 | Colab training + NCNN export | ✔ | | Trained YOLO11n-pose (test pose mAP50 0.892), exported to NCNN for the Pi |
| 7 | Docker / ROS 2 setup on Pi | ✔ | | `ros_dev` container (ROS 2 Jazzy), rviz2 installed, camera access |
| 8 | ROS node + launch file | ✔ | ✔ | `object_pose_node`, solvePnP, TF publishing, `pose_demo.launch.py` |
| 9 | RViz setup and fixes | ✔ | | `pose.rviz` config, display/xhost fix |
| 10 | Live testing + evidence | ✔ | | Tested all 5 objects live, took RViz and terminal screenshots |
| 11 | README and documentation | | ✔ | Wrote and maintained the README |
| 12 | Viva slides | ✔ | ✔ | Presentation and demo plan |

Both members committed to the repository throughout the project (see the commit history).

---

## Demo video

▶️ **Watch the live demo:** https://youtu.be/rLNh7mTzrK0?si=91dX69T4crZoLcpK

The video shows the Raspberry Pi camera detecting all five objects (diary, blush box, perfume box 1, perfume box 2, watch box) and publishing each one's 3D position and orientation as a separate TF frame in RViz. As each object is moved, its frame follows it live.

