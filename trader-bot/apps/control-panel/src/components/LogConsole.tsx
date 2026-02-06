import React, { useEffect, useState } from 'react'
import { botAPI } from '../services/botAPI'
import './LogConsole.css'

interface LogConsoleProps {
  sessionId?: string
}

const LogConsole: React.FC<LogConsoleProps> = ({ sessionId }) => {
  const [logs, setLogs] = useState<string[]>([])
  const [error, setError] = useState<string | null>(null)
  const [autoScroll, setAutoScroll] = useState(true)

  useEffect(() => {
    if (!sessionId) return

    const fetchLogs = async () => {
      try {
        const data = await botAPI.getLogsTail(50)
        setLogs(data.lines)
        setError(null)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Erro ao buscar logs')
      }
    }

    fetchLogs()

    // Poll a cada 2 segundos
    const interval = setInterval(fetchLogs, 2000)
    return () => clearInterval(interval)
  }, [sessionId])

  useEffect(() => {
    if (autoScroll) {
      const logsDiv = document.getElementById('logs-content')
      if (logsDiv) {
        logsDiv.scrollTop = logsDiv.scrollHeight
      }
    }
  }, [logs, autoScroll])

  const parseLine = (line: string) => {
    try {
      return JSON.parse(line)
    } catch {
      return { message: line }
    }
  }

  const getLevelColor = (level?: string) => {
    const colors: { [key: string]: string } = {
      'DEBUG': '#6c757d',
      'INFO': '#0d6efd',
      'WARNING': '#ffc107',
      'ERROR': '#dc3545',
      'CRITICAL': '#cc0000'
    }
    return colors[level || 'INFO'] || '#0d6efd'
  }

  return (
    <div className="log-console">
      <div className="log-header">
        <h3>📋 Console de Logs</h3>
        <div className="log-controls">
          <label>
            <input
              type="checkbox"
              checked={autoScroll}
              onChange={(e) => setAutoScroll(e.target.checked)}
            />
            Auto-scroll
          </label>
          <button
            className="btn-clear"
            onClick={() => setLogs([])}
          >
            Limpar
          </button>
        </div>
      </div>

      {error && <div className="alert-error">{error}</div>}

      <div id="logs-content" className="log-content">
        {logs.length === 0 ? (
          <div className="log-empty">Nenhum log ainda...</div>
        ) : (
          logs.map((line, idx) => {
            const parsed = parseLine(line)
            return (
              <div key={idx} className="log-entry">
                <span
                  className="log-level"
                  style={{ color: getLevelColor(parsed.level) }}
                >
                  [{parsed.level || 'INFO'}]
                </span>
                <span className="log-timestamp">
                  {parsed.timestamp ? new Date(parsed.timestamp).toLocaleTimeString() : ''}
                </span>
                <span className="log-message">{parsed.message || line}</span>
              </div>
            )
          })
        )}
      </div>
    </div>
  )
}

export default LogConsole
