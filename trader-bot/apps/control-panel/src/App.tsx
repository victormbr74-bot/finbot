import React, { useEffect, useState } from 'react'
import { botAPI } from './services/botAPI'
import SessionForm from './components/SessionForm'
import SessionStatus from './components/SessionStatus'
import LogConsole from './components/LogConsole'
import './App.css'

function App() {
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [isRunning, setIsRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Verifica status inicial da sessão
  useEffect(() => {
    const checkStatus = async () => {
      try {
        const status = await botAPI.getSessionStatus()
        if (status.status === 'RUNNING' && status.session_id) {
          setSessionId(status.session_id)
          setIsRunning(true)
        } else {
          setIsRunning(false)
        }
      } catch (err) {
        // Erro ao conectar, ignora na inicialização
      }
    }

    checkStatus()

    // Poll a cada 5 segundos
    const interval = setInterval(checkStatus, 5000)
    return () => clearInterval(interval)
  }, [])

  const handleSessionStarted = (id: string) => {
    setSessionId(id)
    setIsRunning(true)
    setError(null)
  }

  const handleStopSession = async () => {
    try {
      await botAPI.stopSession()
      setSessionId(null)
      setIsRunning(false)
      setError(null)
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Erro ao parar sessão'
      setError(errorMsg)
    }
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>💼 Painel de Controle - Trader Bot</h1>
        <p className="subtitle">Bot de Trading Semi-Automático</p>
      </header>

      <main className="app-main">
        {error && (
          <div className="app-alert alert-error">
            <strong>Erro:</strong> {error}
            <button onClick={() => setError(null)}>✕</button>
          </div>
        )}

        <div className="container-flex">
          <div className="panel-left">
            <SessionForm
              onSessionStarted={handleSessionStarted}
              isRunning={isRunning}
            />

            {isRunning && (
              <div className="controls">
                <button
                  className="btn-stop"
                  onClick={handleStopSession}
                >
                  🛑 PARAR SESSÃO (Kill Switch)
                </button>
              </div>
            )}
          </div>

          <div className="panel-right">
            {isRunning && sessionId && (
              <>
                <SessionStatus sessionId={sessionId} />
                <LogConsole sessionId={sessionId} />
              </>
            )}

            {!isRunning && (
              <div className="welcome-message">
                <h2>👋 Bem-vindo!</h2>
                <p>Configure e inicie uma nova sessão de trading à esquerda.</p>
                <p>Recomendações:</p>
                <ul>
                  <li>✅ Comece sempre em <strong>PAPER mode</strong> para testes</li>
                  <li>✅ Valide a estratégia antes de usar LIVE</li>
                  <li>✅ Defina limites de risco apropriados</li>
                  <li>⚠️ Nunca deixe rodar sem monitoramento</li>
                  <li>⚠️ Sempre pronto para usar o kill switch</li>
                </ul>
              </div>
            )}
          </div>
        </div>
      </main>

      <footer className="app-footer">
        <p>Trader Bot v0.1.0 | ⚠️ Trading com risco real. Use com cautela.</p>
      </footer>
    </div>
  )
}

export default App
