// Bhejo quick-capture: browser voice input (Web Speech API) + photo helper.
// Voice runs client-side and free in Chrome/Edge; the transcript drops into the
// textarea, then the server extracts the structured order.
(function () {
  const micBtn = document.getElementById('micBtn');
  const micLabel = document.getElementById('micLabel');
  const micHint = document.getElementById('micHint');
  const waText = document.getElementById('waText');

  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;

  if (micBtn) {
    if (!SR) {
      micBtn.disabled = true;
      micBtn.classList.add('unsupported');
      if (micHint) micHint.textContent =
        'Voice needs Chrome or Edge. You can still paste or (with AI on) snap a photo.';
    } else {
      let rec = null, listening = false, base = '';

      micBtn.addEventListener('click', function () {
        if (listening) { rec && rec.stop(); return; }
        rec = new SR();
        rec.lang = 'en-IN';          // Indian English; handles most Hinglish
        rec.interimResults = true;
        rec.continuous = true;
        base = waText.value ? waText.value.trim() + ' ' : '';

        rec.onstart = function () {
          listening = true;
          micBtn.classList.add('listening');
          micLabel.textContent = 'Listening… tap to stop';
          if (micHint) micHint.textContent = 'Speak the order naturally — name, number, items, COD, address.';
        };
        rec.onresult = function (e) {
          let txt = '';
          for (let i = 0; i < e.results.length; i++) txt += e.results[i][0].transcript;
          waText.value = base + txt;
        };
        rec.onerror = function (e) {
          if (micHint) micHint.textContent = 'Mic error: ' + e.error + '. Check mic permission, or paste instead.';
        };
        rec.onend = function () {
          listening = false;
          micBtn.classList.remove('listening');
          micLabel.textContent = 'Speak';
        };
        rec.start();
      });
    }
  }

  // Photo: show the chosen filename and auto-submit for a one-tap demo.
  const photoInput = document.getElementById('photoInput');
  const photoName = document.getElementById('photoName');
  const form = document.getElementById('captureForm');
  if (photoInput) {
    photoInput.addEventListener('change', function () {
      if (photoInput.files && photoInput.files.length) {
        if (photoName) photoName.textContent = photoInput.files[0].name + ' — reading…';
        form && form.submit();
      }
    });
  }
})();
