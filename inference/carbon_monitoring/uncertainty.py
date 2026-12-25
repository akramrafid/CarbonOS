import math
from typing import Optional

import numpy as np
from sqlalchemy.orm import Session
from .models import GroundTruthPlot


class ConformalUncertaintyEngine:
    """
    Split Conformal Prediction Engine (Vovk et al. / Angelopoulos & Bates 2021).
    The coverage guarantee P(Y in C(X)) >= 1 - alpha holds only after calibration with at least 20 real field plots that
    are exchangeable with the area assessed. No such plots exist yet, so results carry the uncalibrated floor.
    """

    def __init__(self, alpha: float = 0.10):
        """
        alpha = 0.10 gives 90% confidence level (nominal).
        """
        self.alpha = alpha
        self.coverage_target = 1.0 - alpha

    def compute_conformal_quantile(
        self,
        residuals: np.ndarray
    ) -> float:
        """
        Given non-conformity scores s_i = |y_i - y_hat_i|, computes the conformal cutoff:
            q_hat = Quantile( ceil((n + 1) * (1 - alpha)) / n, {s_i} )
        """
        scores = np.abs(np.array(residuals))
        n = len(scores)
        if n == 0:
            return 15.0  # conservative default fallback margin
        
        # Conformal finite-sample correction
        level = min(1.0, math.ceil((n + 1) * self.coverage_target) / n)
        q_hat = float(np.quantile(scores, level))
        return round(q_hat, 3)

    def calibrate_from_db(
        self,
        db: Session,
        model_predict_fn=None
    ) -> float:
        """
        Calibrates conformal margin using available ground-truth field plots.
        Uses genuine `model_predict_fn(plot)` predictions when supplied rather than
        injecting random Gaussian perturbations; returns an explicit conservative fallback
        quantile when insufficient calibrated ground-truth plots exist.
        """
        plots = db.query(GroundTruthPlot).all()
        residuals = []
        for p in plots:
            measured = float(p.measured_carbon_tc_ha)
            if callable(model_predict_fn):
                try:
                    predicted = float(model_predict_fn(p))
                    residuals.append(abs(measured - predicted))
                except Exception:
                    continue

        if len(residuals) >= 20:
            return self.compute_conformal_quantile(np.array(residuals))

        return 15.0  # Conservative uncalibrated floor until >= 20 real plot residuals exist

    def predict_conformal_interval(
        self,
        point_estimate: float,
        q_hat: float
    ) -> tuple[float, float, float]:
        """
        Constructs the distribution-free conformal interval:
            [point_estimate - q_hat, point_estimate + q_hat]
        Returns (lower, upper, half_width).
        """
        lower = max(0.0, point_estimate - q_hat)
        upper = point_estimate + q_hat
        half_width = q_hat
        return round(lower, 2), round(upper, 2), round(half_width, 2)


def assess_stock_uncertainty(
    carbon_lower_90: Optional[float],
    carbon_upper_90: Optional[float],
    estimated_carbon_tc_ha: float,
    db: Session = None,
    model_predict_fn=None,
) -> dict:
    """
    90% interval of a standing carbon stock in tC/ha. It is an interval, not a credit volume or a registry deduction.

    With at least 20 field plots and `model_predict_fn` the width is a calibrated split-conformal quantile. Otherwise
    it is the wider of the model's own spread and a fixed floor, and `is_statistically_valid_conformal` is False.
    """
    engine = ConformalUncertaintyEngine(alpha=0.10)
    calibration_status = "uncalibrated_proxy_not_conformal"
    is_valid_conformal = False
    calibration_plot_count = 0
    calibrated_q_hat = None

    if db is not None:
        plots = db.query(GroundTruthPlot).all()
        calibration_plot_count = len(plots)
        if callable(model_predict_fn) and calibration_plot_count >= 20:
            q_hat_tc = engine.calibrate_from_db(db, model_predict_fn=model_predict_fn)
            calibration_status = "empirical_conformal"
            is_valid_conformal = True
            calibrated_q_hat = q_hat_tc
        else:
            q_hat_tc = 15.0  # Conservative uncalibrated floor from engine
    else:
        q_hat_tc = 15.0

    # Derive conformal interval around point tC/ha via engine.predict_conformal_interval
    conf_low_tc, conf_high_tc, conf_hw_tc = engine.predict_conformal_interval(
        float(estimated_carbon_tc_ha or 0.0),
        float(q_hat_tc),
    )

    if estimated_carbon_tc_ha > 0:
        conformal_rme = conf_hw_tc / float(estimated_carbon_tc_ha)
        model_rme = ((carbon_upper_90 - carbon_lower_90) / (2.0 * estimated_carbon_tc_ha)
                     if carbon_lower_90 is not None and carbon_upper_90 is not None else 0.0)
        # If genuinely calibrated via >=20 plots + OOF predictions, use empirical conformal RME;
        # when uncalibrated, conservatively take the max(model_rme, conformal_rme_floor).
        stock_rme = conformal_rme if is_valid_conformal else max(model_rme, conformal_rme)
    else:
        stock_rme = None

    return {
        "interval_method": "split_conformal" if is_valid_conformal else "uncalibrated_model_spread_or_fixed_floor",
        "calibration_status": calibration_status,
        "is_statistically_valid_conformal": is_valid_conformal,
        "calibration_plot_count": calibration_plot_count,
        "calibrated_q_hat_tc_ha": calibrated_q_hat,
        "nominal_confidence_level_pct": 90.0,
        "stock_bounds_tc_ha": [conf_low_tc, conf_high_tc],
        "relative_margin_of_error": None if stock_rme is None else round(stock_rme, 4),
    }
