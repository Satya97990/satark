"""
How much should we trust the model vs the rules?

Uses 5-fold cross validation predictions on the TRAINING set only,
so the test set stays unseen. Run from repo root:

    python experiments/combine_weights.py
"""
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

sys.path.insert(0, ".")
from train import build_pipeline  # noqa: E402
from app.redflags import find_flags, rule_score  # noqa: E402

data = pd.read_csv("data/seed_messages.csv")
is_scam = (data.label != "safe").values
rules = np.array([rule_score(find_flags(t)) for t in data.text])

cv = StratifiedKFold(5, shuffle=True, random_state=42)
pipe = build_pipeline()
pipe.set_params(clf__C=3)
p_model = cross_val_predict(pipe, data.text, is_scam, cv=cv, method="predict_proba")[:, 1]

rows = []
for w in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
    score = w * p_model + (1 - w) * rules
    for flag_at in [0.3, 0.35, 0.4, 0.45, 0.5]:
        flagged = score >= flag_at
        caught = (flagged & is_scam).sum() / is_scam.sum()
        false_alarm = (flagged & ~is_scam).sum() / (~is_scam).sum()
        rows.append({"w": w, "flag_at": flag_at, "caught": round(caught, 3),
                     "false_alarm": round(false_alarm, 3), "f1": round(f1_score(is_scam, flagged), 3)})

table = pd.DataFrame(rows)
print(table.to_string(index=False))
print()
print("best with false alarms <= 6%:")
print(table[table.false_alarm <= 0.06].sort_values("caught", ascending=False).head(5).to_string(index=False))

# when I ran it (479 training rows):
#   w=0.6 flag_at=0.40 -> caught 0.964, false alarm 0.061   <- using this
#   w=0.7 flag_at=0.30 -> caught 0.996, false alarm 0.310   (old setting, too many false alarms)
