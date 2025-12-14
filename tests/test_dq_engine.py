from data_quality.dq_engine import DataQualityEngine
import pandas as pd

def test_label_fix():
    df = pd.DataFrame({
        "text": ["a"],
        "label": ["wrong"]
    })
    dq = DataQualityEngine()
    cleaned, _ = dq.run(df)
    assert cleaned.iloc[0].label == "neutral"
