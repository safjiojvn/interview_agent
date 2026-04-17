import { useState } from 'react'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import { SplashScreen } from './components/SplashScreen'
import App from './App.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    {true ? <AppWithSplash /> : <App />}
  </StrictMode>,
)

function AppWithSplash() {
  const [showApp, setShowApp] = useState(false)
  return showApp ? <App /> : <SplashScreen onComplete={() => setShowApp(true)} />
}
