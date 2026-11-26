import '@testing-library/jest-dom';

// Polyfill window.matchMedia for jsdom
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: (query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: () => {},
    removeListener: () => {},
    addEventListener: () => {},
    removeEventListener: () => {},
    dispatchEvent: () => false,
  }),
});

// Polyfill ResizeObserver
globalThis.ResizeObserver = class ResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
};

// Suppress noisy React / React-Router warnings in test output
const _originalError = console.error.bind(console);
const _originalWarn = console.warn.bind(console);

const SUPPRESS_PATTERNS = [
  'act(...)',
  'wrap-tests-with-act',
  'React Router Future Flag Warning',
  'v7_startTransition',
  'v7_relativeSplatPath',
];

console.error = (...args: unknown[]) => {
  const msg = typeof args[0] === 'string' ? args[0] : '';
  if (SUPPRESS_PATTERNS.some((p) => msg.includes(p))) return;
  _originalError(...args);
};

console.warn = (...args: unknown[]) => {
  const msg = typeof args[0] === 'string' ? args[0] : '';
  if (SUPPRESS_PATTERNS.some((p) => msg.includes(p))) return;
  _originalWarn(...args);
};
