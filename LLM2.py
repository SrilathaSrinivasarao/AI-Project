import mysql.connector
from datetime import date
from pyttsx3 import init
import speech_recognition as sr

# Text-to-speech engine
engine = init()
engine.setProperty('rate', 160)

def speak(text):
    print(">>", text)
    engine.say(text)
    engine.runAndWait()

# MySQL connection
def connect_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="#Sri2latha",
        database="attendanceDB"
    )

def get_present_count():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM attendance WHERE date = %s", (date.today(),))
    result = cur.fetchone()[0]
    conn.close()
    return result

def get_absent_list():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT name FROM students")
    all_students = set([row[0] for row in cur.fetchall()])
    cur.execute("SELECT DISTINCT name FROM attendance WHERE date = %s", (date.today(),))
    present = set([row[0] for row in cur.fetchall()])
    conn.close()
    return list(all_students - present)

def get_present_names():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT name FROM attendance WHERE date = %s", (date.today(),))
    result = [row[0] for row in cur.fetchall()]
    conn.close()
    return result

def get_total_students():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM students")
    total = cur.fetchone()[0]
    conn.close()
    return total

def handle_query(query):
    if "how many" in query and "present" in query:
        count = get_present_count()
        speak(f"Today, {count} students are present.")
    elif "how many" in query and "absent" in query:
        absent = len(get_absent_list())
        speak(f"Today, {absent} students are absent.")
    elif "who" in query and "absent" in query:
        names = get_absent_list()
        if names:
            speak("Absent students are: " + ", ".join(names))
        else:
            speak("No absentees today.")
    elif "who" in query and "present" in query:
        names = get_present_names()
        speak("Present students are: " + ", ".join(names))
    elif "how many" in query and "students" in query:
        speak(f"There are {get_total_students()} total students.")
    else:
        speak("Sorry, I couldn't understand your question.")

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
        handle_query(query)
    except sr.UnknownValueError:
        speak("Sorry, I couldn’t hear clearly.")
    except sr.RequestError:
        speak("Speech service is unavailable.")
