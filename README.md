# Real-Time ASL and Audio Conversion System

## Overview

An AI-powered accessibility system that enables real-time communication between hearing-impaired and non-hearing-impaired individuals through bidirectional conversion between sign language, text, and speech. The application combines Computer Vision, Deep Learning, OCR, and Speech Processing technologies to provide an interactive communication platform.

## Features

* Real-time ASL gesture recognition using MediaPipe and CNN.
* Gesture-to-Text and Text-to-Speech conversion.
* Speech-to-Text processing for two-way communication.
* OCR-based text extraction from images using Tesseract.
* Object and face recognition using YOLOv5.
* Flask-based web application with near real-time processing.

## Tech Stack

**Languages:** Python

**Frameworks & Libraries:** Flask, TensorFlow, Keras, OpenCV, MediaPipe, Tesseract OCR, SpeechRecognition, gTTS

**AI & Computer Vision:** CNN, YOLOv5, MediaPipe Hand Tracking

**Tools:** Git, GitHub

## Results

* Achieved ~92% accuracy in ASL gesture recognition.
* Supports 26 ASL alphabet classes.
* Provides real-time gesture, speech, and image-based interaction.

## Installation

### Clone Repository

```bash
git clone https://github.com/riya1o1/Real-Time-Asl-and-Audio-Convertion-System.git
cd Real-Time-Asl-and-Audio-Convertion-System
```

### Create Virtual Environment

```bash
python -m venv venv
```

### Activate Environment

Windows:

```bash
venv\Scripts\activate
```

Linux/Mac:

```bash
source venv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run Application

```bash
python app.py
```

## Future Enhancements

* Sentence-level sign language recognition
* Multilingual support
* Mobile application deployment
* Cloud deployment using AWS/Azure

## Author

**Riya Singh**
B.Tech – Information Science & Engineering
Dayananda Sagar College of Engineering
