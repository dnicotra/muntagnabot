import logging
import cv2
import numpy as np
import pandas as pd
from image_fetcher import ImageData
from dataclasses import dataclass
import datetime
from scipy import signal
from pathlib import Path
import matplotlib.pyplot as plt
from loguru import logger


RED_COLOR_RGB    = (255, 115, 115)
YELLOW_COLOR_RGB = (255, 246, 143)
GREEN_COLOR_RGB  = (160, 219, 142)

RED_COLOR_BGR     = (115, 115, 255)
YELLOW_COLOR_BGR  = (143, 246, 255)
GREEN_COLOR_BGR   = (142, 219, 160)

G2Y_VALUE = 2.0
Y2R_VALUE = 7.9

SECONDS_PER_PIXEL = 666

DATA_DIR = Path(__file__).parent / "data"

class UnableToYCalibrate(Exception):
    """Custom exception for Y calibration failure."""
    pass

@dataclass
class YCalibration:
    green2yellow_y_pixel: int
    yellow2red_y_pixel: int

    def apply(self, y_pixel: int):
        # Interpolate in log scale between G2Y_VALUE and Y2R_VALUE
        y1, y2 = float(self.green2yellow_y_pixel), float(self.yellow2red_y_pixel)
        v1, v2 = G2Y_VALUE, Y2R_VALUE
        # Linear interpolation in log space
        log_v1 = np.log10(v1)
        log_v2 = np.log10(v2)
        interp = log_v1 + (log_v2 - log_v1) * ((float(y_pixel) - y1) / (y2 - y1))
        return 10 ** interp
    
@dataclass
class XCalibration:
    latest_valid_x: int
    timestamp: datetime.datetime

    def apply(self, x_pixel: int) -> datetime.datetime:
        seconds_ago = int(SECONDS_PER_PIXEL * (self.latest_valid_x - x_pixel))
        return self.timestamp - datetime.timedelta(seconds=seconds_ago)


def find_frame_bbox(image,
                    threshold: int = 0) -> tuple[float, float, float, float]:
    imgray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    imbinary = cv2.threshold(imgray, threshold, 255, 0)[1]
    contours, _ = cv2.findContours(imbinary, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=False)
    contours = list(filter(lambda c: (cv2.contourArea(c) < 300000) and (cv2.contourArea(c) > 200000), contours))
    if contours:
        x, y, w, h = cv2.boundingRect(contours[0])
        return x + 1, y + 1, x + w - 1, y + h - 1
    raise ValueError("No suitable bounding box found in the image.")

def cut_frame_bbox(image, bbox: tuple[float, float, float, float]) -> np.ndarray:
    x1, y1, x2, y2 = bbox
    image_frame_bbox = image[y1:y2, x1:x2]
    return image_frame_bbox

def datapoint_threshold_image(image: np.ndarray, threshold: int = 98) -> np.ndarray:
    """
    Convert the image to grayscale, invert it, and apply a threshold.
    """
    gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    inverted_image = cv2.bitwise_not(gray_image)
    thresholded_image = cv2.threshold(inverted_image, threshold, 255, cv2.THRESH_TOZERO)[1]
    return thresholded_image

def extract_datapoints(thresholded_image: np.ndarray) -> tuple[list[int], list[int]]:
    x_list = []
    y_list = []
    for x in range(thresholded_image.shape[1]):
        column = thresholded_image[:, x]
        if column[column > 0].size > 0:
            y = thresholded_image.shape[0] - np.argmax(np.abs(np.diff(column.astype(np.int64))))
            x_list.append(x)
            y_list.append(y)
        else:
            x_list.append(x)
            y_list.append(np.nan)
    return x_list, y_list

def extract_data(image: np.ndarray) -> pd.DataFrame:
    frame_bbox = find_frame_bbox(image, threshold=0)
    image_frame_bbox = cut_frame_bbox(image, frame_bbox)
    thresholded_image = datapoint_threshold_image(image_frame_bbox)
    x, y = extract_datapoints(thresholded_image)
    return pd.DataFrame({'pixel_x': x, 'pixel_y': y})

def find_color_y_minmax(color: tuple[int, int, int], image: np.ndarray, tol: int) -> tuple[int | None, int | None]:
    diff = cv2.absdiff(image, np.array(color, dtype=np.uint8))
    dist = np.linalg.norm(diff, axis=2)
    mask = (dist < tol).astype(np.uint8) * 255
    
    min_y = None
    max_y = None
    if np.any(mask):
        min_y = int(np.min(np.where(mask > 0)[0]))
        max_y = int(np.max(np.where(mask > 0)[0]))
    return min_y, max_y

def extract_ycalibration(image: ImageData) -> YCalibration:
    frame_bbox = find_frame_bbox(image.image, threshold=0)
    image_frame_bbox = cut_frame_bbox(image.image, frame_bbox)

    y_size = image_frame_bbox.shape[0]
    
    g_miny, _ = find_color_y_minmax(GREEN_COLOR_BGR, image_frame_bbox, tol=3)
    y_miny, y_maxy = find_color_y_minmax(YELLOW_COLOR_BGR, image_frame_bbox, tol=3)
    _, r_maxy = find_color_y_minmax(RED_COLOR_BGR, image_frame_bbox, tol=3)
    
    if g_miny is None or y_miny is None or r_maxy is None:
        raise UnableToYCalibrate("Could not find all required colors in the image.")

    g2y_y = y_size - np.nanmean(np.array([g_miny, y_maxy])).astype(int)
    y2r_y = y_size - np.nanmean(np.array([y_miny, r_maxy])).astype(int)

    return YCalibration(green2yellow_y_pixel=g2y_y, yellow2red_y_pixel=y2r_y)

def extract_xcalibration(image: ImageData) -> XCalibration:
    timestamp = image.last_modified
    data = extract_data(image.image)
    max_x = data[~data['pixel_y'].isna()]['pixel_x'].max()

    return XCalibration(timestamp=timestamp, latest_valid_x=max_x)

def _finite(x):
    x = np.asarray(x, float)
    if not np.isfinite(x).all():
        m = np.isfinite(x)
        if m.sum() < 2:
            raise ValueError("Not enough finite samples.")
        # simple linear interpolation over gaps
        xi = np.flatnonzero(m); gi = np.flatnonzero(~m)
        x[~m] = np.interp(gi, xi, x[m])
    return x

def align_with_gain_offset(x, y, fs=None):
    x = _finite(x)
    y = _finite(y)

    # lag from cross-correlation of demeaned signals
    xd, yd = x - x.mean(), y - y.mean()
    corr = signal.correlate(yd, xd, mode="full")
    lags = signal.correlation_lags(len(yd), len(xd), mode="full")
    i = corr.argmax()
    lag_int = lags[i]
    

    y_shifted = np.roll(y, lag_int)

    # robust closed-form OLS: y_shifted ≈ k*x + b (avoids lstsq/DLASCL)
    xm, ym = x.mean(), y_shifted.mean()
    Sxx = np.dot(x - xm, x - xm)
    if Sxx == 0:
        raise ValueError("x has zero variance; cannot estimate gain.")
    k = np.dot(x - xm, y_shifted - ym) / Sxx
    b = ym - k * xm

    return {
        "scale_k": float(k),
        "offset_b": float(b),
    }

def ycalibrate_with_reference(y_reference, y_uncalibrated):
    # Align and calibrate y_uncalibrated to y_reference
    res = align_with_gain_offset(y_reference, y_uncalibrated)

    return (y_uncalibrated - res['offset_b']) / res['scale_k']

def process_image(image: ImageData):
    data_df = extract_data(image.image)
    try:
        y_calibration = extract_ycalibration(image)
        data_df['y_calibrated'] = data_df['pixel_y'].apply(y_calibration.apply)

        try:
            # Compare calibration with previous sample via alignment
            reference = pd.read_pickle(DATA_DIR / "last_sample.pkl")

            result_calibrated = align_with_gain_offset(reference['y_calibrated'], data_df['y_calibrated'])
            result_uncalibrated = align_with_gain_offset(reference['y_calibrated'], data_df['pixel_y'])
            logger.debug(f"Alignment result (calibrated): {result_calibrated}")
            logger.debug(f"Alignment result (uncalibrated): {result_uncalibrated}")

            y_calibrated_with_alignment = (data_df['pixel_y'] - result_uncalibrated['offset_b']) / result_uncalibrated['scale_k']
            fig, ax = plt.subplots()
            ax.plot(reference['y_calibrated'], label='Reference', linestyle='--')
            ax.plot(data_df['y_calibrated'], label='AutoCalibrated', linestyle='-.')
            ax.plot(y_calibrated_with_alignment, label='Calibrated with Reference', linestyle=':')
            ax.semilogy()
            ax.set_xlabel('Sample')
            ax.set_ylabel('Calibrated Y Position')
            ax.legend()
            fig.savefig(DATA_DIR / "alignment_plot.png")
        except Exception as e:
            logger.error(f"Error during alignment: {e}")

    except UnableToYCalibrate as e:
        logger.error(f"Error during Y calibration: {e} ... Calibrating with previous sample as reference.")
        reference = pd.read_pickle(DATA_DIR / "last_sample.pkl")
        data_df['y_calibrated'] = data_df['pixel_y'].apply(lambda y: ycalibrate_with_reference(reference['y_calibrated'], y))

    x_calibration = extract_xcalibration(image)
    data_df['x_calibrated'] = data_df['pixel_x'].apply(x_calibration.apply)
    logger.debug(f"XCalibration - Period of reference: {data_df['x_calibrated'].min()} to {data_df['x_calibrated'].max()}")
    data_df.to_pickle(DATA_DIR / "last_sample.pkl")
    return data_df