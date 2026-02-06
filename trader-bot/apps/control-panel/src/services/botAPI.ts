import axios, { AxiosInstance } from 'axios'

interface ChecklistRequest {
  authorized_capital: number
  max_session_loss_pct: number
  max_trade_loss_pct: number
  allowed_assets: string[]
  max_trades: number
  session_duration_minutes: number
  confirmation_text: string
}

interface SessionStartRequest {
  mode: string
  broker: string
  strategy: string
  checklist: ChecklistRequest
}

interface SessionStatus {
  session_id?: string
  status: string
  mode?: string
  elapsed_minutes?: number
  remaining_minutes?: number
  trades?: number
  max_trades?: number
  pnl?: number
  pnl_pct?: number
  current_loss?: number
  can_trade?: boolean
  last_error?: string
}

interface LogTail {
  lines: string[]
  count: number
}

interface HealthCheck {
  status: string
  session_status?: string
  broker_connected?: boolean
}

export class BotAPIClient {
  private client: AxiosInstance

  constructor(baseURL: string = 'http://localhost:8000') {
    this.client = axios.create({
      baseURL,
      timeout: 10000,
      headers: {
        'Content-Type': 'application/json'
      }
    })
  }

  async startSession(request: SessionStartRequest): Promise<any> {
    try {
      const response = await this.client.post('/session/start', request)
      return response.data
    } catch (error) {
      throw this.handleError(error)
    }
  }

  async stopSession(): Promise<any> {
    try {
      const response = await this.client.post('/session/stop')
      return response.data
    } catch (error) {
      throw this.handleError(error)
    }
  }

  async getSessionStatus(): Promise<SessionStatus> {
    try {
      const response = await this.client.get('/session/status')
      return response.data
    } catch (error) {
      throw this.handleError(error)
    }
  }

  async getLogsTail(lines: number = 100): Promise<LogTail> {
    try {
      const response = await this.client.get(`/logs/tail?lines=${lines}`)
      return response.data
    } catch (error) {
      throw this.handleError(error)
    }
  }

  async health(): Promise<HealthCheck> {
    try {
      const response = await this.client.get('/health')
      return response.data
    } catch (error) {
      throw this.handleError(error)
    }
  }

  private handleError(error: any): Error {
    if (axios.isAxiosError(error)) {
      const message = error.response?.data?.detail || error.message
      return new Error(
        typeof message === 'string' ? message : JSON.stringify(message)
      )
    }
    return error as Error
  }
}

// Singleton
const baseUrl = import.meta.env.VITE_BOT_API_URL || 'http://localhost:8000'
export const botAPI = new BotAPIClient(baseUrl)
