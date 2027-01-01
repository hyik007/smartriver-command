import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { KeyGenAdminPwa } from './components/KeyGenAdminPwa.tsx';
import './index.css';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <KeyGenAdminPwa />
  </StrictMode>
);

if ('serviceWorker' in navigator && window.isSecureContext) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {});
  });
}
