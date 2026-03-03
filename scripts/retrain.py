"""
Scheduled retraining script.
Intended to be run by a CronJob. Reads hyperparameters from environment
variables (injected via a ConfigMap) and logs accuracy on each run.
"""
import os
from datetime import datetime, timezone
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

run_time = datetime.now(timezone.utc).isoformat()
print(f"=== Retraining run at {run_time} ===")

n_estimators = int(os.environ["N_ESTIMATORS"])
max_depth = int(os.environ["MAX_DEPTH"])
random_state = int(os.environ["RANDOM_STATE"])

X, y = load_iris(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=random_state, stratify=y
)

model = RandomForestClassifier(
    n_estimators=n_estimators,
    max_depth=max_depth,
    random_state=random_state,
)
model.fit(X_train, y_train)

acc = accuracy_score(y_test, model.predict(X_test))
print(f"Accuracy: {acc:.4f}")
print("=== Retraining complete ===")
