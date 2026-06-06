# Importing Libraries
import numpy as np
import math
import cv2

import os, sys
import traceback
import pyttsx3
from keras.models import load_model
from cvzone.HandTrackingModule import HandDetector
from string import ascii_uppercase
import enchant
from deep_translator import GoogleTranslator
from gtts import gTTS
import pygame
import tempfile
import os as _os

ddd = enchant.Dict("en_US")
hd = HandDetector(maxHands=1)
hd2 = HandDetector(maxHands=1)
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

offset = 29

os.environ["THEANO_FLAGS"] = "device=cuda, assert_no_cpu_op=True"

# ── Language map: display name → (googletrans code, pyttsx3 voice hint) ──────
LANGUAGES = {
    "English":    ("en",    "english"),
    "Hindi":      ("hi",    "hindi"),
    "Spanish":    ("es",    "spanish"),
    "French":     ("fr",    "french"),
    "German":     ("de",    "german"),
    "Tamil":      ("ta",    "tamil"),
    "Telugu":     ("te",    "telugu"),
    "Kannada":    ("kn",    "kannada"),
    "Malayalam":  ("ml",    "malayalam"),
    "Arabic":     ("ar",    "arabic"),
    "Japanese":   ("ja",    "japanese"),
    "Chinese":    ("zh-cn", "chinese"),
    "Korean":     ("ko",    "korean"),
    "Portuguese": ("pt",    "portuguese"),
    "Russian":    ("ru",    "russian"),
    "Italian":    ("it",    "italian"),
}


class Application:

    def __init__(self):
        self.vs = cv2.VideoCapture(0)
        self.current_image = None
        self.model = load_model('cnn8grps_rad1_model.h5')

        # ── TTS engine ────────────────────────────────────────────────────────
        self.speak_engine = pyttsx3.init()
        self.speak_engine.setProperty("rate", 100)
        self.voices = self.speak_engine.getProperty("voices")
        self.speak_engine.setProperty("voice", self.voices[0].id)

        # ── Translator ────────────────────────────────────────────────────────
        # deep_translator is used per-call, no persistent object needed

        # ── pygame mixer for gTTS playback ────────────────────────────────────
        pygame.mixer.init()
        self.translated_text = ""

        self.ct = {}
        self.ct['blank'] = 0
        self.blank_flag = 0
        self.space_flag = False
        self.next_flag = True
        self.prev_char = ""
        self.count = -1
        self.ten_prev_char = []
        for i in range(10):
            self.ten_prev_char.append(" ")

        for i in ascii_uppercase:
            self.ct[i] = 0
        print("Loaded model from disk")

        # ── Root window ───────────────────────────────────────────────────────
        self.root = tk.Tk()
        self.root.title("Sign Language To Text Conversion")
        self.root.protocol('WM_DELETE_WINDOW', self.destructor)
        self.root.geometry("1280x720")
        self.root.configure(bg='#1A1A2E')

        # ── StringVar must be created AFTER tk.Tk() ───────────────────────────
        self.selected_language = tk.StringVar(value="English")

        # ── Title ─────────────────────────────────────────────────────────────
        self.T = tk.Label(
            self.root,
            text="✋  Sign Language To Text Conversion",
            font=("Georgia", 20, "bold"),
            bg='#1A1A2E', fg='#E94560'
        )
        self.T.place(x=300, y=10)

        # ── Camera feed panel ─────────────────────────────────────────────────
        camera_frame = tk.Frame(self.root, bg='#16213E', relief=tk.RIDGE, bd=2)
        camera_frame.place(x=20, y=55, width=420, height=320)
        tk.Label(camera_frame, text="📷  Camera Feed", font=("Georgia", 12, "bold"),
                 bg='#16213E', fg='#E94560').pack(pady=5)
        self.panel = tk.Label(camera_frame, bg='black')
        self.panel.pack(padx=8, pady=4, fill=tk.BOTH, expand=True)

        # ── Hand landmarks panel ──────────────────────────────────────────────
        hand_frame = tk.Frame(self.root, bg='#16213E', relief=tk.RIDGE, bd=2)
        hand_frame.place(x=455, y=55, width=320, height=320)
        tk.Label(hand_frame, text="🖐  Hand Landmarks", font=("Georgia", 12, "bold"),
                 bg='#16213E', fg='#E94560').pack(pady=5)
        self.panel2 = tk.Label(hand_frame, bg='black')
        self.panel2.pack(padx=8, pady=4, fill=tk.BOTH, expand=True)

        # ── Detected character ────────────────────────────────────────────────
        char_frame = tk.Frame(self.root, bg='#16213E', relief=tk.RIDGE, bd=2)
        char_frame.place(x=790, y=55, width=460, height=110)
        tk.Label(char_frame, text="🔤  Detected Character", font=("Georgia", 12, "bold"),
                 bg='#16213E', fg='#E94560').pack(pady=5)
        self.panel3 = tk.Label(char_frame, text="", font=("Courier", 30, "bold"),
                               bg='#1A1A2E', fg='#F5F5F5', width=6)
        self.panel3.pack(pady=4)

        # ── Language selector ─────────────────────────────────────────────────
        lang_frame = tk.Frame(self.root, bg='#16213E', relief=tk.RIDGE, bd=2)
        lang_frame.place(x=790, y=178, width=460, height=80)

        tk.Label(lang_frame, text="🌐  Translate To:", font=("Georgia", 11, "bold"),
                 bg='#16213E', fg='#E94560').pack(side=tk.LEFT, padx=12, pady=20)

        style = ttk.Style()
        style.theme_use('clam')
        style.configure(
            "Custom.TCombobox",
            fieldbackground="#0F3460",
            background="#0F3460",
            foreground="#F5F5F5",
            selectbackground="#E94560",
            selectforeground="#F5F5F5",
            bordercolor="#E94560",
            arrowcolor="#E94560",
            font=("Georgia", 11)
        )

        self.lang_dropdown = ttk.Combobox(
            lang_frame,
            textvariable=self.selected_language,
            values=list(LANGUAGES.keys()),
            state="readonly",
            width=16,
            font=("Georgia", 11),
            style="Custom.TCombobox"
        )
        self.lang_dropdown.pack(side=tk.LEFT, padx=8, pady=20)
        self.lang_dropdown.bind("<<ComboboxSelected>>", self.on_language_change)

        # ── Translate button ──────────────────────────────────────────────────
        self.translate_btn = tk.Button(
            lang_frame,
            text="⟳  Translate",
            font=("Georgia", 10, "bold"),
            bg='#E94560', fg='white',
            activebackground='#c73652',
            activeforeground='white',
            relief=tk.FLAT,
            bd=0,
            padx=10, pady=6,
            cursor="hand2",
            command=self.translate_and_speak
        )
        self.translate_btn.pack(side=tk.LEFT, padx=10, pady=20)

        # ── Detected (English) text ───────────────────────────────────────────
        sentence_frame = tk.Frame(self.root, bg='#16213E', relief=tk.RIDGE, bd=2)
        sentence_frame.place(x=20, y=390, width=1230, height=70)
        tk.Label(sentence_frame, text="📝  Detected Text (English):", font=("Georgia", 11, "bold"),
                 bg='#16213E', fg='#E94560').pack(side=tk.LEFT, padx=10)
        self.panel5 = tk.Label(sentence_frame, text="", font=("Courier", 13),
                               bg='#0F3460', fg='#F5F5F5', anchor='w',
                               wraplength=950, justify=tk.LEFT)
        self.panel5.pack(side=tk.LEFT, padx=10, fill=tk.BOTH, expand=True)

        # ── Translated text display ───────────────────────────────────────────
        trans_frame = tk.Frame(self.root, bg='#16213E', relief=tk.RIDGE, bd=2)
        trans_frame.place(x=20, y=472, width=1230, height=70)
        tk.Label(trans_frame, text="🌐  Translated Text:", font=("Georgia", 11, "bold"),
                 bg='#16213E', fg='#E94560').pack(side=tk.LEFT, padx=10)
        self.trans_label = tk.Label(trans_frame, text="", font=("Courier", 13),
                                    bg='#0F3460', fg='#A8DADC', anchor='w',
                                    wraplength=780, justify=tk.LEFT)
        self.trans_label.pack(side=tk.LEFT, padx=10, fill=tk.BOTH, expand=True)

        self.speak_trans_btn = tk.Button(
            trans_frame,
            text="🔊 Speak",
            font=("Georgia", 10, "bold"),
            bg='#0F3460', fg='#A8DADC',
            activebackground='#27AE60',
            activeforeground='white',
            relief=tk.FLAT, bd=0,
            padx=10, pady=6,
            cursor="hand2",
            command=self.speak_translated
        )
        self.speak_trans_btn.pack(side=tk.RIGHT, padx=10, pady=10)

        # ── Word suggestions ──────────────────────────────────────────────────
        suggestions_frame = tk.Frame(self.root, bg='#16213E', relief=tk.RIDGE, bd=2)
        suggestions_frame.place(x=20, y=555, width=780, height=120)
        tk.Label(suggestions_frame, text="💡  Word Suggestions", font=("Georgia", 11, "bold"),
                 bg='#16213E', fg='#E94560').pack(pady=6)

        buttons_frame = tk.Frame(suggestions_frame, bg='#16213E')
        buttons_frame.pack(pady=2)

        btn_cfg = dict(width=14, font=("Courier", 10), bg='#0F3460', fg='#A8DADC',
                       activebackground='#E94560', activeforeground='white',
                       relief=tk.FLAT, bd=0, padx=4, pady=6, cursor="hand2")

        self.b1 = tk.Button(buttons_frame, **btn_cfg)
        self.b1.grid(row=0, column=0, padx=6)
        self.b2 = tk.Button(buttons_frame, **btn_cfg)
        self.b2.grid(row=0, column=1, padx=6)
        self.b3 = tk.Button(buttons_frame, **btn_cfg)
        self.b3.grid(row=0, column=2, padx=6)
        self.b4 = tk.Button(buttons_frame, **btn_cfg)
        self.b4.grid(row=0, column=3, padx=6)

        # ── Control buttons ───────────────────────────────────────────────────
        control_frame = tk.Frame(self.root, bg='#1A1A2E')
        control_frame.place(x=820, y=555, width=430, height=120)

        self.speak = tk.Button(
            control_frame,
            text="🔊  SPEAK (English)",
            font=("Georgia", 11, "bold"),
            bg='#27AE60', fg='white',
            activebackground='#1e8449',
            activeforeground='white',
            relief=tk.FLAT, bd=0,
            width=18, height=2,
            cursor="hand2",
            command=self.speak_fun
        )
        self.speak.grid(row=0, column=0, padx=10, pady=8)

        self.clear = tk.Button(
            control_frame,
            text="🗑  CLEAR",
            font=("Georgia", 11, "bold"),
            bg='#E74C3C', fg='white',
            activebackground='#c0392b',
            activeforeground='white',
            relief=tk.FLAT, bd=0,
            width=18, height=2,
            cursor="hand2",
            command=self.clear_fun
        )
        self.clear.grid(row=0, column=1, padx=10, pady=8)

        # ── App state ─────────────────────────────────────────────────────────
        self.str = " "
        self.ccc = 0
        self.word = " "
        self.current_symbol = "C"
        self.photo = "Empty"

        self.word1 = " "
        self.word2 = " "
        self.word3 = " "
        self.word4 = " "

        self.video_loop()

    # ── Language selector callback ─────────────────────────────────────────────
    def on_language_change(self, event=None):
        """Called when user picks a new language — auto-translate current text."""
        if self.str.strip():
            self.translate_and_speak(speak=False)

    # ── Translate + speak in target language ──────────────────────────────────
    def translate_and_speak(self, speak=True):
        text = self.str.strip()
        if not text:
            self.trans_label.config(text="⚠  Nothing to translate yet.")
            return

        lang_name = self.selected_language.get()
        lang_code, lang_hint = LANGUAGES.get(lang_name, ("en", "english"))

        if lang_code == "en":
            self.translated_text = text
        else:
            try:
                self.translated_text = GoogleTranslator(source='auto', target=lang_code).translate(text)
            except Exception as e:
                self.trans_label.config(text=f"⚠  Translation error: {e}")
                return

        self.trans_label.config(text=self.translated_text)

        if speak:
            self._speak_text(self.translated_text, lang_hint, lang_code)

    def _speak_text(self, text, lang_hint="english", lang_code="en"):
        """Use gTTS for all languages (plays via pygame), pyttsx3 only for English fallback."""
        try:
            tts = gTTS(text=text, lang=lang_code, slow=False)
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
            tmp.close()
            tts.save(tmp.name)
            pygame.mixer.music.load(tmp.name)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
            pygame.mixer.music.unload()
            _os.remove(tmp.name)
        except Exception as e:
            print(f"gTTS error: {e} — falling back to pyttsx3")
            self.speak_engine.say(text)
            self.speak_engine.runAndWait()

    # ── Original speak (English only) ────────────────────────────────────────
    def speak_fun(self):
        self._speak_text(self.str.strip(), lang_hint="english", lang_code="en")

    # ── Speak translated text in chosen language ──────────────────────────────
    def speak_translated(self):
        if not self.translated_text.strip():
            # Nothing translated yet — translate first then speak
            self.translate_and_speak(speak=True)
        else:
            lang_name = self.selected_language.get()
            lang_code, lang_hint = LANGUAGES.get(lang_name, ("en", "english"))
            self._speak_text(self.translated_text, lang_hint, lang_code)

    def clear_fun(self):
        self.str = " "
        self.word1 = " "
        self.word2 = " "
        self.word3 = " "
        self.word4 = " "
        self.translated_text = ""
        self.trans_label.config(text="")

    # ─────────────────────────────────────────────────────────────────────────
    def video_loop(self):
        try:
            ok, frame = self.vs.read()
            cv2image = cv2.flip(frame, 1)
            if cv2image.any:
                hands, _ = hd.findHands(cv2image, draw=False, flipType=True)
                cv2image_copy = np.array(cv2image)
                cv2image = cv2.cvtColor(cv2image, cv2.COLOR_BGR2RGB)
                self.current_image = Image.fromarray(cv2image)
                imgtk = ImageTk.PhotoImage(image=self.current_image)
                self.panel.imgtk = imgtk
                self.panel.config(image=imgtk)

                if hands:
                    hand = hands[0]
                    x, y, w, h = hand['bbox']
                    image = cv2image_copy[y - offset:y + h + offset, x - offset:x + w + offset]

                    white = cv2.imread("white.jpg")
                    if image is not None and image.size > 0:
                        handz, _ = hd2.findHands(image, draw=False, flipType=True)
                        self.ccc += 1
                        if handz:
                            hand = handz[0]
                            self.pts = hand['lmList']

                            os = ((400 - w) // 2) - 15
                            os1 = ((400 - h) // 2) - 15
                            for t in range(0, 4, 1):
                                cv2.line(white, (self.pts[t][0] + os, self.pts[t][1] + os1),
                                         (self.pts[t + 1][0] + os, self.pts[t + 1][1] + os1), (0, 255, 0), 3)
                            for t in range(5, 8, 1):
                                cv2.line(white, (self.pts[t][0] + os, self.pts[t][1] + os1),
                                         (self.pts[t + 1][0] + os, self.pts[t + 1][1] + os1), (0, 255, 0), 3)
                            for t in range(9, 12, 1):
                                cv2.line(white, (self.pts[t][0] + os, self.pts[t][1] + os1),
                                         (self.pts[t + 1][0] + os, self.pts[t + 1][1] + os1), (0, 255, 0), 3)
                            for t in range(13, 16, 1):
                                cv2.line(white, (self.pts[t][0] + os, self.pts[t][1] + os1),
                                         (self.pts[t + 1][0] + os, self.pts[t + 1][1] + os1), (0, 255, 0), 3)
                            for t in range(17, 20, 1):
                                cv2.line(white, (self.pts[t][0] + os, self.pts[t][1] + os1),
                                         (self.pts[t + 1][0] + os, self.pts[t + 1][1] + os1), (0, 255, 0), 3)
                            cv2.line(white, (self.pts[5][0] + os, self.pts[5][1] + os1),
                                     (self.pts[9][0] + os, self.pts[9][1] + os1), (0, 255, 0), 3)
                            cv2.line(white, (self.pts[9][0] + os, self.pts[9][1] + os1),
                                     (self.pts[13][0] + os, self.pts[13][1] + os1), (0, 255, 0), 3)
                            cv2.line(white, (self.pts[13][0] + os, self.pts[13][1] + os1),
                                     (self.pts[17][0] + os, self.pts[17][1] + os1), (0, 255, 0), 3)
                            cv2.line(white, (self.pts[0][0] + os, self.pts[0][1] + os1),
                                     (self.pts[5][0] + os, self.pts[5][1] + os1), (0, 255, 0), 3)
                            cv2.line(white, (self.pts[0][0] + os, self.pts[0][1] + os1),
                                     (self.pts[17][0] + os, self.pts[17][1] + os1), (0, 255, 0), 3)

                            for i in range(21):
                                cv2.circle(white, (self.pts[i][0] + os, self.pts[i][1] + os1), 2, (0, 0, 255), 1)

                            res = white
                            self.predict(res)

                            self.current_image2 = Image.fromarray(res)
                            imgtk = ImageTk.PhotoImage(image=self.current_image2)
                            self.panel2.imgtk = imgtk
                            self.panel2.config(image=imgtk)
                            self.panel3.config(text=self.current_symbol, font=("Courier", 30, "bold"))

                            self.b1.config(text=self.word1, command=self.action1)
                            self.b2.config(text=self.word2, command=self.action2)
                            self.b3.config(text=self.word3, command=self.action3)
                            self.b4.config(text=self.word4, command=self.action4)

                self.panel5.config(text=self.str)
        except Exception:
            print(Exception.__traceback__)
            hands, _ = hd.findHands(cv2image, draw=False, flipType=True)
            cv2image_copy = np.array(cv2image)
            cv2image = cv2.cvtColor(cv2image, cv2.COLOR_BGR2RGB)
            self.current_image = Image.fromarray(cv2image)
            imgtk = ImageTk.PhotoImage(image=self.current_image)
            self.panel.imgtk = imgtk
            self.panel.config(image=imgtk)

            if hands:
                hand = hands[0]
                x, y, w, h = hand['bbox']
                image = cv2image_copy[y - offset:y + h + offset, x - offset:x + w + offset]
                white = cv2.imread("white.jpg")
                handz = []
                if image is not None and image.size > 0:
                    handz, _ = hd2.findHands(image, draw=False, flipType=True)
                    self.ccc += 1
                if handz:
                    hand = handz[0]
                    self.pts = hand['lmList']
                    os = ((400 - w) // 2) - 15
                    os1 = ((400 - h) // 2) - 15
                    for t in range(0, 4):
                        cv2.line(white, (self.pts[t][0] + os, self.pts[t][1] + os1),
                                 (self.pts[t + 1][0] + os, self.pts[t + 1][1] + os1), (0, 255, 0), 3)
                    for t in range(5, 8):
                        cv2.line(white, (self.pts[t][0] + os, self.pts[t][1] + os1),
                                 (self.pts[t + 1][0] + os, self.pts[t + 1][1] + os1), (0, 255, 0), 3)
                    for t in range(9, 12):
                        cv2.line(white, (self.pts[t][0] + os, self.pts[t][1] + os1),
                                 (self.pts[t + 1][0] + os, self.pts[t + 1][1] + os1), (0, 255, 0), 3)
                    for t in range(13, 16):
                        cv2.line(white, (self.pts[t][0] + os, self.pts[t][1] + os1),
                                 (self.pts[t + 1][0] + os, self.pts[t + 1][1] + os1), (0, 255, 0), 3)
                    for t in range(17, 20):
                        cv2.line(white, (self.pts[t][0] + os, self.pts[t][1] + os1),
                                 (self.pts[t + 1][0] + os, self.pts[t + 1][1] + os1), (0, 255, 0), 3)
                    cv2.line(white, (self.pts[5][0] + os, self.pts[5][1] + os1),
                             (self.pts[9][0] + os, self.pts[9][1] + os1), (0, 255, 0), 3)
                    cv2.line(white, (self.pts[9][0] + os, self.pts[9][1] + os1),
                             (self.pts[13][0] + os, self.pts[13][1] + os1), (0, 255, 0), 3)
                    cv2.line(white, (self.pts[13][0] + os, self.pts[13][1] + os1),
                             (self.pts[17][0] + os, self.pts[17][1] + os1), (0, 255, 0), 3)
                    cv2.line(white, (self.pts[0][0] + os, self.pts[0][1] + os1),
                             (self.pts[5][0] + os, self.pts[5][1] + os1), (0, 255, 0), 3)
                    cv2.line(white, (self.pts[0][0] + os, self.pts[0][1] + os1),
                             (self.pts[17][0] + os, self.pts[17][1] + os1), (0, 255, 0), 3)
                    for i in range(21):
                        cv2.circle(white, (self.pts[i][0] + os, self.pts[i][1] + os1), 2, (0, 0, 255), 1)

                    res = white
                    self.predict(res)
                    self.current_image2 = Image.fromarray(res)
                    imgtk = ImageTk.PhotoImage(image=self.current_image2)
                    self.panel2.imgtk = imgtk
                    self.panel2.config(image=imgtk)
                    self.panel3.config(text=self.current_symbol, font=("Courier", 30, "bold"))
                    self.b1.config(text=self.word1, command=self.action1)
                    self.b2.config(text=self.word2, command=self.action2)
                    self.b3.config(text=self.word3, command=self.action3)
                    self.b4.config(text=self.word4, command=self.action4)

            self.panel5.config(text=self.str)
        except Exception:
            print("==", traceback.format_exc())
        finally:
            self.root.after(1, self.video_loop)

    def distance(self, x, y):
        return math.sqrt(((x[0] - y[0]) ** 2) + ((x[1] - y[1]) ** 2))

    def action1(self):
        idx_space = self.str.rfind(" ")
        idx_word = self.str.find(self.word, idx_space)
        self.str = self.str[:idx_word] + self.word1.upper()

    def action2(self):
        idx_space = self.str.rfind(" ")
        idx_word = self.str.find(self.word, idx_space)
        self.str = self.str[:idx_word] + self.word2.upper()

    def action3(self):
        idx_space = self.str.rfind(" ")
        idx_word = self.str.find(self.word, idx_space)
        self.str = self.str[:idx_word] + self.word3.upper()

    def action4(self):
        idx_space = self.str.rfind(" ")
        idx_word = self.str.find(self.word, idx_space)
        self.str = self.str[:idx_word] + self.word4.upper()

    def predict(self, test_image):
        white = test_image
        white = white.reshape(1, 400, 400, 3)
        prob = np.array(self.model.predict(white)[0], dtype='float32')
        ch1 = np.argmax(prob, axis=0)
        prob[ch1] = 0
        ch2 = np.argmax(prob, axis=0)
        prob[ch2] = 0
        ch3 = np.argmax(prob, axis=0)
        prob[ch3] = 0

        pl = [ch1, ch2]

        l = [[5, 2], [5, 3], [3, 5], [3, 6], [3, 0], [3, 2], [6, 4], [6, 1], [6, 2], [6, 6], [6, 7], [6, 0], [6, 5],
             [4, 1], [1, 0], [1, 1], [6, 3], [1, 6], [5, 6], [5, 1], [4, 5], [1, 4], [1, 5], [2, 0], [2, 6], [4, 6],
             [1, 0], [5, 7], [1, 6], [6, 1], [7, 6], [2, 5], [7, 1], [5, 4], [7, 0], [7, 5], [7, 2]]
        if pl in l:
            if (self.pts[6][1] < self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][1]):
                ch1 = 0

        l = [[2, 2], [2, 1]]
        if pl in l:
            if (self.pts[5][0] < self.pts[4][0]):
                ch1 = 0

        l = [[0, 0], [0, 6], [0, 2], [0, 5], [0, 1], [0, 7], [5, 2], [7, 6], [7, 1]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[0][0] > self.pts[8][0] and self.pts[0][0] > self.pts[4][0] and self.pts[0][0] > self.pts[12][0] and self.pts[0][0] > self.pts[16][0] and self.pts[0][0] > self.pts[20][0]) and self.pts[5][0] > self.pts[4][0]:
                ch1 = 2

        l = [[6, 0], [6, 6], [6, 2]]
        pl = [ch1, ch2]
        if pl in l:
            if self.distance(self.pts[8], self.pts[16]) < 52:
                ch1 = 2

        l = [[1, 4], [1, 5], [1, 6], [1, 3], [1, 0]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[6][1] > self.pts[8][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][1] and self.pts[0][0] < self.pts[8][0] and self.pts[0][0] < self.pts[12][0] and self.pts[0][0] < self.pts[16][0] and self.pts[0][0] < self.pts[20][0]:
                ch1 = 3

        l = [[4, 6], [4, 1], [4, 5], [4, 3], [4, 7]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[4][0] > self.pts[0][0]:
                ch1 = 3

        l = [[5, 3], [5, 0], [5, 7], [5, 4], [5, 2], [5, 1], [5, 5]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[2][1] + 15 < self.pts[16][1]:
                ch1 = 3

        l = [[6, 4], [6, 1], [6, 2]]
        pl = [ch1, ch2]
        if pl in l:
            if self.distance(self.pts[4], self.pts[11]) > 55:
                ch1 = 4

        l = [[1, 4], [1, 6], [1, 1]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.distance(self.pts[4], self.pts[11]) > 50) and (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][1]):
                ch1 = 4

        l = [[3, 6], [3, 4]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[4][0] < self.pts[0][0]):
                ch1 = 4

        l = [[2, 2], [2, 5], [2, 4]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[1][0] < self.pts[12][0]):
                ch1 = 4

        l = [[3, 6], [3, 5], [3, 4]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][1]) and self.pts[4][1] > self.pts[10][1]:
                ch1 = 5

        l = [[3, 2], [3, 1], [3, 6]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[4][1] + 17 > self.pts[8][1] and self.pts[4][1] + 17 > self.pts[12][1] and self.pts[4][1] + 17 > self.pts[16][1] and self.pts[4][1] + 17 > self.pts[20][1]:
                ch1 = 5

        l = [[4, 4], [4, 5], [4, 2], [7, 5], [7, 6], [7, 0]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[4][0] > self.pts[0][0]:
                ch1 = 5

        l = [[0, 2], [0, 6], [0, 1], [0, 5], [0, 0], [0, 7], [0, 4], [0, 3], [2, 7]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[0][0] < self.pts[8][0] and self.pts[0][0] < self.pts[12][0] and self.pts[0][0] < self.pts[16][0] and self.pts[0][0] < self.pts[20][0]:
                ch1 = 5

        l = [[5, 7], [5, 2], [5, 6]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[3][0] < self.pts[0][0]:
                ch1 = 7

        l = [[4, 6], [4, 2], [4, 4], [4, 1], [4, 5], [4, 7]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[6][1] < self.pts[8][1]:
                ch1 = 7

        l = [[6, 7], [0, 7], [0, 1], [0, 0], [6, 4], [6, 6], [6, 5], [6, 1]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[18][1] > self.pts[20][1]:
                ch1 = 7

        l = [[0, 4], [0, 2], [0, 3], [0, 1], [0, 6]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[5][0] > self.pts[16][0]:
                ch1 = 6

        l = [[7, 2]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[18][1] < self.pts[20][1] and self.pts[8][1] < self.pts[10][1]:
                ch1 = 6

        l = [[2, 1], [2, 2], [2, 6], [2, 7], [2, 0]]
        pl = [ch1, ch2]
        if pl in l:
            if self.distance(self.pts[8], self.pts[16]) > 50:
                ch1 = 6

        l = [[4, 6], [4, 2], [4, 1], [4, 4]]
        pl = [ch1, ch2]
        if pl in l:
            if self.distance(self.pts[4], self.pts[11]) < 60:
                ch1 = 6

        l = [[1, 4], [1, 6], [1, 0], [1, 2]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[5][0] - self.pts[4][0] - 15 > 0:
                ch1 = 6

        l = [[5, 0], [5, 1], [5, 4], [5, 5], [5, 6], [6, 1], [7, 6], [0, 2], [7, 1], [7, 4], [6, 6], [7, 2], [5, 0], [6, 3], [6, 4], [7, 5], [7, 2]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1] and self.pts[18][1] > self.pts[20][1]):
                ch1 = 1

        l = [[6, 1], [6, 0], [0, 3], [6, 4], [2, 2], [0, 6], [6, 2], [7, 6], [4, 6], [4, 1], [4, 2], [0, 2], [7, 1], [7, 4], [6, 6], [7, 2], [7, 5], [7, 2]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[6][1] < self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1] and self.pts[18][1] > self.pts[20][1]):
                ch1 = 1

        l = [[6, 1], [6, 0], [4, 2], [4, 1], [4, 6], [4, 4]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1] and self.pts[18][1] > self.pts[20][1]):
                ch1 = 1

        l = [[5, 0], [3, 4], [3, 0], [3, 1], [3, 5], [5, 5], [5, 4], [5, 1], [7, 6]]
        pl = [ch1, ch2]
        if pl in l:
            if ((self.pts[6][1] > self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][1]) and (self.pts[2][0] < self.pts[0][0]) and self.pts[4][1] > self.pts[14][1]):
                ch1 = 1

        l = [[4, 1], [4, 2], [4, 4]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.distance(self.pts[4], self.pts[11]) < 50) and (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][1]):
                ch1 = 1

        l = [[3, 4], [3, 0], [3, 1], [3, 5], [3, 6]]
        pl = [ch1, ch2]
        if pl in l:
            if ((self.pts[6][1] > self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][1]) and (self.pts[2][0] < self.pts[0][0]) and self.pts[14][1] < self.pts[4][1]):
                ch1 = 1

        l = [[6, 6], [6, 4], [6, 1], [6, 2]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[5][0] - self.pts[4][0] - 15 < 0:
                ch1 = 1

        l = [[5, 4], [5, 5], [5, 1], [0, 3], [0, 7], [5, 0], [0, 2], [6, 2], [7, 5], [7, 1], [7, 6], [7, 7]]
        pl = [ch1, ch2]
        if pl in l:
            if ((self.pts[6][1] < self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] > self.pts[20][1])):
                ch1 = 1

        l = [[1, 5], [1, 7], [1, 1], [1, 6], [1, 3], [1, 0]]
        pl = [ch1, ch2]
        if pl in l:
            if (self.pts[4][0] < self.pts[5][0] + 15) and ((self.pts[6][1] < self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] > self.pts[20][1])):
                ch1 = 7

        l = [[5, 5], [5, 0], [5, 4], [5, 1], [4, 6], [4, 1], [7, 6], [3, 0], [3, 5]]
        pl = [ch1, ch2]
        if pl in l:
            if ((self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][1])) and self.pts[4][1] > self.pts[14][1]:
                ch1 = 1

        fg = 13
        l = [[3, 5], [3, 0], [3, 6], [5, 1], [4, 1], [2, 0], [5, 0], [5, 5]]
        pl = [ch1, ch2]
        if pl in l:
            if not (self.pts[0][0] + fg < self.pts[8][0] and self.pts[0][0] + fg < self.pts[12][0] and self.pts[0][0] + fg < self.pts[16][0] and self.pts[0][0] + fg < self.pts[20][0]) and not (self.pts[0][0] > self.pts[8][0] and self.pts[0][0] > self.pts[12][0] and self.pts[0][0] > self.pts[16][0] and self.pts[0][0] > self.pts[20][0]) and self.distance(self.pts[4], self.pts[11]) < 50:
                ch1 = 1

        l = [[5, 0], [5, 5], [0, 1]]
        pl = [ch1, ch2]
        if pl in l:
            if self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1]:
                ch1 = 1

        if ch1 == 0:
            ch1 = 'S'
            if self.pts[4][0] < self.pts[6][0] and self.pts[4][0] < self.pts[10][0] and self.pts[4][0] < self.pts[14][0] and self.pts[4][0] < self.pts[18][0]:
                ch1 = 'A'
            if self.pts[4][0] > self.pts[6][0] and self.pts[4][0] < self.pts[10][0] and self.pts[4][0] < self.pts[14][0] and self.pts[4][0] < self.pts[18][0] and self.pts[4][1] < self.pts[14][1] and self.pts[4][1] < self.pts[18][1]:
                ch1 = 'T'
            if self.pts[4][1] > self.pts[8][1] and self.pts[4][1] > self.pts[12][1] and self.pts[4][1] > self.pts[16][1] and self.pts[4][1] > self.pts[20][1]:
                ch1 = 'E'
            if self.pts[4][0] > self.pts[6][0] and self.pts[4][0] > self.pts[10][0] and self.pts[4][0] > self.pts[14][0] and self.pts[4][1] < self.pts[18][1]:
                ch1 = 'M'
            if self.pts[4][0] > self.pts[6][0] and self.pts[4][0] > self.pts[10][0] and self.pts[4][1] < self.pts[18][1] and self.pts[4][1] < self.pts[14][1]:
                ch1 = 'N'

        if ch1 == 2:
            if self.distance(self.pts[12], self.pts[4]) > 42:
                ch1 = 'C'
            else:
                ch1 = 'O'

        if ch1 == 3:
            if (self.distance(self.pts[8], self.pts[12])) > 72:
                ch1 = 'G'
            else:
                ch1 = 'H'

        if ch1 == 7:
            if self.distance(self.pts[8], self.pts[4]) > 42:
                ch1 = 'Y'
            else:
                ch1 = 'J'

        if ch1 == 4:
            ch1 = 'L'
        if ch1 == 6:
            ch1 = 'X'

        if ch1 == 5:
            if self.pts[4][0] > self.pts[12][0] and self.pts[4][0] > self.pts[16][0] and self.pts[4][0] > self.pts[20][0]:
                if self.pts[8][1] < self.pts[5][1]:
                    ch1 = 'Z'
                else:
                    ch1 = 'Q'
            else:
                ch1 = 'P'

        if ch1 == 1:
            if (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1] and self.pts[18][1] > self.pts[20][1]):
                ch1 = 'B'
            if (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][1]):
                ch1 = 'D'
            if (self.pts[6][1] < self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1] and self.pts[18][1] > self.pts[20][1]):
                ch1 = 'F'
            if (self.pts[6][1] < self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] > self.pts[20][1]):
                ch1 = 'I'
            if (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1] and self.pts[18][1] < self.pts[20][1]):
                ch1 = 'W'
            if (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][1]) and self.pts[4][1] < self.pts[9][1]:
                ch1 = 'K'
            if ((self.distance(self.pts[8], self.pts[12]) - self.distance(self.pts[6], self.pts[10])) < 8) and (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][1]):
                ch1 = 'U'
            if ((self.distance(self.pts[8], self.pts[12]) - self.distance(self.pts[6], self.pts[10])) >= 8) and (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][1]) and (self.pts[4][1] > self.pts[9][1]):
                ch1 = 'V'
            if (self.pts[8][0] > self.pts[12][0]) and (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] < self.pts[20][1]):
                ch1 = 'R'

        if ch1 == 1 or ch1 == 'E' or ch1 == 'S' or ch1 == 'X' or ch1 == 'Y' or ch1 == 'B':
            if (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] < self.pts[12][1] and self.pts[14][1] < self.pts[16][1] and self.pts[18][1] > self.pts[20][1]):
                ch1 = " "

        if ch1 == 'E' or ch1 == 'Y' or ch1 == 'B':
            if (self.pts[4][0] < self.pts[5][0]) and (self.pts[6][1] > self.pts[8][1] and self.pts[10][1] > self.pts[12][1] and self.pts[14][1] > self.pts[16][1] and self.pts[18][1] > self.pts[20][1]):
                ch1 = "next"

        if ch1 == 'Next' or 'B' or 'C' or 'H' or 'F' or 'X':
            if (self.pts[0][0] > self.pts[8][0] and self.pts[0][0] > self.pts[12][0] and self.pts[0][0] > self.pts[16][0] and self.pts[0][0] > self.pts[20][0]) and (self.pts[4][1] < self.pts[8][1] and self.pts[4][1] < self.pts[12][1] and self.pts[4][1] < self.pts[16][1] and self.pts[4][1] < self.pts[20][1]) and (self.pts[4][1] < self.pts[6][1] and self.pts[4][1] < self.pts[10][1] and self.pts[4][1] < self.pts[14][1] and self.pts[4][1] < self.pts[18][1]):
                ch1 = 'Backspace'

        if ch1 == "next" and self.prev_char != "next":
            if self.ten_prev_char[(self.count - 2) % 10] != "next":
                if self.ten_prev_char[(self.count - 2) % 10] == "Backspace":
                    self.str = self.str[0:-1]
                else:
                    if self.ten_prev_char[(self.count - 2) % 10] != "Backspace":
                        self.str = self.str + self.ten_prev_char[(self.count - 2) % 10]
                        letter = self.ten_prev_char[(self.count - 2) % 10]
                        self.speak_engine.say(letter)
                        self.speak_engine.runAndWait()
            else:
                if self.ten_prev_char[(self.count - 0) % 10] != "Backspace":
                    self.str = self.str + self.ten_prev_char[(self.count - 0) % 10]

        if ch1 == "  " and self.prev_char != "  ":
            self.str = self.str + "  "

        self.prev_char = ch1
        self.current_symbol = ch1
        self.count += 1
        self.ten_prev_char[self.count % 10] = ch1

        if len(self.str.strip()) != 0:
            st = self.str.rfind(" ")
            ed = len(self.str)
            word = self.str[st + 1:ed]
            self.word = word
            if len(word.strip()) != 0:
                ddd.check(word)
                lenn = len(ddd.suggest(word))
                if lenn >= 4:
                    self.word4 = ddd.suggest(word)[3]
                if lenn >= 3:
                    self.word3 = ddd.suggest(word)[2]
                if lenn >= 2:
                    self.word2 = ddd.suggest(word)[1]
                if lenn >= 1:
                    self.word1 = ddd.suggest(word)[0]
            else:
                self.word1 = self.word2 = self.word3 = self.word4 = " "

    def destructor(self):
        print(self.ten_prev_char)
        self.root.destroy()
        self.vs.release()
        cv2.destroyAllWindows()


print("Starting Application...")
(Application()).root.mainloop()
