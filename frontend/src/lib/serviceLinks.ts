// Browser-facing URLs only. Cluster DNS names are not reachable from a demo laptop.
const demoHost = "https://mlops-demo.tail054908.ts.net";

export const serviceLinks = {
  airflow: process.env.NEXT_PUBLIC_AIRFLOW_UI_URL || `${demoHost}:31006/`,
  actions: "https://github.com/hieummt05/MLOps_Deployment/actions",
  mlflow: process.env.NEXT_PUBLIC_MLFLOW_UI_URL || `${demoHost}:31002/`,
  evidently: process.env.NEXT_PUBLIC_EVIDENTLY_UI_URL || `${demoHost}:31005/`,
};
