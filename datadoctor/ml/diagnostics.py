from typing import Dict, Any, List

def diagnose(train_score: float, test_score: float, metric_name: str = "Accuracy") -> Dict[str, Any]:
    """Diagnoses model health, highlighting overfitting, underfitting, or optimal states."""
    gap = round(float(train_score - test_score), 4)
    recommendations: List[str] = []

    print("=" * 50)
    print("        DATADOCTOR ML MODEL DIAGNOSTICS         ")
    print("=" * 50)
    print(f"📈 Training {metric_name}: {round(train_score, 4)}")
    print(f"📉 Testing {metric_name}:  {round(test_score, 4)}")
    print(f"↔️ Performance Gap:   {gap}")
    print("-" * 50)
    print("\n🔍 Diagnostic Verdict:")

    if train_score < 0.60 and test_score < 0.60:
        status = "underfitting"
        verdict = "UNDERFITTING DETECTED: The model performs poorly on both train and test sets."
        recommendations = [
            "Increase model capacity or try a more expressive architecture.",
            "Engineer richer domain features or interaction terms.",
            "Reduce regularization strength or train for more iterations.",
        ]
        print(f"   ⚠️ {verdict}")
        print("   💡 Fix: Try increasing model complexity, engineering more features, or training longer.")
    elif gap > 0.15:
        status = "overfitting"
        verdict = "OVERFITTING DETECTED: High variance. High training score, low test score."
        recommendations = [
            "Apply stronger regularization (L1/L2, dropout, or max_depth limits).",
            "Gather more training samples or use cross-validation.",
            "Remove noisy or high-cardinality leaky features.",
        ]
        print(f"   🚨 {verdict}")
        print("   💡 Fix: Add regularization, gather more training samples, prune trees, or apply dropout.")
    elif gap < -0.05:
        status = "anomalous_drift"
        verdict = "ANOMALOUS DRIFT: Test performance noticeably beats training performance."
        recommendations = [
            "Audit data splits for target leakage or duplicate samples across train/test.",
            "Verify preprocessing scalers/encoders were fit only on training data.",
            "Check if the validation/test split is too small or unrepresentative.",
        ]
        print(f"   ❓ {verdict}")
        print("   💡 Fix: Check for data leakage, unrepresentative validation sets, or target leak variables.")
    else:
        status = "optimal"
        verdict = "OPTIMAL FIT: Model generalizes well with balanced variance and low bias."
        recommendations = [
            "Current generalization is healthy — consider k-fold cross-validation to confirm stability.",
            "Monitor production feature drift using DataDoctor Drift Detection.",
        ]
        print(f"   ✅ {verdict}")

    print("=" * 50)

    return {
        "status": status,
        "metric_name": metric_name,
        "train_score": round(float(train_score), 4),
        "test_score": round(float(test_score), 4),
        "gap": gap,
        "verdict": verdict,
        "recommendations": recommendations,
    }
