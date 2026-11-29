# OmniVoice AI — Multilingual Voice & Chat Assistant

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
