from typing import List, Dict, Any, Optional
from datetime import datetime
from safescore.models import SafeScoreReport, ProviderReport, ScoreCategory, ProviderStatus
from safescore.services import ALL_SERVICES
from safescore.storage import CacheManager
from safescore.ml import MLManager

class SafeScoreEngine:
    def __init__(self):
        self.services = [ServiceClass() for ServiceClass in ALL_SERVICES]
        self.weights = {
            "GoogleSafeBrowsing": 0.3,
            "URLhaus": 0.3,
            "APIVoid": 0.2,
            "SenderScore": 0.1,
            "MXToolbox": 0.1
        }
        self.critical_providers = {"GoogleSafeBrowsing", "URLhaus"}
        self.cache = CacheManager()
        self.ml_manager = MLManager()

    def scan(self, target: str, use_cache: bool = True, run_ml: bool = False) -> SafeScoreReport:
        # Check Cache
        if use_cache:
            cached_data = self.cache.get(target)
            if cached_data:
                # Reconstruct models from dict
                # Note: This is a simple reconstruction, ideally we'd validate again
                return SafeScoreReport(**cached_data)

        reports: List[ProviderReport] = []
        
        # Run checks
        for service in self.services:
            report = service.check(target)
            reports.append(report)

        composite_score = self._calculate_composite_score(reports)
        composite_category = self._get_category(composite_score)

        report = SafeScoreReport(
            target=target,
            timestamp=datetime.utcnow(),
            composite_score=composite_score,
            composite_category=composite_category,
            providers=reports
        )
        
        # Save to Cache
        self.cache.save(target, report.dict())
        
        # Run ML analysis (Optional side-effect or augmentation)
        if run_ml:
            ml_results = self.ml_manager.analyze(report)
            # For now, we just print or log it, or attach it?
            # The Spec doesn't have a field for ML yet. 
            # We could return a tuple or extended object, but let's just log it for now
            # or maybe the CLI handles it?
            # Actually, let's attach it to the report if we had a field, but we don't.
            # I will return the report as is, but maybe the CLI can request ML info separately
            # OR I can add an 'extra' field to the model.
            pass

        return report

    def _calculate_composite_score(self, reports: List[ProviderReport]) -> int:
        active_reports = [r for r in reports if r.status == ProviderStatus.ACTIVE]
        
        if not active_reports:
            return 0 # Or some unknown state? Spec implies 0-100. 0 is safe bet for unknown/fail.

        # Critical Veto Check
        for r in active_reports:
            if r.name in self.critical_providers and r.normalized_score == 0:
                return 10 # Vetoed, capped at 10

        # Weighted Average
        total_score = 0.0
        total_weight = 0.0

        for r in active_reports:
            weight = self.weights.get(r.name, 0.0)
            total_score += r.normalized_score * weight
            total_weight += weight

        if total_weight == 0:
            return 0 # Avoid division by zero

        final_score = total_score / total_weight
        return int(final_score)

    def _get_category(self, score: int) -> ScoreCategory:
        if score >= 90:
            return ScoreCategory.SAFE
        elif score >= 70:
            return ScoreCategory.LOW_RISK
        elif score >= 50:
            return ScoreCategory.MODERATE_RISK
        else:
            return ScoreCategory.HIGH_RISK
