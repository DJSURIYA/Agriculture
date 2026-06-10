import nltk
from nltk.stem import WordNetLemmatizer
lemmatizer = WordNetLemmatizer()
import pickle
import numpy as np
from gtts import gTTS
from pygame import mixer
import os
import json
import random
from googletrans import Translator
from keras.models import load_model
import google.generativeai as genai
import tempfile
import re

# -------------------- GEMINI CONFIGURATION --------------------
genai.configure(api_key="AIzaSyCh9OfCXzfByssubGfaec3CjadpYYtt2T4")  # 🔑 Replace with your valid key
gemini_model = genai.GenerativeModel("gemini-2.5-flash")

# -------------------- LOAD CHATBOT FILES --------------------
model = load_model('Chatbot/chatbot_model.h5')
intents = json.loads(open('Chatbot/intents.json', encoding='utf-8').read())
words = pickle.load(open('Chatbot/words.pkl', 'rb'))
classes = pickle.load(open('Chatbot/classes.pkl', 'rb'))

# -------------------- CLEAN USER INPUT --------------------
def clean_up_sentence(sentence, source_lang='en', target_lang='en'):
    translator = Translator()
    translation = translator.translate(sentence, src=source_lang, dest=target_lang).text
    sentence_words = nltk.word_tokenize(translation)
    sentence_words = [lemmatizer.lemmatize(word.lower()) for word in sentence_words]
    return sentence_words

# -------------------- BAG OF WORDS --------------------
def bow(sentence, words, show_details=True):
    sentence_words = clean_up_sentence(sentence)
    bag = [0] * len(words)
    for s in sentence_words:
        for i, w in enumerate(words):
            if w == s:
                bag[i] = 1
                if show_details:
                    print(f"found in bag: {w}")
    return np.array(bag)

# -------------------- INTENT PREDICTION --------------------
def predict_class(sentence, model):
    p = bow(sentence, words, show_details=False)
    res = model.predict(np.array([p]))[0]
    ERROR_THRESHOLD = 0.25
    results = [[i, r] for i, r in enumerate(res) if r > ERROR_THRESHOLD]
    results.sort(key=lambda x: x[1], reverse=True)
    return [{"intent": classes[r[0]], "probability": str(r[1])} for r in results]

# -------------------- SAFE VOICE FUNCTION --------------------
def speak_response(text):
    """
    Generate voice safely using a temporary file (no permission issues).
    Works on both local and Django server environments.
    """
    try:
        tmp_path = os.path.join(tempfile.gettempdir(), "response.mp3")
        tts = gTTS(text=text, lang='en')
        tts.save(tmp_path)

        try:
            mixer.init()
            mixer.music.load(tmp_path)
            # mixer.music.play()  # Optional: uncomment to play locally
        except Exception as e:
            print("🎧 Audio playback skipped (server environment):", e)
    except Exception as e:
        print("⚠️ TTS Error:", e)

# -------------------- CLEAN MARKDOWN --------------------
def clean_markdown(text):
    """
    Remove Markdown symbols like **bold**, *italic*, `code`, etc.
    Also removes bullets or numbered list markers.
    """
    text = re.sub(r'(\*\*|__)(.*?)\1', r'\2', text)   # **bold**
    text = re.sub(r'(\*|_)(.*?)\1', r'\2', text)      # *italic*
    text = re.sub(r'`(.*?)`', r'\1', text)            # `code`
    text = re.sub(r'^[\-\+\*]\s+', '', text, flags=re.MULTILINE)  # list markers
    return text

# -------------------- RESPONSE FROM DATASET --------------------
def getResponse(ints, intents_json, source_lang='en', target_lang='en'):
    tag = ints[0]['intent']
    list_of_intents = intents_json['intents']
    translator = Translator()

    for i in list_of_intents:
        if i['tag'] == tag:
            result = random.choice(i['responses'])
            translation = translator.translate(result, src=source_lang, dest=target_lang).text
            result = translation
            speak_response(result)
            return result
    return "You must ask the right questions."

# -------------------- MAIN CHATBOT FUNCTION --------------------
def chatbot_response(msg):
    print(f"\n🧩 User Question: {msg}")  # Log question in terminal

    ints = predict_class(msg, model)

    # ✅ Case 1: Known intent with good confidence
    if len(ints) > 0 and float(ints[0]['probability']) > 0.65:
        print(f"🔎 Matched Intent: {ints[0]['intent']} (Confidence: {ints[0]['probability']})")
        res = getResponse(ints, intents)
        print(f"🤖 Bot Response: {res}\n")
        return res

    # 🚀 Case 2: Unknown or low-confidence → Gemini fallback
    else:
        print("⚠️ No matching intent found. Using Gemini API...")
        prompt = f"You are an agriculture expert. Reply briefly in 5 lines: {msg}"
        try:
            response = gemini_model.generate_content(prompt)
            result = response.text.strip()[:400]  # keep concise (~5 lines)
            result = clean_markdown(result)       # <-- remove Markdown symbols
        except Exception as e:
            result = "Sorry, I’m having trouble connecting to Gemini API right now."
            print("❌ Gemini API Error:", e)

        speak_response(result)
        print(f"🤖 Gemini Response: {result}\n")
        return result

# -------------------- LOCAL TEST (optional) --------------------
if __name__ == "__main__":
    print("🌾 Agriculture Chatbot Ready! Type 'quit' to stop.")
    while True:
        msg = input("You: ")
        if msg.lower() == "quit":
            break
        res = chatbot_response(msg)
        print("Bot:", res)
