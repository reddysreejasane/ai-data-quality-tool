import cv2
import os
import numpy as np
from skimage.metrics import structural_similarity as ssim

class ImageQuality:
    def __init__(self, config):
        self.cfg = config["image_quality"]

    def is_blurry(self, img):
        return cv2.Laplacian(img, cv2.CV_64F).var() < self.cfg["blur_threshold"]

    def brightness(self, img):
        return img.mean()

    def analyze_folder(self, folder_path):
        report = []

        for file in os.listdir(folder_path):
            if not file.lower().endswith((".jpg", ".png", ".jpeg")):
                continue

            path = os.path.join(folder_path, file)
            img = cv2.imread(path, 0)  # grayscale

            result = {
                "file": file,
                "blurry": self.is_blurry(img),
                "brightness": self.brightness(img)
            }
            report.append(result)

        return report
