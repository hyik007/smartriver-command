import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.tsx';
import { ActivationGate } from './components/ActivationGate.tsx';
import './index.css';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ActivationGate>
      <App />
    </ActivationGate>
  </StrictMode>
);

if ('serviceWorker' in navigator && window.isSecureContext) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {});
  });
}

// Lock viewport zoom (double-tap, pinch, iOS Safari gestures) outside interactive GIS maps
if (typeof document !== 'undefined') {
  const inMap = (e: Event) => Boolean((e.target as Element | null)?.closest?.('.leaflet-container'));
  const blockZoom = (e: Event) => {
    if (!inMap(e)) e.preventDefault();
  };
  document.addEventListener('dblclick', blockZoom, { passive: false });
  document.addEventListener('gesturestart', blockZoom, { passive: false });
  document.addEventListener('gesturechange', blockZoom, { passive: false });
  document.addEventListener('gestureend', blockZoom, { passive: false });
  document.addEventListener(
    'touchmove',
    (e: TouchEvent) => {
      if (e.touches.length > 1 && !inMap(e)) e.preventDefault();
    },
    { passive: false }
  );
  document.addEventListener(
    'wheel',
    (e: WheelEvent) => {
      if (e.ctrlKey && !inMap(e)) e.preventDefault();
    },
    { passive: false }
  );
}
