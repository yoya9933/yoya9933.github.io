import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';

const source = fs.readFileSync(new URL('../assets/main.js', import.meta.url), 'utf8');
const REVEAL_SELECTOR =
  '.section-heading, .project-card, .skill-groups article, .timeline-item, .contact, .case-section, .metric, .architecture, .v4-reveal';

class FakeClassList {
  constructor(initial = []) {
    this.items = new Set(initial);
  }

  add(...names) {
    names.forEach((name) => this.items.add(name));
  }

  remove(...names) {
    names.forEach((name) => this.items.delete(name));
  }

  contains(name) {
    return this.items.has(name);
  }

  toggle(name, force) {
    if (force === undefined) {
      if (this.items.has(name)) {
        this.items.delete(name);
        return false;
      }
      this.items.add(name);
      return true;
    }
    if (force) {
      this.items.add(name);
      return true;
    }
    this.items.delete(name);
    return false;
  }
}

class FakeElement {
  constructor(tag = 'div', options = {}) {
    this.tagName = tag.toUpperCase();
    this.attributes = {};
    this.listeners = {};
    this.classList = new FakeClassList(options.classes || []);
    this.dataset = options.dataset || {};
    this.textContent = options.text || '';
    this.hash = options.hash || '';
    this.rect = options.rect || { top: 0, bottom: 0, left: 0, right: 0, width: 0, height: 0 };
    this.styleValues = {};
    this.style = {
      transform: '',
      setProperty: (name, value) => {
        this.styleValues[name] = value;
      },
      getPropertyValue: (name) => this.styleValues[name] || '',
    };
    this.queryAll = options.queryAll || null;
    if (options.attrs) {
      Object.entries(options.attrs).forEach(([name, value]) => this.setAttribute(name, value));
    }
  }

  setAttribute(name, value) {
    this.attributes[name] = String(value);
  }

  getAttribute(name) {
    return Object.hasOwn(this.attributes, name) ? this.attributes[name] : null;
  }

  removeAttribute(name) {
    delete this.attributes[name];
  }

  addEventListener(type, handler) {
    (this.listeners[type] ||= []).push(handler);
  }

  dispatch(type, event = {}) {
    return (this.listeners[type] || []).map((handler) => handler(event));
  }

  getBoundingClientRect() {
    return this.rect;
  }

  querySelectorAll(selector) {
    return this.queryAll ? this.queryAll(selector) : [];
  }
}

function createEnvironment(options = {}) {
  const documentListeners = {};
  const windowListeners = {};
  const timers = [];
  const observers = [];

  class FakeIntersectionObserver {
    constructor(callback, config) {
      this.callback = callback;
      this.config = config;
      this.observed = [];
      this.unobserved = [];
      observers.push(this);
    }

    observe(element) {
      this.observed.push(element);
    }

    unobserve(element) {
      this.unobserved.push(element);
    }
  }

  const document = {
    documentElement: {
      lang: options.lang || 'zh-Hant-TW',
      scrollHeight: options.scrollHeight ?? 2000,
    },
    body: new FakeElement('body'),
    querySelector(selector) {
      return options.querySelector?.[selector] ?? null;
    },
    querySelectorAll(selector) {
      return options.querySelectorAll?.[selector] ?? [];
    },
    getElementById(id) {
      return options.ids?.[id] ?? null;
    },
    addEventListener(type, handler) {
      (documentListeners[type] ||= []).push(handler);
    },
  };

  const window = {
    innerWidth: options.innerWidth ?? 1200,
    innerHeight: options.innerHeight ?? 800,
    scrollY: options.scrollY ?? 0,
    matchMedia(query) {
      return {
        matches: options.media?.[query] ?? false,
        addEventListener() {},
        addListener() {},
      };
    },
    addEventListener(type, handler) {
      (windowListeners[type] ||= []).push(handler);
    },
    requestAnimationFrame(callback) {
      callback();
      return 1;
    },
  };
  if (options.IntersectionObserver) {
    window.IntersectionObserver = options.IntersectionObserver;
  } else {
    window.IntersectionObserver = FakeIntersectionObserver;
  }
  if (options.prompt) {
    window.prompt = options.prompt;
  }

  const sandbox = {
    document,
    window,
    navigator: options.navigator || {},
    console,
    IntersectionObserver: window.IntersectionObserver,
    setTimeout(callback) {
      timers.push(callback);
      return timers.length;
    },
    clearTimeout() {},
  };
  vm.runInNewContext(source, sandbox, { filename: 'assets/main.js' });
  return { document, window, documentListeners, windowListeners, timers, observers };
}

test('navigation toggle closes on click, Escape, link click, and desktop resize', () => {
  const toggle = new FakeElement('button');
  const links = [
    new FakeElement('a', { hash: '#projects', text: 'Projects' }),
    new FakeElement('a', { hash: '#contact', text: 'Contact' }),
  ];
  const nav = new FakeElement('nav', { queryAll: () => links });
  const mobileLabel = new FakeElement('span');
  const progressFill = new FakeElement('div');
  const backToTop = new FakeElement('a');
  const siteHeader = new FakeElement('header', { rect: { top: 0, bottom: 40 } });
  const sections = {
    projects: new FakeElement('section', { rect: { top: 10, bottom: 500 } }),
    contact: new FakeElement('section', { rect: { top: 500, bottom: 900 } }),
  };
  const env = createEnvironment({
    querySelector: {
      '.menu-toggle': toggle,
      '#site-nav': nav,
      '.mobile-section-label': mobileLabel,
      '.scroll-progress-fill': progressFill,
      '.back-to-top': backToTop,
      '.site-header': siteHeader,
    },
    ids: sections,
  });

  assert.equal(toggle.getAttribute('aria-expanded'), 'false');
  assert.equal(toggle.getAttribute('aria-label'), '開啟導覽');
  assert.equal(toggle.textContent, '☰');
  assert.equal(nav.classList.contains('is-open'), false);
  assert.equal(links[0].getAttribute('aria-current'), 'location');
  assert.equal(mobileLabel.textContent, '目前：Projects');

  toggle.dispatch('click');
  assert.equal(toggle.getAttribute('aria-expanded'), 'true');
  assert.equal(toggle.getAttribute('aria-label'), '關閉導覽');
  assert.equal(toggle.textContent, '×');
  assert.equal(nav.classList.contains('is-open'), true);

  env.documentListeners.keydown.forEach((handler) => handler({ key: 'Escape' }));
  assert.equal(toggle.getAttribute('aria-expanded'), 'false');
  assert.equal(nav.classList.contains('is-open'), false);

  toggle.dispatch('click');
  links[0].dispatch('click');
  assert.equal(toggle.getAttribute('aria-expanded'), 'false');
  assert.equal(nav.classList.contains('is-open'), false);

  toggle.dispatch('click');
  env.window.innerWidth = 1000;
  env.windowListeners.resize.forEach((handler) => handler());
  assert.equal(toggle.getAttribute('aria-expanded'), 'false');
  assert.equal(nav.classList.contains('is-open'), false);

  env.window.scrollY = 1200;
  env.windowListeners.scroll.forEach((handler) => handler());
  assert.equal(progressFill.style.transform, 'scaleX(1)');
  assert.equal(backToTop.classList.contains('is-visible'), true);
  assert.equal(links[0].getAttribute('aria-current'), null);
  assert.equal(links[1].getAttribute('aria-current'), 'location');
  assert.equal(mobileLabel.textContent, '目前：Contact');
});

test('reading progress and navigation labels use English when the page is English', () => {
  const toggle = new FakeElement('button');
  const link = new FakeElement('a', { hash: '#projects', text: 'Projects' });
  const nav = new FakeElement('nav', { queryAll: () => [link] });
  const mobileLabel = new FakeElement('span');
  const progressFill = new FakeElement('div');
  const backToTop = new FakeElement('a');
  const siteHeader = new FakeElement('header', { rect: { top: 0, bottom: 40 } });
  const projects = new FakeElement('section', { rect: { top: 10, bottom: 500 } });
  const env = createEnvironment({
    lang: 'en',
    querySelector: {
      '.menu-toggle': toggle,
      '#site-nav': nav,
      '.mobile-section-label': mobileLabel,
      '.scroll-progress-fill': progressFill,
      '.back-to-top': backToTop,
      '.site-header': siteHeader,
    },
    ids: { projects },
  });

  assert.equal(toggle.getAttribute('aria-label'), 'Open navigation');
  assert.equal(mobileLabel.textContent, 'Now: Projects');
  toggle.dispatch('click');
  assert.equal(toggle.getAttribute('aria-label'), 'Close navigation');

  env.window.scrollY = 600;
  env.windowListeners.scroll.forEach((handler) => handler());
  assert.equal(backToTop.classList.contains('is-visible'), true);
});

test('reveal animation only observes elements below the fold', () => {
  const aboveFold = new FakeElement('section', { rect: { top: 100, bottom: 400 } });
  const belowFold = new FakeElement('section', { rect: { top: 900, bottom: 1300 } });
  const env = createEnvironment({
    innerHeight: 800,
    querySelectorAll: { [REVEAL_SELECTOR]: [aboveFold, belowFold] },
  });

  assert.equal(env.document.body.classList.contains('reveal-ready'), true);
  assert.equal(aboveFold.classList.contains('reveal'), false);
  assert.equal(belowFold.classList.contains('reveal'), true);
  assert.equal(belowFold.classList.contains('v4-reveal'), true);
  assert.equal(env.observers.length, 1);
  assert.deepEqual(env.observers[0].observed, [belowFold]);
  assert.equal(env.observers[0].config.threshold, 0.12);
  assert.equal(belowFold.style.getPropertyValue('--reveal-delay'), '0ms');

  env.observers[0].callback([{ isIntersecting: false, target: belowFold }]);
  assert.equal(belowFold.classList.contains('is-visible'), false);
  env.observers[0].callback([{ isIntersecting: true, target: belowFold }]);
  assert.equal(belowFold.classList.contains('is-visible'), true);
  assert.deepEqual(env.observers[0].unobserved, [belowFold]);
});

test('reveal animation is skipped when reduced motion is requested', () => {
  const belowFold = new FakeElement('section', { rect: { top: 900, bottom: 1300 } });
  const env = createEnvironment({
    innerHeight: 800,
    media: { '(prefers-reduced-motion: reduce)': true },
    querySelectorAll: { [REVEAL_SELECTOR]: [belowFold] },
  });

  assert.equal(env.document.body.classList.contains('reveal-ready'), false);
  assert.equal(belowFold.classList.contains('reveal'), false);
  assert.equal(env.observers.length, 0);
});

test('copy project link writes URL, restores label, and falls back to prompt', async () => {
  const button = new FakeElement('button', {
    text: '複製作品連結',
    attrs: { 'aria-label': '複製作品連結：Demo' },
    dataset: { copyUrl: 'https://yoya9933.github.io/projects/demo/' },
  });
  const copied = [];
  const env = createEnvironment({
    querySelectorAll: { '.copy-project-link': [button] },
    navigator: {
      clipboard: {
        async writeText(url) {
          copied.push(url);
        },
      },
    },
  });

  await Promise.all(button.dispatch('click'));
  assert.deepEqual(copied, ['https://yoya9933.github.io/projects/demo/']);
  assert.equal(button.textContent, '已複製連結');
  assert.equal(button.getAttribute('aria-label'), '已複製連結');
  assert.equal(env.timers.length, 1);

  env.timers[0]();
  assert.equal(button.textContent, '複製作品連結');
  assert.equal(button.getAttribute('aria-label'), '複製作品連結：Demo');

  const fallbackButton = new FakeElement('button', {
    text: 'Copy project link',
    dataset: { copyUrl: 'https://yoya9933.github.io/en/projects/demo/' },
  });
  const prompts = [];
  createEnvironment({
    lang: 'en',
    querySelectorAll: { '.copy-project-link': [fallbackButton] },
    navigator: {},
    prompt(message, url) {
      prompts.push([message, url]);
    },
  });
  await Promise.all(fallbackButton.dispatch('click'));
  assert.deepEqual(prompts, [
    ['Copy this project link:', 'https://yoya9933.github.io/en/projects/demo/'],
  ]);
});

test('pointer glow only binds for fine pointers and tracks coordinates', () => {
  const card = new FakeElement('article', {
    rect: { top: 10, bottom: 210, left: 20, right: 320, width: 300, height: 200 },
  });
  createEnvironment({
    media: {
      '(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)': true,
    },
    querySelectorAll: { '.project-card': [card] },
  });

  assert.equal(card.classList.contains('pointer-glow'), true);
  card.dispatch('pointermove', { clientX: 120, clientY: 60 });
  assert.equal(card.style.getPropertyValue('--pointer-x'), '100px');
  assert.equal(card.style.getPropertyValue('--pointer-y'), '50px');
});
