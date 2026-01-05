import speech_recognition as sr
import pyttsx3
import pywhatkit as kit
import geocoder
import webbrowser
import time

import datetime
import sqlite3
import numpy as np
import librosa
from typing import List, Dict

# Initialize TTS engine
engine = pyttsx3.init()
engine.setProperty('rate', 150)

# Database setup for emergency contacts
def setup_database():

    conn = sqlite3.connect('emergency_contacts.db')
    c = conn.cursor()   
    c.execute('''CREATE TABLE IF NOT EXISTS contacts
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                 name TEXT NOT NULL,
                 phone TEXT NOT NULL,
                 is_primary INTEGER DEFAULT 0)''')
    conn.commit()

    conn.close()

def add_emergency_contact(name: str, phone: str, is_primary: bool = False):
    conn = sqlite3.connect('emergency_contacts.db')
    c = conn.cursor()
    c.execute("INSERT INTO contacts (name, phone, is_primary) VALUES (?, ?, ?)",
              (name, phone, 1 if is_primary else 0))
    conn.commit()
    conn.close()

def get_emergency_contacts() -> List[Dict]:
    conn = sqlite3.connect('emergency_contacts.db')
    c = conn.cursor()
    c.execute("SELECT name, phone, is_primary FROM contacts")
    contacts = [{'name': row[0], 'phone': row[1], 'is_primary': row[2]} for row in c.fetchall()]
    conn.close()
    return contacts

# Audio processing for shout detection
def is_shout(audio_data: np.ndarray, sample_rate: int = 22050, threshold: float = 0.1) -> bool:
    try:
        rms = librosa.feature.rms(y=audio_data)[0].mean()

        return rms > threshold
    except Exception as e:
        print(f"Error analyzing audio: {e}")
        return False

# Speech recognition with shout detection
def listen() -> tuple[str, bool]:
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("🎤 Listening...")
        recognizer.adjust_for_ambient_noise(source)
        try:
            audio = recognizer.listen(source, timeout=5)
            audio_data = np.frombuffer(audio.get_raw_data(), dtype=np.int16).astype(np.float32)
            shout = is_shout(audio_data, audio.sample_rate)
            command = recognizer.recognize_google(audio)
            print(f"🧑 You said: {command}")
            return command.lower(), shout
        except sr.WaitTimeoutError:
            speak("Listening timed out. Try again.")
            return "", False
        except sr.UnknownValueError:
            speak("Sorry, I didn't catch that.")
            return "", False
        except sr.RequestError:
            speak("Speech recognition service is unavailable.")
            return "", False
        except Exception as e:
            speak(f"An error occurred: {str(e)}")
            return "", False

# Text-to-speech
def speak(text: str):
    print(f"🗣️ Assistant: {text}")
    engine.say(text)
    engine.runAndWait()

# Get current location
def get_current_location() -> tuple[float, float]:
    try:
        g = geocoder.ip('me')
        if g.latlng:
            return g.latlng
        speak("Location unavailable. Using default coordinates.")
        return 28.6139, 77.2090  # Default: New Delhi
    except Exception as e:
        speak("Failed to get location. Using default coordinates.")
        print(f"Location error: {e}")
        return 28.6139, 77.2090

# Send WhatsApp messages with improved error handling
def send_whatsapp_message(phone_number: str, lat: float, lng: float):
    location_url = f"https://www.google.com/maps?q={lat},{lng}"
    message = (
        "🚨 *Emergency Alert* 🚨\n"
        "I am in danger. Please help me immediately!\n"
        f"📍 Location: {location_url}\n"
        "📞 Try calling me now. This is urgent!"
    )
    num_messages = 3
    gap_seconds = 20  # Increased gap to avoid WhatsApp spam detection

    try:
        # Ensure phone number is in correct format
        if not phone_number.startswith('+'):
            phone_number = f"+{phone_number}"
        print(f"Attempting to send message to {phone_number}...")
        for i in range(num_messages):
            speak(f"Sending emergency message {i+1} to {phone_number}...")
            print(f"Sending message {i+1}...")
            kit.sendwhatmsg_instantly(
                phone_no=phone_number,
                message=message,
                wait_time=15,  # Increased wait time for stability
                tab_close=False  # Keep tab open to avoid interruptions
            )
            print(f"Message {i+1} sent successfully.")
            time.sleep(gap_seconds)
        speak("All emergency messages sent.")
        webbrowser.get().open_new_tab('')  # Close WhatsApp tab manually if needed
    except Exception as e:
        speak(f"Failed to send WhatsApp message to {phone_number}.")
        print(f"WhatsApp error: {e}")
        raise  # Raise exception for debugging

# Simulate emergency call
def emergency_call():
    speak("Simulating emergency call to primary contact... (Please call manually)")
    contacts = get_emergency_contacts()
    primary_contacts = [c for c in contacts if c['is_primary']]
    if primary_contacts:
        print(f"📞 Dialing primary contact: {primary_contacts[0]['phone']}")
    else:
        print("📞 No primary contact set.")

# Share location via Google Maps
def share_location():
    lat, lng = get_current_location()
    speak("Opening Google Maps with your location.")
    webbrowser.open(f"https://www.google.com/maps?q={lat},{lng}")

# Main emergency response
def trigger_emergency():
    speak("Emergency detected! Initiating response...")
    emergency_call()
    share_location()
    contacts = get_emergency_contacts()
    if not contacts:
        speak("No emergency contacts found. Please add contacts.")
        return
    lat, lng = get_current_location()
    for contact in contacts:
        try:
            send_whatsapp_message(contact['phone'], lat, lng)
        except Exception as e:
            print(f"Failed to send message to {contact['phone']}: {e}")

# CLI menu for configuration
def main_menu():
    print("\n=== Voice-Activated Emergency Alert System ===")
    print("1. Add Emergency Contact")
    print("2. View Emergency Contacts")
    print("3. Start Emergency Detection")
    print("4. Test WhatsApp Message")
    print("5. Exit")
    return input("Enter your choice: ")

# Test WhatsApp messaging
def test_whatsapp():
    phone = input("Enter phone number to test WhatsApp message (e.g., +919876543210): ")
    lat, lng = get_current_location()
    send_whatsapp_message(phone, lat, lng)

# Main application
def main():
    setup_database()
    # Add default contacts for testing (replace with your number)
    if not get_emergency_contacts():
        add_emergency_contact("Emergency Contact", "+918750752534", is_primary=True)  # Replace with valid number
        add_emergency_contact("Family Member", "+919565012662")  # Replace with valid number

    while True:
        choice = main_menu()


        if choice == '1':
            name = input("Enter contact name: ")

            phone = input("Enter phone number (e.g., +919876543210): ")
            primary = input("Set as primary contact? (y/n): ").lower() == 'y'
            add_emergency_contact(name, phone, primary)
            speak("Contact added successfully!")

        elif choice == '2':
            contacts = get_emergency_contacts()
            print("\nEmergency Contacts:")
            for i, contact in enumerate(contacts, 1):
                print(f"{i}. {contact['name']}: {contact['phone']} {'(Primary)' if contact['is_primary'] else ''}")

        elif choice == '3':
            speak("Starting emergency detection. Say 'help' loudly to trigger.")
            while True:
                command, is_loud = listen()
                if "exit" in command or "stop" in command:
                    speak("Stopping detection. Stay safe!")
                    break
                elif "help" in command and is_loud:
                    trigger_emergency()
                elif command:
                    speak(f"You said: {command}")

        elif choice == '4':
            test_whatsapp()

        elif choice == '5':
            speak("Exiting application. Stay safe!")
            break

        else:
            speak("Invalid choice, please try again.")

if __name__ == "__main__":
    main()
