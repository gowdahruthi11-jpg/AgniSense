"""
AgniSense AI — FastAPI Machine Learning Endpoints (Phase 4D)
Exposes the trained Phase 4B XGBoost models and Phase 4C TreeSHAP explainer.
Includes health status, binary prediction, multiclass prediction, TreeSHAP explanation,
and combined analysis endpoints.
"""

from typing import Dict, Any, Optional, Literal
from fastapi import APIRouter, HTTPException, status, Depends, Query
from sqlalchemy.orm import Session
import xgboost as xgb
import shap

from ....core.database import get_db
from ....schemas.ml import (
    BinaryPredictRequest,
    BinaryPredictResponse,
    BinaryPredictionBody,
    MulticlassPredictRequest,
    MulticlassPredictResponse,
    MulticlassPredictionBody,
    ExplainRequest,
    ExplainResponse,
    CombinedAnalyzeRequest,
    CombinedAnalyzeResponse,
    MLHealthResponse,
    ModelMetadata,
    RealEventAnalysisResponse,
)
from ....ml.inference import get_inference_service, MLInferenceService
from ....ml.event_analyzer import get_real_event_analyzer, RealEventAnalyzer

router = APIRouter()


@router.get(
    "/health",
    response_model=MLHealthResponse,
    summary="ML Inference Health & Model Status",
    description="Returns the loading status, library versions, and operational availability of ML artifacts."
)
def get_ml_health(
    service: MLInferenceService = Depends(get_inference_service)
) -> MLHealthResponse:
    """Returns ML health status and artifact availability."""
    try:
        health_info = service.get_health_status()
        return MLHealthResponse(**health_info)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to query ML health status: {str(e)}"
        )


@router.post(
    "/predict/binary",
    response_model=BinaryPredictResponse,
    summary="Binary Gas Flare Classification",
    description="Classifies a thermal event as GAS_FLARE vs NON_FLARE using the Phase 4B binary XGBoost model."
)
def predict_binary(
    req: BinaryPredictRequest,
    service: MLInferenceService = Depends(get_inference_service)
) -> BinaryPredictResponse:
    """Runs binary XGBoost prediction."""
    try:
        result = service.predict_binary(req.features)
        return BinaryPredictResponse(
            model=ModelMetadata(
                name="xgboost_binary",
                version="1.0.0",
                status="PRELIMINARY RESEARCH / HACKATHON PROTOTYPE",
                features_count=15
            ),
            prediction=BinaryPredictionBody(**result),
            data_mode="REAL_INFERENCE"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Binary inference error: {str(e)}"
        )


@router.post(
    "/predict/multiclass",
    response_model=MulticlassPredictResponse,
    summary="4-Class Event Classification",
    description="Classifies a thermal event across GAS_FLARE, MINING, WILDFIRE, and INDUSTRIAL_FIRE."
)
def predict_multiclass(
    req: MulticlassPredictRequest,
    service: MLInferenceService = Depends(get_inference_service)
) -> MulticlassPredictResponse:
    """Runs 4-class multi-class XGBoost prediction."""
    try:
        result = service.predict_multiclass(req.features)
        return MulticlassPredictResponse(
            model=ModelMetadata(
                name="xgboost_multiclass",
                version="1.0.0",
                status="PRELIMINARY RESEARCH / HACKATHON PROTOTYPE",
                features_count=15
            ),
            prediction=MulticlassPredictionBody(**result),
            data_mode="REAL_INFERENCE"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Multiclass inference error: {str(e)}"
        )


@router.post(
    "/explain",
    response_model=ExplainResponse,
    summary="TreeSHAP Feature Attribution",
    description="Generates exact Shapley attribution values explaining why the XGBoost model made its classification."
)
def explain_prediction(
    req: ExplainRequest,
    service: MLInferenceService = Depends(get_inference_service)
) -> ExplainResponse:
    """Generates local TreeSHAP explanation."""
    try:
        result = service.explain(
            features=req.features,
            model_type=req.model_type,
            event_id=req.event_id
        )
        return ExplainResponse(**result)
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"TreeSHAP explanation error: {str(e)}"
        )


@router.post(
    "/analyze",
    response_model=CombinedAnalyzeResponse,
    summary="Comprehensive Event Analysis",
    description="Combines XGBoost classification, TreeSHAP explanation, deterministic 0-100 risk score, and baseline anomaly status."
)
def analyze_event(
    req: CombinedAnalyzeRequest,
    service: MLInferenceService = Depends(get_inference_service)
) -> CombinedAnalyzeResponse:
    """
    Executes combined incident intelligence analysis.
    Clearly separates classification probability, SHAP attributions, deterministic risk score, and anomaly status.
    """
    try:
        result = service.analyze(
            features=req.features,
            event_id=req.event_id
        )
        return CombinedAnalyzeResponse(**result)
    except ValueError as ve:
        err_msg = str(ve)
        if "not found" in err_msg.lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=err_msg)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err_msg)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Combined analysis error: {str(e)}"
        )


@router.post(
    "/events/{event_id}/analyze",
    response_model=RealEventAnalysisResponse,
    summary="Real Stored Event Incident Intelligence Pipeline (Phase 6)",
    description=(
        "Analyzes an actual thermal event stored in PostGIS or the certified observation catalog: "
        "builds a leakage-safe 15-feature vector with provenance audit trail, executes XGBoost classification, "
        "TreeSHAP feature attributions, deterministic operational risk score, and baseline anomaly detection."
    )
)
def analyze_real_event(
    event_id: str,
    model_type: Literal["binary", "multiclass"] = Query(
        default="multiclass",
        description="Target classification model: 'binary' (GAS_FLARE vs NON_FLARE) or 'multiclass'"
    ),
    db: Optional[Session] = Depends(get_db),
    analyzer: RealEventAnalyzer = Depends(get_real_event_analyzer)
) -> RealEventAnalysisResponse:
    """
    Executes real incident intelligence pipeline on a stored NASA FIRMS observation.
    Rejects any synthetic/demo values in the real inference path.
    """
    try:
        result = analyzer.analyze_event(
            event_id=event_id,
            model_type=model_type,
            db=db
        )
        return RealEventAnalysisResponse(**result)
    except ValueError as ve:
        err_msg = str(ve)
        if "not found" in err_msg.lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=err_msg)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err_msg)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Real event analysis pipeline error: {str(e)}"
        )
