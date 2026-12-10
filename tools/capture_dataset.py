
import cv2
import os
import time
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk


class DatasetCaptureGUI:

    def __init__(self, root):
        self.root = root
        self.root.title("PDE3802 - Dataset Capture")
        self.root.geometry("1000x750")
        self.root.configure(bg="#202A36")

        self.cap = None
        self.running = False
        self.capturing = False
        self.photo_count = 0
        self.target_count = 50
        self.object_name = "diary"
        self.interval = 0.5

        self.dataset_dir = "dataset"

        self.setup_ui()
        self.start_camera()

    def setup_ui(self):

        title = tk.Label(
            self.root,
            text="OBJECT DATASET CAPTURE",
            font=("Arial", 22, "bold"),
            bg="#202A36",
            fg="white"
        )
        title.pack(pady=15)

        # Camera preview
        self.camera_frame = tk.Label(
            self.root,
            bg="black",
            width=800,
            height=420
        )
        self.camera_frame.pack(pady=10)

        # Object selection
        controls = tk.Frame(self.root, bg="#202A36")
        controls.pack(pady=10)

        tk.Label(
            controls,
            text="Select Object:",
            font=("Arial", 12),
            fg="white",
            bg="#202A36"
        ).grid(row=0, column=0, padx=10)

        self.object_var = tk.StringVar(value="diary")

        object_select = ttk.Combobox(
            controls,
            textvariable=self.object_var,
            values=["diary", "blush_box"],
            state="readonly",
            width=15
        )
        object_select.grid(row=0, column=1, padx=10)
        object_select.bind("<<ComboboxSelected>>", self.change_object)

        # Number of images
        tk.Label(
            controls,
            text="Number of Images:",
            font=("Arial", 12),
            fg="white",
            bg="#202A36"
        ).grid(row=0, column=2, padx=10)

        self.count_var = tk.IntVar(value=50)

        count_select = ttk.Combobox(
            controls,
            textvariable=self.count_var,
            values=[10, 20, 50, 100, 200],
            state="readonly",
            width=10
        )
        count_select.grid(row=0, column=3, padx=10)

        # Progress
        self.status_label = tk.Label(
            self.root,
            text="Camera starting...",
            font=("Arial", 12),
            bg="#202A36",
            fg="#00D084"
        )
        self.status_label.pack(pady=10)

        self.progress = ttk.Progressbar(
            self.root,
            length=600,
            mode="determinate"
        )
        self.progress.pack(pady=5)

        self.progress_label = tk.Label(
            self.root,
            text="0 / 50 images",
            font=("Arial", 11),
            bg="#202A36",
            fg="white"
        )
        self.progress_label.pack()

        # Buttons
        buttons = tk.Frame(self.root, bg="#202A36")
        buttons.pack(pady=20)

        self.start_button = tk.Button(
            buttons,
            text="START CAPTURE",
            command=self.start_capture,
            bg="#16A085",
            fg="white",
            font=("Arial", 12, "bold"),
            width=18,
            height=2
        )
        self.start_button.grid(row=0, column=0, padx=10)

        self.stop_button = tk.Button(
            buttons,
            text="STOP",
            command=self.stop_capture,
            bg="#C0392B",
            fg="white",
            font=("Arial", 12, "bold"),
            width=12,
            height=2
        )
        self.stop_button.grid(row=0, column=1, padx=10)

        self.exit_button = tk.Button(
            buttons,
            text="EXIT",
            command=self.close,
            bg="#34495E",
            fg="white",
            font=("Arial", 12, "bold"),
            width=12,
            height=2
        )
        self.exit_button.grid(row=0, column=2, padx=10)

        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def start_camera(self):

        self.cap = cv2.VideoCapture(0)

        if not self.cap.isOpened():
            messagebox.showerror(
                "Camera Error",
                "Could not open camera. Check connection."
            )
            self.status_label.config(text="Camera unavailable")
            return

        self.running = True
        self.status_label.config(text="Camera connected")
        self.update_camera()

    def update_camera(self):

        if not self.running or self.cap is None:
            return

        ret, frame = self.cap.read()

        if ret:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            image = Image.fromarray(frame)
            image.thumbnail((800, 420))

            photo = ImageTk.PhotoImage(image)

            self.camera_frame.config(image=photo)
            self.camera_frame.image = photo

        self.root.after(30, self.update_camera)

    def change_object(self, event=None):

        if self.capturing:
            self.object_var.set(self.object_name)
            return

        self.object_name = self.object_var.get()
        self.photo_count = 0
        self.progress["value"] = 0

        self.progress_label.config(text="0 / 50 images")

    def start_capture(self):

        if self.cap is None or not self.cap.isOpened():
            messagebox.showerror("Error", "Camera is not connected.")
            return

        if self.capturing:
            return

        self.object_name = self.object_var.get()
        self.target_count = int(self.count_var.get())

        if self.target_count <= 0:
            messagebox.showerror("Error", "Invalid image count.")
            return

        self.photo_count = 0

        save_dir = os.path.join(
            self.dataset_dir,
            self.object_name
        )

        os.makedirs(save_dir, exist_ok=True)

        self.save_dir = save_dir
        self.progress["maximum"] = self.target_count
        self.progress["value"] = 0

        self.capturing = True

        self.status_label.config(
            text="Capturing images..."
        )

        self.capture_next()

    def capture_next(self):

        if not self.capturing:
            return

        if self.photo_count >= self.target_count:
            self.capturing = False

            self.status_label.config(
                text="Capture completed successfully!"
            )

            messagebox.showinfo(
                "Completed",
                f"{self.photo_count} images saved for {self.object_name}."
            )
            return

        ret, frame = self.cap.read()

        if ret:
            filename = os.path.join(
                self.save_dir,
                f"{self.object_name}_{self.photo_count + 1:04d}.jpg"
            )

            success = cv2.imwrite(filename, frame)

            if success:
                self.photo_count += 1

                self.progress["value"] = self.photo_count

                self.progress_label.config(
                    text=f"{self.photo_count} / {self.target_count} images"
                )

                self.status_label.config(
                    text=f"Saved image {self.photo_count}"
                )

        self.root.after(
            int(self.interval * 1000),
            self.capture_next
        )

    def stop_capture(self):

        self.capturing = False

        self.status_label.config(
            text=f"Capture stopped. Saved {self.photo_count} images."
        )

    def close(self):

        self.running = False
        self.capturing = False

        if self.cap is not None:
            self.cap.release()

        self.root.destroy()


if __name__ == "__main__":

    root = tk.Tk()

    app = DatasetCaptureGUI(root)

    root.mainloop()

