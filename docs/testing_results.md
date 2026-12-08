Camera Calibration Results
Date: 8 December 2026
Project: PDE3802 Assessment 2 – Object Pose Estimation
Group members: Pranay and Wnadanah
Calibration configuration
Camera resolution: 640 × 480
Chessboard: 10 × 7 squares
Inner corners: 9 × 6
Square dimensions: 20 × 19 mm
Captured images: 25
Valid images: 13
Rejected images: 12
Camera intrinsic parameters
Parameter
Value
fx
1037.6962
fy
991.8143
cx
388.0542
cy
243.0533
Calibration accuracy
RMS reprojection error: 0.4180 pixels.
The calibration satisfies the lecturer's recommended maximum RMS error of 1 pixel and minimum requirement of eight valid images.
Further physical distance testing is required to verify pose estimation accuracy.
Output
The camera calibration parameters are stored in config/calib.npz and will be used for ArUco and YOLO-Pose 3D pose estimation.
