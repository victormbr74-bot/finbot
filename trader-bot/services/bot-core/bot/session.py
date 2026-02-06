"""Controla ciclo de vida da sessão."""
import uuid
from datetime import datetime, timedelta
from typing import Optional

from bot.config import SessionState, SessionStatus, SessionConfig, ExecutionMode
from bot.risk_manager import RiskManager
from bot.brokers.base import BrokerClient, OrderSide
from bot.strategy.trend_follow import TrendFollowStrategy
from bot.storage.sqlite_store import SQLiteStore
from bot.utils.logger import StructuredLogger


class SessionManager:
    """Orquestra execução de uma sessão de trading."""
    
    def __init__(
        self,
        config: SessionConfig,
        broker: BrokerClient,
        store: SQLiteStore,
        logger: StructuredLogger,
        simulation_prices: Optional[dict] = None
    ):
        """
        Inicializa gerenciador de sessão.
        
        Args:
            config: Configuração da sessão
            broker: Cliente do broker
            store: Store para persistência
            logger: Logger estruturado
            simulation_prices: Preços simulados (para testes)
        """
        self.config = config
        self.broker = broker
        self.store = store
        self.logger = logger
        self.simulation_prices = simulation_prices or {}
        
        # Componentes
        self.risk_manager = RiskManager(logger)
        self.strategy = TrendFollowStrategy(logger)
        
        # Estado
        self.session: Optional[SessionState] = None
        self._stop_requested = False
        self._price_cache = {}  # Cache de histórico de preços
    
    def initialize_session(self, config: SessionConfig) -> SessionState:
        """Inicializa nova sessão."""
        session_id = str(uuid.uuid4())[:8]
        
        self.session = SessionState(
            session_id=session_id,
            status=SessionStatus.IDLE,
            config=config,
            start_time=None,
            end_time=None
        )
        
        self.logger.info("Sessão inicializada", session_id=session_id)
        return self.session
    
    def start_session(self) -> bool:
        """Inicia execução da sessão."""
        if not self.session:
            self.logger.error("Sessão não foi inicializada")
            return False
        
        # Validações pré-startup
        if self.config.mode == ExecutionMode.LIVE:
            healthy, msg = self.broker.health_check()
            if not healthy:
                self.logger.error(f"Broker não está saudável: {msg}")
                return False
        
        self.session.start_time = datetime.now()
        self.session.status = SessionStatus.RUNNING
        self._stop_requested = False
        
        self.logger.info(
            "Sessão iniciada",
            session_id=self.session.session_id,
            mode=self.config.mode.value,
            duration_minutes=self.config.checklist.session_duration_minutes
        )
        
        self.store.save_session(self.session)
        return True
    
    def stop_session(self, reason: str = "Manual") -> bool:
        """Encerra sessão de forma controlada."""
        if not self.session:
            return False
        
        self._stop_requested = True
        self.session.status = SessionStatus.STOPPING
        
        self.logger.info(
            "Parada de sessão solicitada",
            session_id=self.session.session_id,
            reason=reason
        )
        
        return True
    
    def finalize_session(self, reason: str = "Normal"):
        """Finaliza sessão e persiste."""
        if not self.session:
            return
        
        self.session.end_time = datetime.now()
        self.session.status = SessionStatus.STOPPED
        
        self.logger.info(
            "Sessão finalizada",
            session_id=self.session.session_id,
            reason=reason,
            elapsed_minutes=self.session.elapsed_minutes,
            pnl=self.session.pnl,
            pnl_pct=self.session.pnl_pct,
            trades=self.session.trades_count
        )
        
        self.store.save_session(self.session)
    
    def should_stop(self) -> bool:
        """Verifica se há critério de parada acionado."""
        if not self.session:
            return True
        
        if self._stop_requested:
            return True
        
        # Verifica critérios de risco
        risk_analysis = self.risk_manager.validate_session_state(self.session)
        
        if risk_analysis.should_stop:
            self.logger.warning(
                f"Parada automática: {risk_analysis.reason}",
                message=risk_analysis.message
            )
            return True
        
        return False
    
    def get_price(self, symbol: str) -> Optional[float]:
        """Obtém preço do símbolo."""
        # Em simulação, usa preços fakes
        if self.config.mode == ExecutionMode.PAPER:
            if symbol in self.simulation_prices:
                return self.simulation_prices[symbol]
            # Retorna um preço dummy
            return 100.0
        
        # Em LIVE, chama broker
        return self.broker.get_price(symbol)
    
    def update_price_cache(self, symbol: str, price: float):
        """Atualiza cache de preços para análise técnica."""
        if symbol not in self._price_cache:
            self._price_cache[symbol] = []
        
        self._price_cache[symbol].append(price)
        
        # Mantém últimas 100 velas
        if len(self._price_cache[symbol]) > 100:
            self._price_cache[symbol].pop(0)
    
    def try_trade_iteration(self) -> bool:
        """
        Executa uma iteração de trading.
        Retorna True se completou normalmente.
        """
        if not self.session or not self.session.can_trade:
            return True
        
        try:
            # Seleciona ativo para análise (cycling)
            allowed = self.session.config.checklist.allowed_assets
            if not allowed:
                return True
            
            symbol_idx = self.session.trades_count % len(allowed)
            symbol_base = allowed[symbol_idx]
            symbol = f"{symbol_base}USDT"
            
            # Obtém preço
            price = self.get_price(symbol)
            if price is None or price <= 0:
                self.logger.warning(f"Preço inválido para {symbol}")
                return True
            
            # Atualiza cache de preços
            self.update_price_cache(symbol, price)
            
            # Análise técnica
            price_history = self._price_cache.get(symbol, [price])
            signal = self.strategy.analyze(symbol, price, price_history)
            
            self.logger.debug(
                f"Sinal de trading: {symbol}",
                direction=signal.direction.value,
                strength=signal.strength,
                atr_pct=signal.atr_pct,
                should_trade=signal.should_trade
            )
            
            if not signal.should_trade:
                return True
            
            # Validação de risco
            side = self.strategy.get_order_side_for_signal(signal)
            if not side:
                return True
            
            # Simula quantidade (10% do capital por trade)
            position_size_pct = self.session.config.position_size_pct
            capital = self.session.config.checklist.authorized_capital
            max_order_value = capital * position_size_pct / 100
            quantity = max_order_value / price
            
            # Trata quantidade mínima
            quantity = round(quantity, 8)  # Aproximadamente 8 casas decimais para criptos
            
            if quantity < 0.0001:
                self.logger.warning(f"Quantidade muito pequena: {quantity}")
                return True
            
            # Validação de risco trade-by-trade
            risk_check = self.risk_manager.validate_trade_entry(
                self.session,
                symbol,
                side.value,
                quantity,
                price,
                estimated_slippage_pct=0.5,
                atr_pct=signal.atr_pct
            )
            
            if risk_check.reason:  # Tem alguma restrição de risco
                self.logger.info(f"Trade rejeitado por risco: {risk_check.reason}")
                return True
            
            # Coloca ordem
            order = self.broker.place_order(
                symbol,
                side,
                quantity,
                price=price if self.config.mode == ExecutionMode.PAPER else None
            )
            
            if order:
                self.session.trades_count += 1
                
                # Simula PnL em PAPER mode
                if self.config.mode == ExecutionMode.PAPER:
                    pnl = quantity * price * 0.01  # Assume 1% de ganho para demo
                    self.session.pnl += pnl
                    self.session.pnl_pct = (self.session.pnl / 
                                           self.session.config.checklist.authorized_capital) * 100
                
                self.logger.info(
                    f"Ordem colocada: {symbol}",
                    side=side.value,
                    quantity=quantity,
                    price=price,
                    trades_done=self.session.trades_count
                )
                
                # Persiste ordem
                self.store.save_order(
                    self.session.session_id,
                    order.order_id,
                    order.symbol,
                    order.side.value,
                    order.quantity,
                    order.price,
                    order.order_type.value,
                    order.status.value
                )
            else:
                self.logger.error(f"Falha ao colocar ordem em {symbol}")
            
            return True
        
        except Exception as e:
            self.logger.error(f"Erro em trade iteration: {str(e)}")
            self.session.last_error = str(e)
            return False
    
    def get_status(self) -> dict:
        """Retorna status atual da sessão."""
        if not self.session:
            return {"status": "IDLE", "error": "Nenhuma sessão ativa"}
        
        return {
            "session_id": self.session.session_id,
            "status": self.session.status.value,
            "mode": self.session.config.mode.value,
            "elapsed_minutes": round(self.session.elapsed_minutes, 2),
            "remaining_minutes": round(self.session.remaining_minutes, 2),
            "trades": self.session.trades_count,
            "max_trades": self.session.config.checklist.max_trades,
            "pnl": round(self.session.pnl, 2),
            "pnl_pct": round(self.session.pnl_pct, 2),
            "current_loss": round(self.session.current_loss, 2),
            "can_trade": self.session.can_trade,
            "last_error": self.session.last_error
        }
