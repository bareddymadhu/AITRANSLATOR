const state = {
  languages: [],
  history: [],
  favorites: [],
  preferences: {
    theme: 'light',
    sourceLanguage: 'auto',
    targetLanguage: 'es',
    autoTranslate: true,
    voiceRate: 1,
  },
  translateTimer: null,
  speechRecognition: null,
  synthesis: window.speechSynthesis,
};

const elements = {};

function cacheElements() {
  elements.themeToggle = document.getElementById('themeToggle');
  elements.swapLanguages = document.getElementById('swapLanguages');
  elements.clearText = document.getElementById('clearText');
  elements.clearHistory = document.getElementById('clearHistory');
  elements.copyTranslation = document.getElementById('copyTranslation');
  elements.downloadTranslation = document.getElementById('downloadTranslation');
  elements.favoriteTranslation = document.getElementById('favoriteTranslation');
  elements.savePreferences = document.getElementById('savePreferences');
  elements.startVoiceInput = document.getElementById('startVoiceInput');
  elements.playSource = document.getElementById('playSource');
  elements.playTranslation = document.getElementById('playTranslation');
  elements.sourceText = document.getElementById('sourceText');
  elements.translatedText = document.getElementById('translatedText');
  elements.sourceLanguage = document.getElementById('sourceLanguage');
  elements.targetLanguage = document.getElementById('targetLanguage');
  elements.sourceSearch = document.getElementById('sourceSearch');
  elements.targetSearch = document.getElementById('targetSearch');
  elements.charCount = document.getElementById('charCount');
  elements.wordCount = document.getElementById('wordCount');
  elements.translatedChars = document.getElementById('translatedChars');
  elements.translatedWords = document.getElementById('translatedWords');
  elements.statusTitle = document.getElementById('statusTitle');
  elements.statusMessage = document.getElementById('statusMessage');
  elements.detectedLanguage = document.getElementById('detectedLanguage');
  elements.confidenceValue = document.getElementById('confidenceValue');
  elements.loadingWrap = document.getElementById('loadingWrap');
  elements.toast = document.getElementById('toast');
  elements.historyList = document.getElementById('historyList');
  elements.favoritesList = document.getElementById('favoritesList');
}

function showToast(message) {
  elements.toast.textContent = message;
  elements.toast.classList.add('is-visible');
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => elements.toast.classList.remove('is-visible'), 2400);
}

function setLoading(isLoading) {
  elements.loadingWrap.classList.toggle('is-visible', isLoading);
  elements.statusTitle.textContent = isLoading ? 'Translating' : 'Ready';
}

function countWords(value) {
  const words = value.trim().match(/\S+/g);
  return words ? words.length : 0;
}

function updateCounters() {
  const sourceValue = elements.sourceText.value;
  const targetValue = elements.translatedText.value;
  elements.charCount.textContent = `${sourceValue.length} / 5000`;
  elements.wordCount.textContent = `${countWords(sourceValue)} words`;
  elements.translatedChars.textContent = `${targetValue.length} chars`;
  elements.translatedWords.textContent = `${countWords(targetValue)} words`;
}

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  elements.themeToggle.textContent = theme === 'dark' ? '☀️' : '🌙';
  state.preferences.theme = theme;
}

function languageLabel(code) {
  const lang = state.languages.find((item) => item.code === code);
  return lang ? lang.name : code;
}

function populateLanguageDropdowns() {
  const buildOptions = (searchValue = '') => {
    const lowered = searchValue.trim().toLowerCase();
    return state.languages.filter((item) => !lowered || item.name.toLowerCase().includes(lowered) || item.code.toLowerCase().includes(lowered));
  };

  const renderSelect = (selectElement, selectedCode, searchValue = '') => {
    selectElement.innerHTML = buildOptions(searchValue)
      .map((item) => `<option value="${item.code}" ${item.code === selectedCode ? 'selected' : ''}>${item.name}</option>`)
      .join('');
  };

  renderSelect(elements.sourceLanguage, state.preferences.sourceLanguage, elements.sourceSearch.value);
  renderSelect(elements.targetLanguage, state.preferences.targetLanguage, elements.targetSearch.value);
}

function renderTranslationItem(item, container, type) {
  const card = document.createElement('article');
  card.className = 'list-item';
  card.innerHTML = `
    <strong>${languageLabel(item.source_language)} → ${languageLabel(item.target_language)}</strong>
    <div>${escapeHtml(item.source_text)}</div>
    <small>${escapeHtml(item.translated_text)}</small>
    <div class="list-actions">
      <button class="tool-button" type="button">Use</button>
      ${type === 'history' ? '<button class="tool-button" type="button">Save</button>' : '<button class="tool-button" type="button">Remove</button>'}
    </div>
  `;

  const [useButton, actionButton] = card.querySelectorAll('button');
  useButton.addEventListener('click', () => {
    elements.sourceText.value = item.source_text;
    elements.sourceLanguage.value = item.source_language;
    elements.targetLanguage.value = item.target_language;
    elements.translatedText.value = item.translated_text;
    updateCounters();
    showToast('Loaded translation');
  });

  actionButton.addEventListener('click', async () => {
    if (type === 'history') {
      await saveFavorite(item);
    } else {
      await removeFavorite(item.id);
    }
  });

  container.appendChild(card);
}

function escapeHtml(value) {
  return value.replace(/[&<>"]+/g, (character) => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
  }[character] || character));
}

function renderLists() {
  elements.historyList.innerHTML = '';
  elements.favoritesList.innerHTML = '';

  if (!state.history.length) {
    elements.historyList.innerHTML = '<p class="list-item">No recent translations yet.</p>';
  } else {
    state.history.forEach((item) => renderTranslationItem(item, elements.historyList, 'history'));
  }

  if (!state.favorites.length) {
    elements.favoritesList.innerHTML = '<p class="list-item">No favorites saved.</p>';
  } else {
    state.favorites.forEach((item) => renderTranslationItem(item, elements.favoritesList, 'favorite'));
  }
}

async function fetchJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });

  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.error || 'Request failed');
  }
  return payload;
}

async function translateNow() {
  const text = elements.sourceText.value.trim();
  if (!text) {
    elements.translatedText.value = '';
    elements.confidenceValue.textContent = '--';
    elements.detectedLanguage.textContent = 'Auto Detect';
    updateCounters();
    return;
  }

  setLoading(true);
  elements.statusMessage.textContent = 'Contacting translation service...';

  try {
    const payload = await fetchJson('/api/translate', {
      method: 'POST',
      body: JSON.stringify({
        text,
        source_language: elements.sourceLanguage.value,
        target_language: elements.targetLanguage.value,
      }),
    });

    elements.translatedText.value = payload.translated_text || '';
    elements.detectedLanguage.textContent = payload.source_language === 'auto'
      ? `${languageLabel(payload.detected_source_language || 'auto')} detected`
      : languageLabel(payload.source_language);

    if (typeof payload.confidence === 'number') {
      elements.confidenceValue.textContent = `${Math.round(payload.confidence * 100)}%`;
    } else {
      elements.confidenceValue.textContent = 'N/A';
    }

    elements.statusMessage.textContent = 'Translation updated successfully.';
    await refreshLists();
    showToast('Translated successfully');
  } catch (error) {
    elements.statusMessage.textContent = error.message;
    showToast(error.message);
  } finally {
    setLoading(false);
    updateCounters();
  }
}

function scheduleTranslation() {
  if (!state.preferences.autoTranslate) return;
  clearTimeout(state.translateTimer);
  state.translateTimer = setTimeout(translateNow, 450);
}

function stopSpeech() {
  if (state.synthesis.speaking) {
    state.synthesis.cancel();
  }
}

function speakText(text, lang) {
  if (!text.trim()) {
    showToast('No text available to speak');
    return;
  }

  stopSpeech();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = lang || 'en-US';
  utterance.rate = Number(state.preferences.voiceRate) || 1;
  state.synthesis.speak(utterance);
}

function startVoiceRecognition() {
  const recognition = getSpeechRecognition();
  if (!recognition) {
    showToast('Speech recognition is not supported in this browser');
    return;
  }

  recognition.start();
}

function getSpeechRecognition() {
  if (state.speechRecognition) return state.speechRecognition;
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) return null;

  state.speechRecognition = new Recognition();
  state.speechRecognition.continuous = false;
  state.speechRecognition.interimResults = true;
  state.speechRecognition.lang = 'en-US';

  state.speechRecognition.onresult = (event) => {
    const transcript = Array.from(event.results)
      .map((result) => result[0].transcript)
      .join('');
    elements.sourceText.value = transcript;
    updateCounters();
    scheduleTranslation();
  };

  state.speechRecognition.onerror = () => showToast('Voice input could not be started');
  return state.speechRecognition;
}

async function saveFavorite(item) {
  try {
    await fetchJson('/api/favorites', {
      method: 'POST',
      body: JSON.stringify(item),
    });
    showToast('Saved to favorites');
    await refreshLists();
  } catch (error) {
    showToast(error.message);
  }
}

async function removeFavorite(id) {
  try {
    await fetchJson(`/api/favorites/${id}`, { method: 'DELETE' });
    showToast('Favorite removed');
    await refreshLists();
  } catch (error) {
    showToast(error.message);
  }
}

async function refreshLists() {
  const [historyPayload, favoritesPayload] = await Promise.all([
    fetchJson('/api/history?limit=12'),
    fetchJson('/api/favorites'),
  ]);
  state.history = historyPayload.history || [];
  state.favorites = favoritesPayload.favorites || [];
  renderLists();
}

async function loadPreferences() {
  const preferences = await fetchJson('/api/preferences');
  state.preferences = { ...state.preferences, ...preferences };
  applyTheme(state.preferences.theme || 'light');
}

async function savePreferences() {
  state.preferences.sourceLanguage = elements.sourceLanguage.value;
  state.preferences.targetLanguage = elements.targetLanguage.value;
  await fetchJson('/api/preferences', {
    method: 'POST',
    body: JSON.stringify(state.preferences),
  });
  showToast('Preferences saved');
}

function swapLanguages() {
  const source = elements.sourceLanguage.value;
  const target = elements.targetLanguage.value;
  if (source === 'auto') {
    elements.sourceLanguage.value = target;
    elements.targetLanguage.value = source;
  } else {
    elements.sourceLanguage.value = target;
    elements.targetLanguage.value = source;
  }

  const sourceValue = elements.sourceText.value;
  const translatedValue = elements.translatedText.value;
  elements.sourceText.value = translatedValue;
  elements.translatedText.value = sourceValue;
  updateCounters();
  scheduleTranslation();
}

function clearAll() {
  elements.sourceText.value = '';
  elements.translatedText.value = '';
  elements.confidenceValue.textContent = '--';
  elements.detectedLanguage.textContent = 'Auto Detect';
  updateCounters();
  showToast('Text cleared');
}

async function clearHistory() {
  const confirmed = window.confirm('Clear all saved translation history?');
  if (!confirmed) return;

  try {
    const payload = await fetchJson('/api/history', { method: 'DELETE' });
    await refreshLists();
    showToast(`${payload.deleted || 0} translation(s) cleared`);
  } catch (error) {
    showToast(error.message);
  }
}

function copyTranslation() {
  const value = elements.translatedText.value.trim();
  if (!value) {
    showToast('Nothing to copy');
    return;
  }

  navigator.clipboard.writeText(value)
    .then(() => showToast('Translation copied'))
    .catch(() => showToast('Clipboard access denied'));
}

function downloadTranslation() {
  const content = [
    `Source: ${languageLabel(elements.sourceLanguage.value)}`,
    `Target: ${languageLabel(elements.targetLanguage.value)}`,
    '',
    'Original:',
    elements.sourceText.value,
    '',
    'Translation:',
    elements.translatedText.value,
  ].join('\n');

  const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = 'translation.txt';
  anchor.click();
  URL.revokeObjectURL(url);
  showToast('Translation downloaded');
}

function installListeners() {
  elements.themeToggle.addEventListener('click', () => {
    const nextTheme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    applyTheme(nextTheme);
    fetchJson('/api/preferences', {
      method: 'POST',
      body: JSON.stringify({ ...state.preferences, theme: nextTheme }),
    }).catch(() => undefined);
  });

  elements.swapLanguages.addEventListener('click', swapLanguages);
  elements.clearText.addEventListener('click', clearAll);
  elements.clearHistory.addEventListener('click', clearHistory);
  elements.copyTranslation.addEventListener('click', copyTranslation);
  elements.downloadTranslation.addEventListener('click', downloadTranslation);
  elements.favoriteTranslation.addEventListener('click', async () => {
    const item = {
      source_language: elements.sourceLanguage.value,
      target_language: elements.targetLanguage.value,
      source_text: elements.sourceText.value.trim(),
      translated_text: elements.translatedText.value.trim(),
      history_id: null,
    };

    if (!item.source_text || !item.translated_text) {
      showToast('Translate text before saving a favorite');
      return;
    }

    await saveFavorite(item);
  });
  elements.savePreferences.addEventListener('click', savePreferences);
  elements.startVoiceInput.addEventListener('click', startVoiceRecognition);
  elements.playSource.addEventListener('click', () => speakText(elements.sourceText.value, 'en-US'));
  elements.playTranslation.addEventListener('click', () => speakText(elements.translatedText.value, elements.targetLanguage.value));

  elements.sourceText.addEventListener('input', () => {
    updateCounters();
    scheduleTranslation();
  });

  elements.sourceLanguage.addEventListener('change', () => {
    state.preferences.sourceLanguage = elements.sourceLanguage.value;
    scheduleTranslation();
  });

  elements.targetLanguage.addEventListener('change', () => {
    state.preferences.targetLanguage = elements.targetLanguage.value;
    scheduleTranslation();
  });

  elements.sourceSearch.addEventListener('input', () => populateLanguageDropdowns());
  elements.targetSearch.addEventListener('input', () => populateLanguageDropdowns());

  document.addEventListener('keydown', (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'enter') {
      translateNow();
    }
    if ((event.ctrlKey || event.metaKey) && event.shiftKey && event.key.toLowerCase() === 'c') {
      copyTranslation();
    }
    if (event.ctrlKey && event.key.toLowerCase() === 'l') {
      event.preventDefault();
      clearAll();
    }
  });
}

async function bootstrap() {
  cacheElements();
  const [languagesPayload] = await Promise.all([
    fetchJson('/api/languages'),
    loadPreferences(),
  ]);

  state.languages = languagesPayload.languages || [];
  populateLanguageDropdowns();
  elements.sourceLanguage.value = state.preferences.sourceLanguage;
  elements.targetLanguage.value = state.preferences.targetLanguage;
  updateCounters();
  installListeners();
  await refreshLists();
  showToast('Translator ready');
}

bootstrap().catch((error) => {
  console.error(error);
  showToast('Failed to load translator');
});
