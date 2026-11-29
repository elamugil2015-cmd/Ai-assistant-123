#!/usr/bin/env python3
"""
OmniVoice AI — All-in-One GitHub Setup & Project Generator Script
=================================================================
Upload this single file (`setup_omnivoice_ai.py`) to GitHub (or run it locally)
to automatically generate the entire OmniVoice AI Flutter mobile app, Python FastAPI
backend, and GitHub Actions Android APK build workflow.

Usage:
    python3 setup_omnivoice_ai.py
"""

import os

FILES = {
    "README.md": """# OmniVoice AI — Multilingual Voice & Chat Assistant

A cross-platform Flutter app and FastAPI backend that speaks and understands **Tamil, Hindi, Malayalam, Telugu, Kannada, Odia, English**, and **90+ global languages**.

## Quick Setup (All-in-One Single File)

1. Run the single setup file to unpack all project files:
   ```bash
   python3 setup_omnivoice_ai.py
   ```
2. Update `baseUrl` in `lib/main.dart` with your deployed FastAPI backend HTTPS URL.
3. Commit and push the generated files to the `main` branch on GitHub:
   ```bash
   git add .
   git commit -m "Generate OmniVoice AI project files"
   git push origin main
   ```
4. Open **Actions -> Build Android APK** on GitHub and download `omnivoice-ai-release-apk` under **Artifacts**.
""",
    ".gitignore": """*.class
*.log
*.pyc
*.swp
.DS_Store
.idea/
.vscode/
.dart_tool/
.flutter-plugins
.flutter-plugins-dependencies
.pub-cache/
.pub/
/build/
__pycache__/
venv/
.env
""",
    ".github/workflows/build-apk.yml": """name: Build Android APK

on:
  push:
    branches:
      - main
  workflow_dispatch:

jobs:
  build-apk:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Generate project files from setup_omnivoice_ai.py if needed
        run: |
          if [ ! -f "pubspec.yaml" ] && [ -f "setup_omnivoice_ai.py" ]; then
            python3 setup_omnivoice_ai.py
          fi

      - name: Setup Java 17
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: "17"

      - name: Setup Flutter
        uses: subosito/flutter-action@v2
        with:
          channel: stable
          cache: true

      - name: Ensure Android platform files exist
        run: |
          if [ ! -f "android/build.gradle" ] && [ ! -f "android/build.gradle.kts" ]; then
            flutter create --platforms=android .
          fi

      - name: Ensure Android permissions in AndroidManifest.xml
        run: |
          MANIFEST="android/app/src/main/AndroidManifest.xml"
          if [ -f "$MANIFEST" ]; then
            if ! grep -q "android.permission.INTERNET" "$MANIFEST"; then
              sed -i 's/<application/<uses-permission android:name="android.permission.INTERNET"\/>\n    <uses-permission android:name="android.permission.RECORD_AUDIO"\/>\n    <application/' "$MANIFEST"
            fi
          fi

      - name: Install dependencies
        run: flutter pub get

      - name: Build Release APK
        run: flutter build apk --release

      - name: Upload APK artifact
        uses: actions/upload-artifact@v4
        with:
          name: omnivoice-ai-release-apk
          path: build/app/outputs/flutter-apk/app-release.apk
""",
    "pubspec.yaml": """name: omnivoice_ai
description: Multilingual AI assistant app speaking Tamil, Hindi, Malayalam, Telugu, Kannada, Odia, English, and global languages.
publish_to: 'none'
version: 1.0.0+1

environment:
  sdk: '>=3.3.0 <4.0.0'

dependencies:
  flutter:
    sdk: flutter
  http: ^1.2.2
  record: ^6.0.0
  audioplayers: ^6.8.1
  path_provider: ^2.1.4

dev_dependencies:
  flutter_test:
    sdk: flutter
  flutter_lints: ^5.0.0

flutter:
  uses-material-design: true
""",
    "backend/requirements.txt": """fastapi
uvicorn
requests
google-genai
openai
python-multipart
""",
    "backend/main.py": """import os
import base64
import io
import requests
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from openai import OpenAI

app = FastAPI(title="OmniVoice Multilingual AI Assistant API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None
openai_client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

# Indian languages supported natively by Sarvam TTS
INDIAN_TTS_LANGS = {
    "hi-IN", "ta-IN", "te-IN", "kn-IN", "ml-IN",
    "or-IN", "bn-IN", "mr-IN", "gu-IN", "pa-IN", "en-IN"
}

SYSTEM_PROMPT = (
    "You are an intelligent, helpful multilingual AI assistant like ChatGPT and Gemini. "
    "Always respond in the EXACT same language and script the user used. "
    "Keep responses clear, natural, and conversational so they sound great when spoken aloud."
)


def generate_ai_reply(user_text: str, lang_hint: str) -> str:
    if not gemini_client:
        return "GEMINI_API_KEY is not configured on the server."
    prompt = f"{SYSTEM_PROMPT}\n\nDetected Language: {lang_hint}\nUser: {user_text}"
    response = gemini_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return (response.text or "").strip()


def synthesize_speech(text: str, lang_code: str) -> str:
    # Returns base64-encoded audio (WAV/MP3) in Indian or global languages.
    clean_text = text[:900]

    # 1. Use Sarvam AI Bulbul for Tamil, Hindi, Malayalam, Telugu, Kannada, Odia, etc.
    if lang_code in INDIAN_TTS_LANGS and SARVAM_API_KEY:
        try:
            res = requests.post(
                "https://api.sarvam.ai/text-to-speech",
                headers={
                    "api-subscription-key": SARVAM_API_KEY,
                    "Content-Type": "application/json",
                },
                json={
                    "inputs": [clean_text],
                    "target_language_code": lang_code,
                    "speaker": "meera",
                    "model": "bulbul:v3",
                },
                timeout=30,
            )
            if res.status_code == 200:
                audios = res.json().get("audios", [])
                if audios:
                    return audios[0]
        except Exception:
            pass

    # 2. Global fallback for all other languages in the world (OpenAI TTS)
    if openai_client:
        try:
            speech = openai_client.audio.speech.create(
                model="gpt-4o-mini-tts",
                voice="alloy",
                input=clean_text,
            )
            return base64.b64encode(speech.content).decode("utf-8")
        except Exception:
            pass

    return ""


@app.post("/text-chat")
async def text_chat(
    message: str = Form(...),
    language_code: str = Form("auto"),
    speak_reply: bool = Form(True),
):
    reply_text = generate_ai_reply(message, language_code)
    tts_lang = language_code if language_code != "auto" else "en-IN"
    audio_b64 = synthesize_speech(reply_text, tts_lang) if speak_reply else ""

    return {
        "language": tts_lang,
        "user_text": message,
        "ai_text": reply_text,
        "audio_base64": audio_b64,
    }


@app.post("/voice-chat")
async def voice_chat(
    audio: UploadFile = File(...),
    preferred_language: str = Form("auto"),
):
    audio_bytes = await audio.read()
    user_text = ""
    detected_lang = preferred_language

    # 1. Try Sarvam STT first (handles Tamil, Hindi, Malayalam, Telugu, Kannada, Odia, etc.)
    if SARVAM_API_KEY and (preferred_language == "auto" or preferred_language in INDIAN_TTS_LANGS):
        try:
            stt_res = requests.post(
                "https://api.sarvam.ai/speech-to-text",
                headers={"api-subscription-key": SARVAM_API_KEY},
                files={"file": (audio.filename or "audio.m4a", audio_bytes, "audio/m4a")},
                data={
                    "model": "saaras:v3",
                    "language_code": "unknown" if preferred_language == "auto" else preferred_language,
                },
                timeout=30,
            )
            if stt_res.status_code == 200:
                data = stt_res.json()
                user_text = (data.get("transcript") or "").strip()
                detected_lang = data.get("language_code") or "en-IN"
        except Exception:
            pass

    # 2. Global Fallback via OpenAI Whisper (90+ global languages)
    if not user_text and openai_client:
        try:
            audio_file = io.BytesIO(audio_bytes)
            audio_file.name = audio.filename or "audio.m4a"
            transcript = openai_client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
            )
            user_text = (transcript.text or "").strip()
            detected_lang = "global"
        except Exception:
            pass

    if not user_text:
        return {
            "language": "en-IN",
            "user_text": "(Could not hear clearly)",
            "ai_text": "Sorry, I couldn't catch that. Please try speaking again.",
            "audio_base64": "",
        }

    reply_text = generate_ai_reply(user_text, detected_lang)
    audio_b64 = synthesize_speech(reply_text, detected_lang)

    return {
        "language": detected_lang,
        "user_text": user_text,
        "ai_text": reply_text,
        "audio_base64": audio_b64,
    }
""",
    "lib/main.dart": """import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:record/record.dart';
import 'package:audioplayers/audioplayers.dart';
import 'package:path_provider/path_provider.dart';

void main() {
  runApp(const MultilingualAIApp());
}

class MultilingualAIApp extends StatelessWidget {
  const MultilingualAIApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'OmniVoice AI',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark(useMaterial3: true).copyWith(
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF6C63FF),
          brightness: Brightness.dark,
        ),
        scaffoldBackgroundColor: const Color(0xFF0F111A),
      ),
      home: const AssistantScreen(),
    );
  }
}

class ChatMessage {
  final String text;
  final bool isUser;
  final String language;
  final String? audioBase64;

  ChatMessage({
    required this.text,
    required this.isUser,
    this.language = '',
    this.audioBase64,
  });
}

class AssistantScreen extends StatefulWidget {
  const AssistantScreen({super.key});

  @override
  State<AssistantScreen> createState() => _AssistantScreenState();
}

class _AssistantScreenState extends State<AssistantScreen> {
  // Replace with your deployed backend HTTPS URL (e.g., https://your-backend.onrender.com)
  static const String baseUrl = 'https://your-backend-url.example.com';

  final TextEditingController _textController = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  final AudioRecorder _recorder = AudioRecorder();
  final AudioPlayer _player = AudioPlayer();

  final List<ChatMessage> _messages = [
    ChatMessage(
      text: 'வணக்கம்! नमस्ते! നമസ്കാരം! నమస్కారం! ನಮಸ್ಕಾರ! ନମସ୍କାର! Hello!\n\nSpeak or type in Tamil, Hindi, Malayalam, Telugu, Kannada, Odia, English, or any language in the world.',
      isUser: false,
      language: 'Multilingual',
    ),
  ];

  final Map<String, String> _languages = {
    'auto': 'Auto Detect (All Languages)',
    'ta-IN': 'தமிழ் (Tamil)',
    'hi-IN': 'हिन्दी (Hindi)',
    'ml-IN': 'മലയാളം (Malayalam)',
    'te-IN': 'తెలుగు (Telugu)',
    'kn-IN': 'ಕನ್ನಡ (Kannada)',
    'or-IN': 'ଓଡ଼ିଆ (Odia)',
    'en-IN': 'English',
    'bn-IN': 'বাংলা (Bengali)',
    'mr-IN': 'मराठी (Marathi)',
    'gu-IN': 'ગુજરાતી (Gujarati)',
    'pa-IN': 'ਪੰਜਾਬੀ (Punjabi)',
  };

  String _selectedLang = 'auto';
  bool _isRecording = false;
  bool _isLoading = false;
  bool _autoSpeak = true;

  @override
  void dispose() {
    _recorder.dispose();
    _player.dispose();
    _textController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 300),
          curve: Curves.easeOut,
        );
      }
    });
  }

  Future<void> _playBase64Audio(String base64Str) async {
    if (base64Str.isEmpty) return;
    try {
      final bytes = base64Decode(base64Str);
      final dir = await getTemporaryDirectory();
      final file = File('${dir.path}/reply_${DateTime.now().millisecondsSinceEpoch}.wav');
      await file.writeAsBytes(bytes);
      await _player.stop();
      await _player.play(DeviceFileSource(file.path));
    } catch (e) {
      debugPrint('Audio playback error: $e');
    }
  }

  Future<void> _sendTextMessage() async {
    final text = _textController.text.trim();
    if (text.isEmpty || _isLoading) return;

    _textController.clear();
    setState(() {
      _messages.add(ChatMessage(text: text, isUser: true, language: _selectedLang));
      _isLoading = true;
    });
    _scrollToBottom();

    try {
      final response = await http.post(
        Uri.parse('$baseUrl/text-chat'),
        body: {
          'message': text,
          'language_code': _selectedLang,
          'speak_reply': _autoSpeak.toString(),
        },
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(utf8.decode(response.bodyBytes));
        final aiText = data['ai_text'] ?? '';
        final audioB64 = data['audio_base64'] ?? '';

        setState(() {
          _messages.add(ChatMessage(
            text: aiText,
            isUser: false,
            language: data['language'] ?? '',
            audioBase64: audioB64,
          ));
        });
        _scrollToBottom();

        if (_autoSpeak && audioB64.isNotEmpty) {
          await _playBase64Audio(audioB64);
        }
      } else {
        setState(() {
          _messages.add(ChatMessage(
            text: 'Server returned status ${response.statusCode}. Check backend URL.',
            isUser: false,
          ));
        });
      }
    } catch (e) {
      setState(() {
        _messages.add(ChatMessage(text: 'Connection error: $e', isUser: false));
      });
    } finally {
      setState(() => _isLoading = false);
    }
  }

  Future<void> _toggleRecording() async {
    if (_isLoading) return;

    if (!_isRecording) {
      if (await _recorder.hasPermission()) {
        final dir = await getTemporaryDirectory();
        final path = '${dir.path}/user_input.m4a';
        await _recorder.start(const RecordConfig(encoder: AudioEncoder.aacLc), path: path);
        setState(() => _isRecording = true);
      }
    } else {
      final path = await _recorder.stop();
      setState(() {
        _isRecording = false;
        _isLoading = true;
      });

      if (path != null) {
        await _sendVoiceFile(File(path));
      } else {
        setState(() => _isLoading = false);
      }
    }
  }

  Future<void> _sendVoiceFile(File audioFile) async {
    try {
      final request = http.MultipartRequest('POST', Uri.parse('$baseUrl/voice-chat'))
        ..fields['preferred_language'] = _selectedLang
        ..files.add(await http.MultipartFile.fromPath('audio', audioFile.path));

      final streamedResponse = await request.send();
      final response = await http.Response.fromStream(streamedResponse);

      if (response.statusCode == 200) {
        final data = jsonDecode(utf8.decode(response.bodyBytes));
        final userText = data['user_text'] ?? '';
        final aiText = data['ai_text'] ?? '';
        final detectedLang = data['language'] ?? '';
        final audioB64 = data['audio_base64'] ?? '';

        setState(() {
          _messages.add(ChatMessage(
            text: userText,
            isUser: true,
            language: detectedLang,
          ));
          _messages.add(ChatMessage(
            text: aiText,
            isUser: false,
            language: detectedLang,
            audioBase64: audioB64,
          ));
        });
        _scrollToBottom();

        if (_autoSpeak && audioB64.isNotEmpty) {
          await _playBase64Audio(audioB64);
        }
      } else {
        setState(() {
          _messages.add(ChatMessage(
            text: 'Voice server status ${response.statusCode}.',
            isUser: false,
          ));
        });
      }
    } catch (e) {
      setState(() {
        _messages.add(ChatMessage(text: 'Voice error: $e', isUser: false));
      });
    } finally {
      setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        backgroundColor: const Color(0xFF171A26),
        title: const Text('OmniVoice AI', style: TextStyle(fontWeight: FontWeight.bold)),
        actions: [
          IconButton(
            tooltip: _autoSpeak ? 'Voice Reply ON' : 'Voice Reply OFF',
            icon: Icon(_autoSpeak ? Icons.volume_up : Icons.volume_off),
            onPressed: () => setState(() => _autoSpeak = !_autoSpeak),
          ),
          DropdownButtonHideUnderline(
            child: DropdownButton<String>(
              value: _selectedLang,
              dropdownColor: const Color(0xFF1E2233),
              icon: const Icon(Icons.language, color: Colors.white70),
              items: _languages.entries.map((entry) {
                return DropdownMenuItem(
                  value: entry.key,
                  child: Text(entry.value, style: const TextStyle(fontSize: 13)),
                );
              }).toList(),
              onChanged: (val) {
                if (val != null) setState(() => _selectedLang = val);
              },
            ),
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: Column(
        children: [
          Expanded(
            child: ListView.builder(
              controller: _scrollController,
              padding: const EdgeInsets.all(16),
              itemCount: _messages.length,
              itemBuilder: (context, index) {
                final msg = _messages[index];
                return Align(
                  alignment: msg.isUser ? Alignment.centerRight : Alignment.centerLeft,
                  child: Container(
                    margin: const EdgeInsets.symmetric(vertical: 6),
                    padding: const EdgeInsets.all(14),
                    constraints: BoxConstraints(
                      maxWidth: MediaQuery.of(context).size.width * 0.8,
                    ),
                    decoration: BoxDecoration(
                      color: msg.isUser
                          ? const Color(0xFF6C63FF)
                          : const Color(0xFF1E2233),
                      borderRadius: BorderRadius.circular(18),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        if (msg.language.isNotEmpty)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 4),
                            child: Text(
                              msg.language.toUpperCase(),
                              style: const TextStyle(
                                fontSize: 10,
                                color: Colors.white60,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ),
                        Text(
                          msg.text,
                          style: const TextStyle(fontSize: 15, height: 1.4),
                        ),
                        if (!msg.isUser &&
                            msg.audioBase64 != null &&
                            msg.audioBase64!.isNotEmpty)
                          Padding(
                            padding: const EdgeInsets.only(top: 8),
                            child: InkWell(
                              onTap: () => _playBase64Audio(msg.audioBase64!),
                              child: const Row(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  Icon(Icons.play_circle_fill, size: 20, color: Colors.amber),
                                  SizedBox(width: 4),
                                  Text('Replay Voice', style: TextStyle(fontSize: 12)),
                                ],
                              ),
                            ),
                          ),
                      ],
                    ),
                  ),
                );
              },
            ),
          ),
          if (_isLoading)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 8),
              child: LinearProgressIndicator(minHeight: 2),
            ),
          SafeArea(
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
              color: const Color(0xFF171A26),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _textController,
                      onSubmitted: (_) => _sendTextMessage(),
                      decoration: InputDecoration(
                        hintText: 'Type or tap mic to speak...',
                        filled: true,
                        fillColor: const Color(0xFF232738),
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(24),
                          borderSide: BorderSide.none,
                        ),
                        contentPadding: const EdgeInsets.symmetric(
                          horizontal: 18,
                          vertical: 12,
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton(
                    onPressed: _sendTextMessage,
                    icon: const Icon(Icons.send_rounded),
                    style: IconButton.styleFrom(
                      backgroundColor: const Color(0xFF232738),
                      padding: const EdgeInsets.all(12),
                    ),
                  ),
                  const SizedBox(width: 8),
                  GestureDetector(
                    onTap: _toggleRecording,
                    child: CircleAvatar(
                      radius: 25,
                      backgroundColor: _isRecording ? Colors.redAccent : const Color(0xFF6C63FF),
                      child: Icon(
                        _isRecording ? Icons.stop_rounded : Icons.mic_rounded,
                        color: Colors.white,
                        size: 26,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
"""
}


def main():
    for filepath, content in FILES.items():
        directory = os.path.dirname(filepath)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content.strip() + "\n")
        print(f"Created: {filepath}")
    print("\nAll OmniVoice AI project files generated successfully!")


if __name__ == "__main__":
    main()
