"""API schemas for request/response models."""

from .common import (
    ErrorResponse,
    PaginatedResponse,
    PaginationParams,
    SuccessResponse,
)
from .curve import (
    CurveCreate,
    CurveFilter,
    CurveIngestionRequest,
    CurveIngestionResponse,
    CurvePointCreate,
    CurvePointResponse,
    CurveResponse,
    InterpolatedRateRequest,
    InterpolatedRateResponse,
)
from .instrument import (
    BulkInstrumentResponse,
    BulkInstrumentUpload,
    InstrumentCreate,
    InstrumentResponse,
    InstrumentSearch,
    InstrumentUpdate,
)
from .position import (
    PositionFilter,
    PositionResponse,
    PositionSummary,
)
from .pricing import (
    BatchPricingRequest,
    BatchPricingResponse,
    PricingRequest,
    PricingResponse,
    RiskRequest,
    RiskResponse,
    ScenarioRequest,
    ScenarioResponse,
    ShiftLadderRequest,
    ShiftLadderResponse,
)
from .report import (
    EODRequest,
    EODResponse,
    ReportItemResponse,
    ReportResponse,
    ReportSummaryResponse,
    RunEODTaskRequest,
    ScenarioAnalysisRequest,
    ScenarioAnalysisResponse,
    TaskResponse,
)
from .report import (
    ShiftLadderRequest as PortfolioShiftLadderRequest,
)
from .report import (
    ShiftLadderResponse as PortfolioShiftLadderResponse,
)
from .trade import (
    BulkTradeResponse,
    BulkTradeUpload,
    CSVTradeRow,
    TradeCreate,
    TradeFilter,
    TradeResponse,
)

__all__ = [
    # Instrument
    "InstrumentCreate",
    "InstrumentResponse",
    "InstrumentUpdate",
    "InstrumentSearch",
    "BulkInstrumentUpload",
    "BulkInstrumentResponse",
    # Trade
    "TradeCreate",
    "TradeResponse",
    "TradeFilter",
    "BulkTradeUpload",
    "BulkTradeResponse",
    "CSVTradeRow",
    # Position
    "PositionResponse",
    "PositionFilter",
    "PositionSummary",
    # Curve
    "CurveResponse",
    "CurvePointResponse",
    "CurveCreate",
    "CurvePointCreate",
    "CurveFilter",
    "CurveIngestionRequest",
    "CurveIngestionResponse",
    "InterpolatedRateRequest",
    "InterpolatedRateResponse",
    # Common
    "ErrorResponse",
    "SuccessResponse",
    "PaginationParams",
    "PaginatedResponse",
    # Pricing
    "PricingRequest",
    "PricingResponse",
    "RiskRequest",
    "RiskResponse",
    "ScenarioRequest",
    "ScenarioResponse",
    "ShiftLadderRequest",
    "ShiftLadderResponse",
    "BatchPricingRequest",
    "BatchPricingResponse",
    # Reports
    "EODRequest",
    "EODResponse",
    "ReportItemResponse",
    "ReportResponse",
    "ReportSummaryResponse",
    "ScenarioAnalysisRequest",
    "ScenarioAnalysisResponse",
    "PortfolioShiftLadderRequest",
    "PortfolioShiftLadderResponse",
    "RunEODTaskRequest",
    "TaskResponse",
]
