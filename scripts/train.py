"""
Training job.
Reads hyperparameters from environment variables (injected via a ConfigMap).
Trains a RandomForest on Iris and prints evaluation metrics.
"""
import json, os
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

n_estimators = int(os.environ["N_ESTIMATORS"])
max_depth = int(os.environ["MAX_DEPTH"])
test_size = float(os.environ["TEST_SIZE"])
random_state = int(os.environ["RANDOM_STATE"])

print("=== Hyperparameters ===")
print(json.dumps({
    "n_estimators": n_estimators,
    "max_depth": max_depth,
    "test_size": test_size,
}, indent=2))

print("\n=== Loading data ===")
iris = load_iris()
X, y = iris.data, iris.target
X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=test_size,
    random_state=random_state,
    stratify=y,
)
print(f"Train size: {len(X_train)}, Test size: {len(X_test)}")

print("\n=== Training ===")
model = RandomForestClassifier(
    n_estimators=n_estimators,
    max_depth=max_depth,
    random_state=random_state,
)
model.fit(X_train, y_train)

print("\n=== Evaluation ===")
y_pred = model.predict(X_test)
print(f"Accuracy: {accuracy_score(y_test, y_pred):.4f}")
print("\nClassification Report:")
print(classification_report(y_test, y_pred, target_names=iris.target_names))

# In a real pipeline you'd persist the model here, e.g.:
# import pickle
# with open("/mnt/model/rf_iris.pkl", "wb") as f:
#     pickle.dump(model, f)

print("\n=== Training complete ===")
