from pickle import UnpicklingError
from functools import cached_property
from typing import List, Optional
from safescore.models import SafeScoreReport, ProviderReport, ScoreCategory, ProviderStatus
from safescore.services import ALL_SERVICES
from safescore.storage import CacheManager

class SafeScoreEngine:
    def __init__(self):
        self.services = [ServiceClass() for ServiceClass in ALL_SERVICES]
        self.weights = {
            "GoogleSafeBrowsing": 30,
            "URLhaus": 30,
            "APIVoid": 20,
            "SenderScore": 10,
            "MXToolbox": 10
        }
        self.critical_providers = {"GoogleSafeBrowsing", "URLhaus"}
        self.cache = CacheManager()

    @cached_property
    def ml_manager(self):
        from safescore.ml import MLManager
        return MLManager()

    def scan(self, target: str, use_cache: bool = True, run_ml: bool = False) -> SafeScoreReport:
        cached = self.cache.get(target) if use_cache else None
        if cached:
            report = SafeScoreReport(**cached)
        else:
            reports = [service.check(target) for service in self.services]
            score = self._calculate_composite_score(reports)
            report = SafeScoreReport(
                target=target,
                composite_score=score,
                composite_category=self._get_category(score) if score is not None else None,
                providers=reports,
            )
            if score is not None:
                dump = getattr(report, "model_dump", report.dict)
                self.cache.save(target, dump(exclude={"ml_analysis"}))

        if run_ml and report.composite_score is not None:
            try:
                report.ml_analysis = self.ml_manager.analyze(report)
            except (ImportError, OSError, RuntimeError, UnpicklingError, EOFError):
                report.ml_analysis = {"error": "ML dependencies or trained model unavailable"}
        return report

    def _calculate_composite_score(self, reports: List[ProviderReport]) -> Optional[int]:
        active = [r for r in reports if r.status == ProviderStatus.ACTIVE]
        # Use integer percentages so exact category boundaries survive division.
        weights = [self.weights.get(r.name, 0) for r in active]
        total = sum(weights)
        if not total:
            return None
        score = sum(r.normalized_score * w for r, w in zip(active, weights)) // total
        if any(r.name in self.critical_providers and r.normalized_score == 0 for r in active):
            return min(score, 10)
        return score

    def _get_category(self, score: int) -> ScoreCategory:
        if score >= 90:
            return ScoreCategory.SAFE
        elif score >= 70:
            return ScoreCategory.LOW_RISK
        elif score >= 50:
            return ScoreCategory.MODERATE_RISK
        else:
            return ScoreCategory.HIGH_RISK
