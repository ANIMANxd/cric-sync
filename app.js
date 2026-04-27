/* ===================================================================
   CricBot — Frontend Logic
   =================================================================== */

(function () {
  "use strict";

  // ------------------------------------------------------------------
  // DOM refs
  // ------------------------------------------------------------------
  const chatMessages = document.getElementById("chat-messages");
  const chatInput = document.getElementById("chat-input");
  const sendBtn = document.getElementById("send-btn");
  const voiceBtn = document.getElementById("voice-btn");
  const voiceIndicator = document.getElementById("voice-indicator");
  const chatToggle = document.getElementById("chat-toggle");
  const chatWidget = document.getElementById("chat-widget");

  // ------------------------------------------------------------------
  // State
  // ------------------------------------------------------------------
  const API_BASE = "http://localhost:8000"; // <-- change to your Render/ngrok URL for production
  let isListening = false;
  let recognition = null;
  let synth = window.speechSynthesis;
  
  // NEW: State array to hold conversation history
  let chatHistory = [];

  // ------------------------------------------------------------------
  // Speech Recognition (webkit / standard)
  // ------------------------------------------------------------------
  const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

  if (SpeechRecognition) {
    recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = "en-US";
  }

  // ------------------------------------------------------------------
  // Append a message bubble to the DOM
  // ------------------------------------------------------------------
  function addMessage(text, role) {
    const div = document.createElement("div");
    div.className = `message ${role}`;

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = text;

    div.appendChild(bubble);
    chatMessages.appendChild(div);
    scrollToBottom();
    return div;
  }

  // ------------------------------------------------------------------
  // Show / hide typing indicator
  // ------------------------------------------------------------------
  let typingDiv = null;

  function showTyping() {
    typingDiv = document.createElement("div");
    typingDiv.className = "message bot typing";

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.innerHTML = "<span></span><span></span><span></span>";

    typingDiv.appendChild(bubble);
    chatMessages.appendChild(typingDiv);
    scrollToBottom();
  }

  function hideTyping() {
    if (typingDiv) {
      typingDiv.remove();
      typingDiv = null;
    }
  }

  // ------------------------------------------------------------------
  // Scroll to bottom
  // ------------------------------------------------------------------
  function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  // ------------------------------------------------------------------
  // Text-to-Speech (speak bot reply)
  // ------------------------------------------------------------------
  function speak(text) {
    if (!synth) return;
    // Cancel any ongoing utterance
    synth.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 0.95;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;

    // Pick a decent English voice if available
    const voices = synth.getVoices();
    const preferred = voices.find(
      (v) => v.lang.startsWith("en") && v.name.includes("Google")
    );
    if (preferred) utterance.voice = preferred;

    synth.speak(utterance);
  }

  // ------------------------------------------------------------------
  // Send message to backend
  // ------------------------------------------------------------------
  async function sendMessage(text) {
    if (!text.trim()) return;

    addMessage(text, "user");
    chatInput.value = "";
    sendBtn.disabled = true;
    showTyping();

    try {
      // UPDATED: Send the text AND the history array
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ 
            message: text,
            history: chatHistory
        }),
      });

      if (!res.ok) {
        const errBody = await res.text();
        throw new Error(`HTTP ${res.status}: ${errBody}`);
      }

      const data = await res.json();
      hideTyping();
      addMessage(data.reply, "bot");

      // Text-to-Speech — read the reply aloud
      speak(data.reply);

      // NEW: Save this interaction to history so the bot remembers it next time
      chatHistory.push({ role: "user", content: text });
      chatHistory.push({ role: "assistant", content: data.reply });

      // Keep history from getting too large (keep last 6 messages / 3 interactions)
      if (chatHistory.length > 6) {
          chatHistory = chatHistory.slice(chatHistory.length - 6);
      }

    } catch (err) {
      hideTyping();
      addMessage(`⚠️ Error: ${err.message}`, "bot");
      console.error(err);
    } finally {
      sendBtn.disabled = false;
      chatInput.focus();
    }
  }

  // ------------------------------------------------------------------
  // Event listeners (text)
  // ------------------------------------------------------------------
  sendBtn.addEventListener("click", () => sendMessage(chatInput.value));

  chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage(chatInput.value);
    }
  });

  // ------------------------------------------------------------------
  // Event listeners (voice)
  // ------------------------------------------------------------------
  voiceBtn.addEventListener("click", toggleVoice);

  function toggleVoice() {
    if (!recognition) {
      addMessage("⚠️ Speech recognition is not supported in this browser.", "bot");
      return;
    }

    if (isListening) {
      recognition.stop();
      return;
    }

    recognition.start();
  }

  if (recognition) {
    recognition.onstart = () => {
      isListening = true;
      voiceBtn.classList.add("listening");
      voiceIndicator.classList.remove("hidden");
      voiceIndicator.textContent = "🎙️ Listening...";
    };

    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      chatInput.value = transcript;
      // Auto-send after voice input
      sendMessage(transcript);
    };

    recognition.onerror = (event) => {
      console.warn("Speech recognition error:", event.error);
      addMessage(`⚠️ Voice input error: ${event.error}`, "bot");
      stopListening();
    };

    recognition.onend = () => {
      stopListening();
    };
  }

  function stopListening() {
    isListening = false;
    voiceBtn.classList.remove("listening");
    voiceIndicator.classList.add("hidden");
  }

  // ------------------------------------------------------------------
  // Toggle chat minimize / expand
  // ------------------------------------------------------------------
  let minimized = false;

  chatToggle.addEventListener("click", () => {
    minimized = !minimized;
    const messagesArea = chatMessages;
    const inputArea = document.getElementById("chat-input-area");

    if (minimized) {
      messagesArea.style.display = "none";
      inputArea.style.display = "none";
      chatToggle.textContent = "+";
    } else {
      messagesArea.style.display = "flex";
      inputArea.style.display = "flex";
      chatToggle.textContent = "−";
    }
  });

  // ------------------------------------------------------------------
  // Pre-load voices (some browsers load them async)
  // ------------------------------------------------------------------
  if (synth) {
    if (synth.getVoices().length) {
      // already available
    } else {
      synth.onvoiceschanged = () => {}; // trigger load
    }
  }
})();