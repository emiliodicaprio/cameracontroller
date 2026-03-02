import datetime
from pathlib import Path

import cv2
import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QFileDialog

uiclass, baseclass = pg.Qt.loadUiType("camviewer.ui")


class MainWindow(uiclass, baseclass):
    averaging = 1
    framebuffer = np.zeros(shape=(1920, 1080, 20), dtype=np.uint8)
    width = 1920
    height = 1080

    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.scan_for_cams()

        self.autoExposureCheckbox.checkStateChanged.connect(self.changeAutoExposure)
        self.autoExposureCheckbox.setCheckState(Qt.CheckState.Checked)
        self.manualExposureSlider.valueChanged.connect(self.set_manual_exposure)
        self.lowLightCheckBox.checkStateChanged.connect(self.set_low_light)
        self.gainSlider.valueChanged.connect(self.set_gain)
        self.brightnessSlider.valueChanged.connect(self.set_brightness)
        self.averageFramesSpinBox.valueChanged.connect(self.set_averaging)
        self.saveFolderPathButton.pressed.connect(self.set_save_folder)
        self.saveImageButton.pressed.connect(self.save_image)
        self.cameraIDComboBox.currentIndexChanged.connect(self.switch_camera)
        self.videoWidthSpinBox.valueChanged.connect(self.set_video_width)
        self.videoWidthSpinBox.setKeyboardTracking(False)
        self.videoHeightSpinBox.valueChanged.connect(self.set_video_height)
        self.videoHeightSpinBox.setKeyboardTracking(False)
        self.videoWidthSpinBox.setEnabled(False)
        self.videoHeightSpinBox.setEnabled(False)

        self.frameGrabTimer = QTimer(self, singleShot=False)
        self.frameGrabTimer.setInterval(33)
        self.frameGrabTimer.timeout.connect(self.updateFrame)
        self.frameGrabTimer.start()

        self.frameSaveTimer = QTimer(self, singleShot=False)

    def scan_for_cams(self):
        available = []
        for i in range(10):
            cap = cv2.VideoCapture(i, cv2.CAP_MSMF)

            if not cap.read()[0]:
                continue
            available.append(i)
            cap.release()

        self.cameraIDComboBox.addItems([str(i) for i in available])
        self.cameraIDComboBox.setCurrentIndex(0)
        self.switch_camera(0)
        return

    def switch_camera(self, currentindex: int):
        self.cap = cv2.VideoCapture(currentindex, cv2.CAP_MSMF)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 1)
        self.initFrame()
        return

    def changeAutoExposure(self, checkstate):
        if checkstate is Qt.CheckState.Checked:
            self.manualExposureSlider.setEnabled(False)

            self.cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 1)
        elif checkstate is Qt.CheckState.Unchecked:
            self.manualExposureSlider.setEnabled(True)

            self.cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0)
        return

    def set_video_width(self, width):
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.initFrame()

    def set_video_height(self, height):
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.height)
        self.initFrame()

    def set_frame_interval(self, exp_val):
        match exp_val:
            case 0:
                interval = 1000
            case -1:
                interval = 500
            case -2:
                interval = 125
            case -3:
                interval = 100
            case -4:
                interval = 33
            case -5:
                interval = 33
            case _:
                interval = 33

        self.frameGrabTimer.setInterval(interval)

    def set_save_folder(self):
        self.save_folder = Path(
            QFileDialog.getExistingDirectory(
                self, "Select Save Folder", "./", QFileDialog.Option.ShowDirsOnly
            )
        )
        self.saveFolderLineEdit.setText(self.save_folder.as_posix())
        return

    def save_image(self):
        filename = f"{datetime.datetime.now().strftime('%Y%m%d_%H_%M_%S'):}.png"
        filepath = self.save_folder.joinpath(filename)

        print(filename)
        if not cv2.imwrite(filepath.as_posix(), self.getFrame().T):
            raise Exception("Could not write image")
        return

    def set_manual_exposure(self, exp_val: float):
        self.cap.set(cv2.CAP_PROP_EXPOSURE, exp_val)
        self.set_frame_interval(exp_val)

    def convert_image(self, cv_img):
        """Convert from an opencv image to QPixmap"""
        rgb_image = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
        rgb_image = cv2.rotate(rgb_image, 2)

        return rgb_image

    def set_low_light(self, checkstate):
        self.cap.set(
            cv2.CAP_PROP_BACKLIGHT, 1 if checkstate is Qt.CheckState.Checked else 0
        )
        return

    def set_gain(self, gain: float):
        self.cap.set(cv2.CAP_PROP_GAIN, gain)

    def set_brightness(self, brightness: float):
        self.cap.set(cv2.CAP_PROP_BRIGHTNESS, brightness)

    def set_averaging(self, averaging: int):
        self.averaging = averaging

    def initFrame(self):
        self.framebuffer = np.zeros(shape=(self.width, self.height, 20), dtype=np.uint8)
        ret, frame = self.cap.read()
        self.imageViewer.setImage(self.convert_image(frame))

    def getFrame(self):
        ret, frame = self.cap.read()

        self.framebuffer = np.roll(self.framebuffer, 1, axis=2)
        self.framebuffer[:, :, 0] = self.convert_image(frame)

        if self.averaging == 1:
            im = self.framebuffer[:, :, 0]
        else:
            avg_image = np.mean(self.framebuffer[:, :, 0 : self.averaging], axis=2)
            im = np.clip(avg_image, 0, 255).astype(np.uint8)
        return im

    def updateFrame(self):
        im = self.getFrame()

        self.imageViewer.setImage(
            im,
            autoLevels=False,
            autoHistogramRange=False,
            autoRange=False,
        )


if __name__ == "__main__":
    app = QApplication([])
    window = MainWindow()
    window.show()
    app.exec()
