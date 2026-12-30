from enum import Enum
from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field

class ScoreCategory(str, Enum):
    SAFE = "SAFE"
    LOW_RISK = "LOW_RISK"
    MODERATE_RISK = "MODERATE_RISK"
    HIGH_RISK = "HIGH_RISK"

class ProviderStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"

class ProviderReport(BaseModel):
    name: str
    raw_data: Dict[str, Any] = Field(default_factory=dict)
    normalized_score: int = Field(..., ge=0, le=100)
    category: ScoreCategory
    status: ProviderStatus
    error_message: Optional[str] = None

class SafeScoreReport(BaseModel):
    target: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    composite_score: Optional[int] = Field(..., ge=0, le=100)
    composite_category: Optional[ScoreCategory]
    providers: List[ProviderReport]
    ml_analysis: Optional[Dict[str, Any]] = None
