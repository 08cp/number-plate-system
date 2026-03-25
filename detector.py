import cv2
import numpy as np

# Apply bugfix for newer torchvision missing model_urls which crashes easyocr
import torchvision.models.vgg as vgg
if not hasattr(vgg, 'model_urls'):
    vgg.model_urls = {'vgg16_bn': ''}

# Apply bugfix for Pillow 10+ removing ANTIALIAS, which easyocr internally checks
from PIL import Image
if not hasattr(Image, 'ANTIALIAS'):
    Image.ANTIALIAS = Image.Resampling.LANCZOS

import easyocr
import os

class PlateDetector:
    def __init__(self):
        # Initialize easyocr reader for English
        self.reader = easyocr.Reader(['en'], gpu=False)
    
    def detect(self, image_path):
        img = cv2.imread(image_path)
        if img is None:
            return None
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        blur = cv2.bilateralFilter(gray, 11, 17, 17)
        
        edges = cv2.Canny(blur, 30, 200)
        
        contours, _ = cv2.findContours(edges.copy(), cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)[:10]
        
        plate_contour = None
        for contour in contours:
            peri = cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, 0.018 * peri, True)
            if len(approx) == 4:
                plate_contour = approx
                break
        
        if plate_contour is not None:
            x, y, w, h = cv2.boundingRect(plate_contour)
            plate_region = img[y:y+h, x:x+w]
            text = self._ocr_region(plate_region)
            if text:
                return {
                    'plate_text': text.upper(),
                    'confidence': 0.85,
                    'bbox': {'x': int(x), 'y': int(y), 'w': int(w), 'h': int(h)}
                }
        
        # Fallback to OCR on the entire color image instead of just grayscale
        text = self._ocr_region(img)
        if text:
            return {
                'plate_text': text.upper(),
                'confidence': 0.7,
                'bbox': {'x': 0, 'y': 0, 'w': 100, 'h': 30}
            }
        
        return None
    
    def _ocr_region(self, region):
        try:
            results = self.reader.readtext(region)
            print(f"DEBUG OCR Raw Results: {results}")
            if results:
                # concatenate all detected text blocks
                text = ""
                for result in results:
                    text += result[1]
                plate_text = ''.join(c for c in text if c.isalnum()).upper()
                print(f"DEBUG OCR Filtered Plate: '{plate_text}'")
                return plate_text if len(plate_text) >= 2 else None
            return None
        except Exception as e:
            print(f"DEBUG OCR Exception: {e}")
            return None
