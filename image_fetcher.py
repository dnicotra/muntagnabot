import numpy as np
import cv2
import httpx
from io import BytesIO
from hashlib import md5
from dataclasses import dataclass
import datetime
from email.utils import parsedate_to_datetime



DEFAULT_URL = "https://www.ct.ingv.it/RMS_Etna/0.png"
class ImageUnchangedError(Exception):
    """Custom exception for unchanged image."""
    pass

@dataclass
class ImageData:
    image: np.ndarray
    last_modified: datetime.datetime

class ImageFetcher:
    def __init__(self, url=DEFAULT_URL):
        self.url = url
        self.last_modified: str | None = None
        self.last_md5: str | None = None

    def decode_image(self, image_bytes: BytesIO) -> np.ndarray:
        image_array = np.array(bytearray(image_bytes.read()), dtype=np.uint8)
        image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("Failed to decode image.")
        return image

    async def fetch(self) -> ImageData:
        if self.last_modified is None:
            response = await httpx.AsyncClient().get(self.url)
            response.raise_for_status()  # Ensure we raise an error for bad responses
            self.last_modified = response.headers.get("Last-Modified")
        else:
            headers = {"If-Modified-Since": self.last_modified}
            response = await httpx.AsyncClient().get(self.url, headers=headers)
        if response.status_code == 200:
            self.last_modified = response.headers.get("Last-Modified")
            if not self.last_modified:
                # Check checksum
                current_md5 = md5(response.content).hexdigest()
                if self.last_md5 == current_md5:
                    raise ImageUnchangedError("Image has not changed since last fetch.")
                self.last_md5 = current_md5
            image_bytes = BytesIO(response.content)
            image = self.decode_image(image_bytes)
            return ImageData(image=image, last_modified=parsedate_to_datetime(self.last_modified) if self.last_modified else datetime.datetime.now())
        else:
            raise ImageUnchangedError("Image has not changed since last fetch.")