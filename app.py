from flask import Flask, render_template, url_for, request
import sqlite3
#from A_Recognition import analyse
import os
from flask import Flask, render_template, request, send_file ,jsonify
from gtts import gTTS
from mutagen.mp3 import MP3
import pygame
import time
import os
import speech_recognition as sr
import pyttsx3
import uuid
import sqlite3

import nltk
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer

from bing_image_downloader import downloader

app = Flask(__name__)


# ------------------ NLTK SETUP (RUN ONCE) ------------------
nltk.download('punkt')
nltk.download('averaged_perceptron_tagger')
nltk.download('wordnet')




@app.route('/')
def home():
    return render_template('userlog.html')

@app.route('/userlog.html')
def user():
    return render_template('userlog.html')

# ------------------ MAIN ROUTE ------------------
@app.route('/demo', methods=['GET', 'POST'])
def animation():
    if request.method == 'POST':
        text = request.form.get('sen')

        if not text:
            return render_template('animation.html', error="Enter text")

        text = text.lower()
        print("Input:", text)

        gestures = os.listdir('static')
        gesture = []
        for name in gestures:
            gesture.append(name.replace('.mp4', '').lower())
        if text in  gesture:
            # Tokenization
            words = word_tokenize(text)
            tagged = nltk.pos_tag(words)

            # Tense detection
            tense = {
                "future": len([w for w in tagged if w[1] == "MD"]),
                "present": len([w for w in tagged if w[1] in ["VBP", "VBZ","VBG"]]),
                "past": len([w for w in tagged if w[1] in ["VBD", "VBN"]]),
                "present_continuous": len([w for w in tagged if w[1] == "VBG"])
            }

            # Stopwords
            stop_words = set([
                "is","was","are","were","be","been","being",
                "have","has","had","do","does","did","a","the"
            ])

            # Lemmatization
            lr = WordNetLemmatizer()
            filtered = []

            for w, p in tagged:
                if w not in stop_words:
                    if p[1] in ['VBG','VBD','VBZ','VBN','NN']:
                        filtered.append(lr.lemmatize(w, pos='v'))
                    else:
                        filtered.append(lr.lemmatize(w))

            print("After NLP:", filtered)

            # Replace I → Me
            words = ['me' if w == 'i' else w for w in filtered]

            # Tense logic
            probable_tense = max(tense, key=tense.get)

            if probable_tense == "past" and tense["past"] > 0:
                words = ["before"] + words
            elif probable_tense == "future" and tense["future"] > 0:
                words = ["will"] + words
            elif probable_tense == "present" and tense["present_continuous"] > 0:
                words = ["now"] + words

            print("After tense:", words)

            # ------------------ VIDEO MATCH ------------------
            output = []

            for w in words:
                w = w.lower().strip()
                video_path = os.path.join("static", w + ".mp4")

                if os.path.exists(video_path):
                    output.append({"type": "video", "value": w})
                else:
                    # fallback to characters
                    for ch in w:
                        ch_path = os.path.join("static", ch + ".mp4")

                        if os.path.exists(ch_path):
                            output.append({"type": "video", "value": ch})
                        else:
                            output.append({"type": "text", "value": ch})

            print("Final Output:", output)

            return render_template(
                'animation.html',
                output=output,
                text=text
            )
        else:
            downloader.download(
                text + "  hand gesture",
                limit=1,
                output_dir="static",
                adult_filter_off=True,
                force_replace=False,
                timeout=60
            )

            folder = "static/"+ text + "  hand gesture"
            imgs = []

            for file in os.listdir(folder):
                imgs.append("static/"+ text + "  hand gesture/"+file)

            print(imgs)

            # print(len(imgs))  # should print 5
            
            return render_template('animation.html', text1= imgs)
    return render_template('animation.html')





@app.route('/Live4', methods=['GET', 'POST'])
def Live4():
    
        
    os.system('python image_Live.py')
    #os.system('python image_to_voice.py')
    return render_template('userlog.html')





@app.route('/gesture', methods=['GET', 'POST'])
def gesture():
    os.system("python sign_language_app_pp37.py")

    return render_template('animation.html')


@app.route('/word', methods=['GET', 'POST'])
def word():
    os.system("python update.py")

    return render_template('animation.html')

if __name__ == "__main__":
    if not os.path.exists("static"):
        os.makedirs("static")

    app.run(debug=True, use_reloader=False)
