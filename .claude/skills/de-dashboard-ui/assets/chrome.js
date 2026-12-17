/* Shared dashboard chrome: language, theme, signed-in user, logout. */
const DEChrome = (() => {
  const LABELS = {
    light: { en: 'Light', ru: 'Светлая' },
    dark: { en: 'Dark', ru: 'Тёмная' },
    logout: { en: 'Log out', ru: 'Выйти' },
  };
  let languages = ['en'];
  let language = 'en';
  let theme = 'dark';
  let callbacks = {};
  const langButtons = {};
  const themeButtons = {};
  let logoutLink = null;

  const read = key => { try { return localStorage.getItem(key); } catch { return null; } };
  const save = (key, value) => { try { localStorage.setItem(key, value); } catch { /* private mode */ } };
  const t = texts => texts[language] ?? texts[languages[0]] ?? Object.values(texts)[0] ?? '';

  function paint() {
    document.documentElement.lang = language;
    document.documentElement.setAttribute('data-theme', theme);
    document.querySelectorAll(`[data-${language}]`).forEach(el => {
      el.textContent = el.getAttribute(`data-${language}`);
    });
    for (const [code, b] of Object.entries(langButtons)) b.setAttribute('aria-pressed', code === language);
    for (const [name, b] of Object.entries(themeButtons)) {
      b.setAttribute('aria-pressed', name === theme);
      b.textContent = t(LABELS[name]);
    }
    if (logoutLink) logoutLink.textContent = t(LABELS.logout);
  }

  function setLanguage(code) {
    language = code; save('de_lang', code); paint(); callbacks.onLanguage?.(code);
  }
  function setTheme(name) {
    theme = name; save('de_theme', name); paint(); callbacks.onTheme?.(name);
  }

  function button(text, onClick) {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'ui-btn'; b.textContent = text;
    b.addEventListener('click', onClick);
    return b;
  }
  function separator() {
    const s = document.createElement('span'); s.className = 'ui-sep'; return s;
  }

  async function loadIdentity(userEl) {
    try {
      const response = await fetch('/api/me');
      if (!response.ok) return;
      const me = await response.json();
      if (me.email) { userEl.textContent = me.email; userEl.title = me.email; userEl.hidden = false; }
      if (me.logout_url) { logoutLink.href = me.logout_url; logoutLink.hidden = false; }
    } catch { /* the page works without the user chip */ }
  }

  function init(options = {}) {
    languages = options.languages?.length ? options.languages : ['en'];
    callbacks = options;
    const savedLanguage = read('de_lang');
    language = languages.includes(savedLanguage) ? savedLanguage : languages[0];
    theme = ['light', 'dark'].includes(read('de_theme')) ? read('de_theme') : 'dark';

    const root = document.getElementById('de-chrome');
    const user = document.createElement('span');
    user.className = 'ui-user'; user.hidden = true;
    root.append(user);
    if (languages.length > 1) {
      for (const code of languages) {
        langButtons[code] = button(code.toUpperCase(), () => setLanguage(code));
        root.append(langButtons[code]);
      }
      root.append(separator());
    }
    for (const name of ['light', 'dark']) {
      themeButtons[name] = button(name, () => setTheme(name));
      root.append(themeButtons[name]);
    }
    logoutLink = document.createElement('a');
    logoutLink.className = 'ui-btn'; logoutLink.hidden = true;
    root.append(logoutLink);

    paint();
    callbacks.onLanguage?.(language);
    loadIdentity(user);
  }

  return { init, t, get language() { return language; }, get theme() { return theme; } };
})();
