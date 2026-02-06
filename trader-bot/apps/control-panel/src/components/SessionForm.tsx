import React, { useState } from 'react'
import { botAPI } from '../services/botAPI'
import './SessionForm.css'

interface FormData {
  mode: 'PAPER' | 'LIVE'
  broker: 'binance' | 'xp'
  strategy: string
  authorized_capital: string
  max_session_loss_pct: string
  max_trade_loss_pct: string
  allowed_assets: string
  max_trades: string
  session_duration_minutes: string
  confirmation_text: string
}

interface SessionFormProps {
  onSessionStarted?: (sessionId: string) => void
  isRunning?: boolean
}

const SessionForm: React.FC<SessionFormProps> = ({ onSessionStarted, isRunning }) => {
  const [formData, setFormData] = useState<FormData>({
    mode: 'PAPER',
    broker: 'binance',
    strategy: 'trend_follow',
    authorized_capital: '1000',
    max_session_loss_pct: '5',
    max_trade_loss_pct: '2',
    allowed_assets: 'BTC,ETH',
    max_trades: '10',
    session_duration_minutes: '60',
    confirmation_text: ''
  })

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target
    setFormData(prev => ({
      ...prev,
      [name]: value
    }))
  }

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    setError(null)
    setSuccess(null)
    setLoading(true)

    try {
      // Valida antes de enviar
      if (!formData.confirmation_text) {
        throw new Error('Por favor, digite o texto de confirmação')
      }

      if (formData.confirmation_text.toUpperCase() !== 'CONFIRMO') {
        throw new Error('Confirmação deve ser "CONFIRMO" (case-insensitive)')
      }

      const allowed_assets = formData.allowed_assets
        .split(',')
        .map(a => a.trim().toUpperCase())
        .filter(a => a.length > 0)

      if (allowed_assets.length === 0) {
        throw new Error('Pelo menos um ativo deve ser especificado')
      }

      const request = {
        mode: formData.mode,
        broker: formData.broker,
        strategy: formData.strategy,
        checklist: {
          authorized_capital: parseFloat(formData.authorized_capital),
          max_session_loss_pct: parseFloat(formData.max_session_loss_pct),
          max_trade_loss_pct: parseFloat(formData.max_trade_loss_pct),
          allowed_assets,
          max_trades: parseInt(formData.max_trades, 10),
          session_duration_minutes: parseInt(formData.session_duration_minutes, 10),
          confirmation_text: formData.confirmation_text
        }
      }

      const response = await botAPI.startSession(request)
      
      setSuccess(`Sessão iniciada: ${response.session_id}`)
      
      // Limpa confirmação
      setFormData(prev => ({
        ...prev,
        confirmation_text: ''
      }))

      if (onSessionStarted && response.session_id) {
        onSessionStarted(response.session_id)
      }
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Erro ao iniciar sessão'
      setError(errorMsg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <form className="session-form" onSubmit={handleSubmit}>
      <h2>⚙️ Configurar Sessão</h2>

      {error && <div className="alert alert-error">{error}</div>}
      {success && <div className="alert alert-success">{success}</div>}

      <div className="form-group">
        <label htmlFor="mode">Modo de Execução</label>
        <select
          id="mode"
          name="mode"
          value={formData.mode}
          onChange={handleChange}
          disabled={isRunning}
        >
          <option value="PAPER">📄 PAPER (Simulação) - Recomendado para testes</option>
          <option value="LIVE">⚠️ LIVE (Real) - Usar com cuidado</option>
        </select>
        <small>PAPER = Simula sem risco real | LIVE = Trades de verdade</small>
      </div>

      <div className="form-group">
        <label htmlFor="broker">Broker</label>
        <select
          id="broker"
          name="broker"
          value={formData.broker}
          onChange={handleChange}
          disabled={isRunning}
        >
          <option value="binance">Binance</option>
          <option value="xp">XP Investimentos</option>
        </select>
      </div>

      <div className="form-group">
        <label htmlFor="strategy">Estratégia</label>
        <select
          id="strategy"
          name="strategy"
          value={formData.strategy}
          onChange={handleChange}
          disabled={isRunning}
        >
          <option value="trend_follow">Trend Following + ATR</option>
        </select>
      </div>

      <fieldset disabled={isRunning}>
        <legend>📋 Checklist de Segurança</legend>

        <div className="form-group">
          <label htmlFor="authorized_capital">Capital Autorizado (USDT)</label>
          <input
            id="authorized_capital"
            type="number"
            name="authorized_capital"
            value={formData.authorized_capital}
            onChange={handleChange}
            step="0.01"
            min="0"
            required
          />
          <small>Quanto você autoriza perder máximo</small>
        </div>

        <div className="form-group">
          <label htmlFor="max_session_loss_pct">Perda Máxima da Sessão (%)</label>
          <input
            id="max_session_loss_pct"
            type="number"
            name="max_session_loss_pct"
            value={formData.max_session_loss_pct}
            onChange={handleChange}
            step="0.1"
            min="0"
            max="100"
            required
          />
          <small>Ex: 5% = até 5% de perda do capital</small>
        </div>

        <div className="form-group">
          <label htmlFor="max_trade_loss_pct">Perda Máxima por Trade (%)</label>
          <input
            id="max_trade_loss_pct"
            type="number"
            name="max_trade_loss_pct"
            value={formData.max_trade_loss_pct}
            onChange={handleChange}
            step="0.1"
            min="0"
            max="100"
            required
          />
          <small>Stop loss por operação individual</small>
        </div>

        <div className="form-group">
          <label htmlFor="allowed_assets">Ativos Permitidos</label>
          <input
            id="allowed_assets"
            type="text"
            name="allowed_assets"
            value={formData.allowed_assets}
            onChange={handleChange}
            placeholder="BTC,ETH,USDT"
            required
          />
          <small>Separados por vírgula. Ex: BTC,ETH,BNB</small>
        </div>

        <div className="form-group">
          <label htmlFor="max_trades">Máximo de Trades</label>
          <input
            id="max_trades"
            type="number"
            name="max_trades"
            value={formData.max_trades}
            onChange={handleChange}
            step="1"
            min="1"
            required
          />
          <small>Limite superior de operações por sessão</small>
        </div>

        <div className="form-group">
          <label htmlFor="session_duration_minutes">Duração da Sessão (minutos)</label>
          <input
            id="session_duration_minutes"
            type="number"
            name="session_duration_minutes"
            value={formData.session_duration_minutes}
            onChange={handleChange}
            step="1"
            min="1"
            required
          />
          <small>Tempo máximo de execução</small>
        </div>

        <div className="form-group">
          <label htmlFor="confirmation_text">✋ Confirmação de Segurança</label>
          <input
            id="confirmation_text"
            type="text"
            name="confirmation_text"
            value={formData.confirmation_text}
            onChange={handleChange}
            placeholder="Digite: CONFIRMO"
            disabled={isRunning}
            required
          />
          <small style={{ color: '#ff6b6b' }}>
            ⚠️ Digite exatamente "CONFIRMO" para prosseguir. Sem isso, não inicia.
          </small>
        </div>
      </fieldset>

      <button
        type="submit"
        disabled={loading || isRunning}
        className={`btn-submit ${isRunning ? 'disabled' : ''}`}
      >
        {loading ? '⏳ Iniciando...' : '▶️ Iniciar Sessão'}
      </button>

      {isRunning && <div style={{ color: '#ff6b6b', marginTop: '1rem' }}>
        ⚠️ Uma sessão já está em execução. Para iniciar outra, primeiro pare a atual.
      </div>}
    </form>
  )
}

export default SessionForm
