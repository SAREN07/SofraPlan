import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';

// Self-hosted variable fonts (Latin + Latin Extended, so Turkish characters render correctly)
import '@fontsource-variable/brygada-1918';
import '@fontsource-variable/brygada-1918/wght-italic.css';
import '@fontsource-variable/commissioner';

import App from './App';
import './index.css';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
