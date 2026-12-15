"""One aggregate-only Evidently snapshot. No raw text or individual IDs."""
import json
import subprocess as sp
from release import K, check_cluster

COUNTS = """
import sys, json, numpy as np
sys.path.insert(0,"/code")
import trainer as t
model=t.model()
x,_=t.matrix("val",407)
texts,_=t.examples()
def hist(pred):
    return np.bincount(pred,minlength=8).tolist()
print(json.dumps({"validation":hist(model[1].predict(x)), "synthetic":hist(model.predict(list(texts)))}))
"""

REPORT = """
import pandas as pd, json
from evidently.ui.workspace import Workspace
from evidently.metric_preset import DataDriftPreset
from evidently.report import Report
from evidently import ColumnMapping
counts=json.loads(%r)
def frame(values):
    names="joy sadness fear anger disgust surprise contempt no_emotion".split()
    return pd.DataFrame({"predicted_emotion":[label for label,n in zip(names,values) for _ in range(n)]})
workspace=Workspace.create("/workspace/ui")
name="Basic 50K V1 | 407 validation vs 100 synthetic predictions"
project=next((p for p in workspace.list_projects() if p.name==name),None)
if project is None:
    project=workspace.create_project(name)
report=Report(metrics=[DataDriftPreset(columns=["predicted_emotion"],cat_stattest="jensenshannon",
                                            cat_stattest_threshold=0.10)])
report.run(reference_data=frame(counts["validation"]), current_data=frame(counts["synthetic"]),
           column_mapping=ColumnMapping(categorical_features=["predicted_emotion"]))
result=report.as_dict()["metrics"][-1]["result"]["drift_by_columns"]["predicted_emotion"]
workspace.add_report(project.id,report,include_data=False)
print("Evidently:",project.id,result["drift_score"],result["drift_detected"])
"""

if __name__=="__main__":
    check_cluster()
    counts = sp.check_output(K+["exec","deploy/basic-training","--","python","-B","-c",COUNTS],text=True)
    parsed = json.loads(counts)
    if sum(parsed["validation"])!=407 or sum(parsed["synthetic"])!=100:
        raise ValueError("Incomplete batches")
    sp.run(K+["exec","deploy/evidently-ui","--","python","-B","-c",REPORT % counts],check=True)
