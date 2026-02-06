import React, { useEffect, useState } from 'react'
import { botAPI } from '../services/botAPI'
import './SessionStatus.css'

interface SessionStatusProps {
  sessionId?: string
}

const SessionStatus: React.FC<SessionStatusProps> = ({ sessionId }) => {
  const [status, setStatus] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!sessionId) return

    const fetchStatus = async () => {
      try {
        const data = await botAPI.getSessionStatus()
        setStatus(data)
        setError(null)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Erro ao buscar status')
      } finally {
        setLoading(false)
      }
    }

    fetchStatus()

    // Poll a cada 3 segundos
    const interval = setInterval(fetchStatus, 3000)
    return () => clearInterval(interval)
  }, [sessionId])

  if (loading) {
    return <div className="status-container">⏳ Carregando status...</div>
  }

  if (error) {
    return <div className="status-container alert-error">Erro: {error}</div>
  }

  if (!status) {
    return <div className="status-container">Sem dados de status</div>
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'RUNNING':
        return '#28a745'
      case 'STOPPING':
      case 'STOPPED':
        return '#6c757d'
      case 'ERROR':
        return '#dc3545'
      default:
        return '#17a2b8'
    }
  }

  const getStatusLabel = (status: string): string => {
    const labels: { [key: string]: string } = {
      'RUNNING': '▶️ EM EXECUÇÃO',
      'STOPPING': '⏹️ PARANDO...',
      'STOPPED': '⏹️ PARADO',
      'IDLE': '📭 INATIVO',
      'ERROR': '❌ ERRO'
    }
    return labels[status] || status
  }

  return (
    <div className="status-container">
      <h2>📊 Status da Sessão</h2>

      <div className="status-grid">
        <div className="status-item">
          <label>Status</label>
          <div className="status-badge" style={{ backgroundColor: getStatusColor(status.status) }}>
            {getStatusLabel(status.status)}
          </div>
        </div>

        <div className="status-item">
          <label>ID da Sessão</label>
          <code>{status.session_id || 'N/A'}</code>
        </div>

        <div className="status-item">
          <label>Modo</label>
          <span>{status.mode === 'PAPER' ? '📄 PAPER (Simulação)' : '⚠️ LIVE (Real)'}</span>
        </div>

        <div className="status-item">
          <label>Tempo Decorrido</label>
          <span>{status.elapsed_minutes?.toFixed(1) || '0.0'} minutos</span>
        </div>

        <div className="status-item">
          <label>Tempo Restante</label>
          <span>{status.remaining_minutes?.toFixed(1) || '0.0'} minutos</span>
        </div>

        <div className="status-item">
          <label>Trades Executados</label>
          <span>{status.trades || 0} / {status.max_trades || 0}</span>
        </div>

        <div className="status-item">
          <label>PnL</label>
          <span className={status.pnl && status.pnl > 0 ? 'profit' : status.pnl && status.pnl < 0 ? 'loss' : ''}>
            {status.pnl?.toFixed(2) || '0.00'} USDT ({status.pnl_pct?.toFixed(2) || '0.00'}%)
          </span>
        </div>

        <div className="status-item">
          <label>Perda Acumulada</label>
          <span className="loss">{status.current_loss?.toFixed(2) || '0.00'} USDT</span>
        </div>

        <div className="status-item">
          <label>Pode Fazer Trades?</label>
          <span className={status.can_trade ? 'success' : 'danger'}>
            {status.can_trade ? '✅ Sim' : '❌ Não'}
          </span>
        </div>
      </div>

      {status.last_error && (
        <div className="alert-error" style={{ marginTop: '1rem' }}>
          <strong>Último erro:</strong> {status.last_error}
        </div>
      )}
    </div>
  )
}

export default SessionStatus
