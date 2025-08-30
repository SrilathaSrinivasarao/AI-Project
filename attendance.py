import cv2
import face_recognition
import numpy as np
import os
import mysql.connector
from datetime import datetime, date
import pyttsx3
import requests
import speech_recognition as sr

# Initialize voice engine
engine = pyttsx3.init()
engine.setProperty('rate', 160)

def speak(text):
    print(">>", text)
    engine.say(text)
    engine.runAndWait()

# Load known faces
known_face_encodings = []
known_face_names = []

known_faces_dir = 'known_faces'
for filename in os.listdir(known_faces_dir):
    if filename.endswith(('.jpg', '.png')):
        path = os.path.join(known_faces_dir, filename)
        image = face_recognition.load_image_file(path)
        encoding = face_recognition.face_encodings(image)
        if encoding:
            known_face_encodings.append(encoding[0])
            known_face_names.append(os.path.splitext(filename)[0])
        else:
            print(f"[WARNING] Face not found in {filename}")

# Connect to MySQL
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="#Sri2latha",
    database="attendanceDB"
)
cursor = db.cursor()

def is_attendance_already_marked(name):
    today = date.today()
    query = "SELECT * FROM attendance WHERE name=%s AND date=%s"
    cursor.execute(query, (name, today))
    return cursor.fetchone() is not None

def mark_attendance(name):
    if not is_attendance_already_marked(name):
        now = datetime.now()
        current_time = now.strftime("%H:%M:%S")
        today = now.date()
        status = "Present"
        query = "INSERT INTO attendance (name, date, time, status) VALUES (%s, %s, %s, %s)"
        cursor.execute(query, (name, today, current_time, status))
        db.commit()

        send_to_esp32(name, status, f"{today} {current_time}")
        speak(f"Attendance marked for {name}")
    else:
        speak(f"{name}, your attendance is already marked.")

def send_to_esp32(name, status, timestamp):
    esp32_ip = "192.168.220.139"
    try:
        params = {"name": name, "status": status, "timestamp": timestamp}
        response = requests.get(f"http://{esp32_ip}/", params=params, timeout=5)
        print("Sent to ESP32:", response.text)
    except requests.exceptions.RequestException as e:
        print("Error sending to ESP32:", e)

# ============== New: Local voice command handling ==============
def get_present_count():
    today = date.today()
    query = "SELECT COUNT(*) FROM attendance WHERE date=%s AND status='Present'"
    cursor.execute(query, (today,))
    count = cursor.fetchone()[0]
    return count

def listen_and_respond():
    recognizer = sr.Recognizer()
    mic = sr.Microphone()
    speak("Listening for your question...")
    with mic as source:
        recognizer.adjust_for_ambient_noise(source)
        audio = recognizer.listen(source)

    try:
        query = recognizer.recognize_google(audio).lower()
        print("You said:", query)

        if "how many" in query and "present" in query:
            count = get_present_count()
            speak(f"Today, {count} students are present.")
        else:
            speak("Sorry, I didn’t understand your question.")
    except sr.UnknownValueError:
        speak("Sorry, I couldn’t hear clearly.")
    except sr.RequestError:
        speak("Speech service is unavailable.")

# ============== Face recognition loop ==============
video_capture = cv2.VideoCapture(0)
print("[INFO] Press 'q' to stop face recognition.")

while True:
    ret, frame = video_capture.read()
    if not ret:
        break

    small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
    rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

    face_locations = face_recognition.face_locations(rgb_small_frame)
    face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

    for face_encoding, face_location in zip(face_encodings, face_locations):
        matches = face_recognition.compare_faces(known_face_encodings, face_encoding)
        name = "Unknown"

        face_distances = face_recognition.face_distance(known_face_encodings, face_encoding)
        if face_distances.size > 0:
            best_match_index = np.argmin(face_distances)
            if matches[best_match_index]:
                name = known_face_names[best_match_index]
                mark_attendance(name)

        top, right, bottom, left = [v * 4 for v in face_location]
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
        cv2.putText(frame, name, (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)

    cv2.imshow('Face Recognition Attendance', frame)

    if cv2.waitKey(10) & 0xFF == ord('q'):
        break

# ============== After face recognition ends ==============
video_capture.release()
cv2.destroyAllWindows()
cursor.close()
db.close()

# Ask the question here
listen_and_respond()
