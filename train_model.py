import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier

# Sample training data
X = [
    [25, 0.2, 0.5],
    [30, 0.3, 0.6],
    [45, 1.2, 2.0],
    [50, 1.5, 2.5]
]

# 0 = Normal, 1 = Fault
y = [0, 0, 1, 1]

model = RandomForestClassifier()
model.fit(X, y)

joblib.dump(model, "ai_model.pkl")

print("Model Created Successfully!")
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier

# Sample training data
X = [
    [25, 0.2, 0.5],
    [30, 0.3, 0.6],
    [45, 1.2, 2.0],
    [50, 1.5, 2.5]
]

# 0 = Normal, 1 = Fault
y = [0, 0, 1, 1]

model = RandomForestClassifier()
model.fit(X, y)

joblib.dump(model, "ai_model.pkl")

print("Model Created Successfully!")
