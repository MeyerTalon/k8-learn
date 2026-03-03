"""
Single-sample inference job.
Splits Iris into train/test, fits a classifier, reports accuracy,
then scores one held-out test sample.
"""
import json
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

print("=== Loading dataset ===")
iris = load_iris()
X, y = iris.data, iris.target

print("=== Splitting train/test (80/20) ===")
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
print(f"Train size: {len(X_train)}, Test size: {len(X_test)}")

print("=== Training model ===")
model = RandomForestClassifier(n_estimators=50, random_state=42)
model.fit(X_train, y_train)

print("=== Model accuracy ===")
accuracy = accuracy_score(y_test, model.predict(X_test))
print(f"Accuracy: {accuracy:.4f} ({int(accuracy * len(y_test))}/{len(y_test)} correct)")

print("=== Running inference on one test sample ===")
sample = X_test[[0]]
prediction = model.predict(sample)[0]
proba = model.predict_proba(sample)[0]

result = {
    "input": list(sample[0]),
    "true_class": iris.target_names[y_test[0]],
    "predicted_class": iris.target_names[prediction],
    "confidence": round(float(proba[prediction]), 4),
    "correct": bool(prediction == y_test[0]),
}

print("=== Result ===")
print(json.dumps(result, indent=2))
