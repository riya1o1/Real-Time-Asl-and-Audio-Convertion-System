import cv2
import pytesseract
import numpy as np
import re
from gtts import gTTS
from mutagen.mp3 import MP3
import time
import pygame

# Set Tesseract path
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe'

# Function to clean text
def clean_text(text):
    # Remove special characters
    text = re.sub(r'[^A-Za-z0-9\s]', '', text)
    # Remove extra spaces
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.resize(frame, (960, 480))

    # Convert to grayscale
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # Improve contrast using CLAHE
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
    gray = clahe.apply(gray)

    # Remove noise
    blur = cv2.GaussianBlur(gray, (5, 5), 0)

    # Adaptive threshold
    thresh = cv2.adaptiveThreshold(
        blur, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        11, 2
    )

    # Morphological operations
    kernel = np.ones((3,3), np.uint8)
    processed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(processed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    extracted_text = ""

    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)

        if w < 50 or h < 20:
            continue

        roi = gray[y:y+h, x:x+w]

        config = r'--oem 3 --psm 6'
        text = pytesseract.image_to_string(roi, config=config).strip()

        if text:
            extracted_text += text + " "

    # ✅ CLEAN TEXT HERE
    extracted_text = clean_text(extracted_text)

    cv2.imshow("Frame", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

    if extracted_text != "":
        print("\n----- Recognized Text -----\n", extracted_text)

        myobj = gTTS(text=extracted_text, lang='en', slow=False)
        myobj.save("voice.mp3")

        print('\n--------------Playing------------\n')

        song = MP3("voice.mp3")

        pygame.mixer.init()
        pygame.mixer.music.load('voice.mp3')
        pygame.mixer.music.play()

        time.sleep(song.info.length)

        pygame.quit()

cap.release()
cv2.destroyAllWindows()
