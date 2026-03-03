"""
Parallel batch inference worker.
Run as an Indexed Job — Kubernetes injects JOB_COMPLETION_INDEX so each pod
knows which slice of the dataset to score.
"""
import json, os
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier

BATCH_SIZE = 2

pod_index = int(os.environ.get("JOB_COMPLETION_INDEX", 0))
start = pod_index * BATCH_SIZE
end = start + BATCH_SIZE

iris = load_iris()
X, y = iris.data, iris.target
X_batch = X[start:end]

print(f"=== Pod {pod_index}: scoring samples {start}–{end - 1} ===")

model = RandomForestClassifier(n_estimators=50, random_state=42)
model.fit(X, y)

preds = model.predict(X_batch)
for i, (features, pred) in enumerate(zip(X_batch, preds)):
    result = {
        "pod": pod_index,
        "sample_index": start + i,
        "features": list(features),
        "predicted_class": iris.target_names[pred],
    }
    print(json.dumps(result))
