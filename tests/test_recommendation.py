from app.evaluation.scenarios import CLASSIFICATION_DATASET
from app.services.recommendation_service import classify_symptom, normalize_text


def test_normalize_text_handles_arabic_variants():
    assert normalize_text("ألم في الرأس") == normalize_text("الم في الراس")
    assert normalize_text("  حكة   وطفح جلدي ") == normalize_text("حكه وطفح جلدي")


def test_classify_symptom_matches_keywords():
    assert classify_symptom("عندي ألم في الصدر") == "Cardiology"
    assert classify_symptom("صداع وتنميل") == "Neurology"
    assert classify_symptom("طفح جلدي") == "Dermatology"
    assert classify_symptom("كحة خفيفة") == "General"
    assert classify_symptom("") == "General"


def test_classification_dataset_is_fully_covered():
    wrong = [
        (item["symptom"], item["expected"], classify_symptom(item["symptom"]))
        for item in CLASSIFICATION_DATASET
        if classify_symptom(item["symptom"]) != item["expected"]
    ]
    assert wrong == []
