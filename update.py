import cv2
import mediapipe as mp
import numpy as np
import pickle
import pygame
import time
from gtts import gTTS
from mutagen.mp3 import MP3
from googletrans import Translator
import tkinter as tk
from tkinter import ttk

# =========================
# Load Model
# =========================
with open('model.pkl', 'rb') as f:
    svm = pickle.load(f)

translator = Translator()

classname = [
    "one", "down", "fist", "grab", "handshake",
    "hifive", "pinch", "rockroll", "smile",
    "super", "up", "victory"
]

# =========================
# Gesture Function
# =========================
def start_detection(lang_code):
    mp_drawing = mp.solutions.drawing_utils
    mp_hands = mp.solutions.hands

    cap = cv2.VideoCapture(0)
    prev_class = ""

    with mp_hands.Hands(
        model_complexity=0,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5) as hands:

        while cap.isOpened():
            success, image = cap.read()
            if not success:
                continue

            image = cv2.flip(image, 1)

            image.flags.writeable = False
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)

            image.flags.writeable = True
            image = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:

                    mp_drawing.draw_landmarks(
                        image,
                        hand_landmarks,
                        mp_hands.HAND_CONNECTIONS
                    )

                    data = []
                    for lm in hand_landmarks.landmark:
                        data.extend([lm.x, lm.y, lm.z])

                    if len(data) == 63:
                        data = np.array(data).reshape(1, -1)

                        pred = svm.predict(data)[0]

                        if isinstance(pred, (int, np.integer)):
                            Class = classname[pred]
                        else:
                            Class = str(pred)

                        cv2.putText(image, Class, (50, 50),
                                    cv2.FONT_HERSHEY_SIMPLEX, 1.5,
                                    (255, 0, 0), 2)

                        # Speak only if changed
                        if Class != prev_class:
                            prev_class = Class

                            try:
                                translated = translator.translate(Class, dest=lang_code)
                                translated_text = translated.text

                                print("Original:", Class)
                                print("Translated:", translated_text)

                                tts = gTTS(text=translated_text, lang=lang_code, slow=False)
                                tts.save("voice.mp3")

                                pygame.mixer.init()
                                pygame.mixer.music.load("voice.mp3")
                                pygame.mixer.music.play()

                                audio = MP3("voice.mp3")
                                time.sleep(audio.info.length)

                                pygame.mixer.quit()

                            except Exception as e:
                                print("Error:", e)

            cv2.imshow("Gesture to Voice", image)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    cap.release()
    cv2.destroyAllWindows()

# =========================
# UI (Tkinter)
# =========================
def launch_app():
    root = tk.Tk()
    root.title("Language Selection")
    root.geometry("300x200")

    tk.Label(root, text="Select Language", font=("Arial", 14)).pack(pady=10)

    languages = {
        "English": "en",
        "Hindi": "hi",
        "Kannada": "kn",
        "Tamil": "ta",
        "Telugu": "te",
        "Malayalam": "ml"
    }

    selected_lang = tk.StringVar()
    selected_lang.set("English")

    dropdown = ttk.Combobox(root, textvariable=selected_lang, values=list(languages.keys()), state="readonly")
    dropdown.pack(pady=10)

    def start():
        lang_code = languages[selected_lang.get()]
        root.destroy()
        start_detection(lang_code)

    tk.Button(root, text="Start", command=start, bg="green", fg="white").pack(pady=20)

    root.mainloop()

# =========================
# Run UI
# =========================
if __name__ == "__main__":
    launch_app()