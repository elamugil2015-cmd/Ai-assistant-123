import 'dart:convert';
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
      text: 'வணக்கம்! नमस्ते! നമസ്കാരം! నమస్కారం! ನಮಸ್ಕಾರ! ନମସ୍କାର! Hello!

Speak or type in Tamil, Hindi, Malayalam, Telugu, Kannada, Odia, English, or any language in the world.',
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
