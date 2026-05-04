# Draft Paper: Xay dung nen tang MLOps End-to-End tu dong hoa luong trien khai mo hinh hoc may voi kien truc GitOps va Cloud-Native tren Kubernetes

> Note:
> Day la ban de cuong dinh huong theo ten de tai goc da dang ky.
> Bai toan phan tich binh luan nguoi dung tieng Viet duoc su dung nhu `case study` de kiem chung nen tang.

## Title

**Xay dung nen tang MLOps End-to-End tu dong hoa luong trien khai mo hinh hoc may voi kien truc GitOps va Cloud-Native tren Kubernetes**

## Alternative Academic Title

**An End-to-End MLOps Platform for Automated Machine Learning Deployment with GitOps and Cloud-Native Architecture on Kubernetes: A Vietnamese User Comment Analysis Case Study**

## 1. Dinh huong de tai

Trong phien ban nay, trong tam cua nghien cuu duoc dat vao:

- xay dung nen tang MLOps dau-cuoi
- tu dong hoa luong huan luyen, dong goi, trien khai va giam sat mo hinh
- kien truc GitOps va Cloud-Native tren Kubernetes

Phan bai toan AI/NLP khong con la dong gop trung tam, ma dong vai tro:

- mot `case study`
- mot workload cu the de danh gia tinh kha thi cua nen tang
- mot vi du de do ca metric mo hinh va metric he thong

Case study hien tai:

- phan loai `sentiment`
- phat hien `user_need`
- tren tap binh luan nguoi dung tieng Viet cua ung dung `MoMo`

## 2. Abstract

The deployment of machine learning systems in real environments requires more than model accuracy. It also requires reproducibility, traceability, automated delivery, scalable serving, and continuous monitoring. This study proposes an end-to-end MLOps platform that automates the lifecycle of machine learning deployment through a GitOps and cloud-native architecture on Kubernetes. The platform integrates data and experiment management, model packaging, container registry, deployment synchronization, online serving, and post-deployment monitoring. As a case study, the platform is applied to Vietnamese user comment analysis with two tasks: sentiment classification and user-need detection. Instead of positioning model innovation as the primary contribution, this work focuses on platform design, lifecycle automation, and operational observability. Experimental evaluation will assess both system-centric criteria, including reproducibility, deployment automation, model traceability, and monitoring readiness, and model-centric metrics obtained from the case-study workload. The expected contribution is a practical and research-oriented MLOps blueprint that can support lightweight machine learning models in a deployable Kubernetes-based environment.

## 3. Keywords

- MLOps
- GitOps
- Cloud-Native
- Kubernetes
- MLflow
- Evidently
- Harbor
- ArgoCD
- machine learning deployment
- Vietnamese NLP

## 4. Problem Statement

De tai nham tra loi cau hoi tong quat sau:

Lam the nao de xay dung mot nen tang MLOps End-to-End co the tu dong hoa toan bo luong trien khai mo hinh hoc may, tu huan luyen den serving va monitoring, thong qua kien truc GitOps va Cloud-Native tren Kubernetes?

Van de duoc tach thanh hai lop:

1. **System problem**
   - Lam the nao de to chuc mot luong MLOps co tinh tai lap, de theo doi, de mo rong va de tu dong hoa?
   - Lam the nao de ket hop cac thanh phan huan luyen, registry, deployment, serving va monitoring thanh mot kien truc thong nhat?
   - Lam the nao de ap dung GitOps de quan ly deployment tren Kubernetes?

2. **Case-study problem**
   - Lam the nao de dua mot mo hinh hoc may nhe vao nen tang de danh gia toan bo vong doi?
   - Bai toan phan tich binh luan nguoi dung tieng Viet co phu hop de kiem chung nen tang hay khong?

## 5. Research Questions

### RQ1

Can a GitOps-based and cloud-native MLOps platform improve the reproducibility, traceability, and automation of machine learning deployment workflows?

### RQ2

Can the proposed platform support an end-to-end lifecycle including training, artifact tracking, containerized deployment, model serving, and monitoring on Kubernetes?

### RQ3

Is a lightweight machine learning model sufficient as a practical case-study workload for validating the proposed MLOps platform under operational constraints?

## 6. Research Hypotheses

- **H1:** A GitOps and cloud-native MLOps platform improves experiment traceability, deployment repeatability, and operational visibility compared with a fragmented manual workflow.
- **H2:** Integrating MLflow, container registry, ArgoCD, Kubernetes serving, and monitoring tools into a single workflow provides a more practical deployment pipeline than isolated tools used independently.
- **H3:** A lightweight deployable model is sufficient to validate the proposed platform because the main research contribution lies in lifecycle automation and operational architecture rather than in maximizing model complexity.

## 7. Main Contributions

De tai huong den 4 dong gop chinh:

1. **Mot nen tang MLOps End-to-End**
   - De xuat mot kien truc tong the cho luong du lieu, huan luyen, dong goi, trien khai, serving, va monitoring mo hinh hoc may.

2. **Mot quy trinh GitOps cho deployment**
   - Trinh bay cach su dung repository, CI pipeline, container registry, va ArgoCD de dong bo deployment len Kubernetes.

3. **Mot case study cu the**
   - Su dung bai toan phan tich binh luan nguoi dung tieng Viet de kiem chung kha nang van hanh cua nen tang.

4. **Mot danh gia ket hop model va system**
   - Danh gia khong chi do chinh xac mo hinh ma con ca kha nang theo doi, tai lap, va mo rong cua he thong.

## 8. Scope and Positioning

### 8.1. Trong tam thuc su cua de tai

Trong tam cua paper/bao cao khong phai la:

- dat SOTA cho NLP
- toi uu mot mo hinh sau phuc tap
- theo duoi mo hinh lon hoac LLM

Trong tam la:

- thiet ke va to chuc kien truc MLOps
- tu dong hoa luong trien khai
- danh gia su phu hop cua kien truc GitOps tren Kubernetes
- chung minh mot use case AI co the di tron vong doi trong nen tang nay

### 8.2. Vai tro cua bai toan comment analysis

Bai toan comment analysis duoc giu lai vi:

- co du lieu thuc te
- co quy trinh gan nhan ro rang
- co the train nhanh bang mo hinh nhe
- de tich hop vao MLflow va Evidently
- de tao ra prediction outputs cho monitoring

## 9. Proposed Platform Architecture

### 9.1. Architecture Overview

Kien truc muc tieu cua nen tang gom 3 lop chinh:

1. **Data Pipeline and Model Training**
2. **Model Deployment**
3. **Model Serving and Monitoring**

Hinh minh hoa kien truc hien co:

- `Screenshot 2026-03-19 230439.png`

### 9.2. Data Pipeline and Model Training Layer

Lop nay bao gom:

- dataset source
- pipeline orchestration
- preprocessing va analyze data
- test va validate model
- experiment tracking
- model validation for retraining decision

Thanh phan du kien:

- pipeline orchestrator
- DVC hoac co che versioning du lieu
- MLflow cho experiment tracking
- EvidentlyAI cho data/model validation o giai doan offline
- GitHub cho source versioning

### 9.3. Model Deployment Layer

Lop deployment tap trung vao viec dong goi va dua model vao moi truong chay:

- build Docker image
- push image len registry
- luu artifact/model vao object storage
- trigger pipeline qua GitHub Actions
- su dung GitOps de dong bo deployment

Thanh phan du kien:

- GitHub Actions
- Docker
- Harbor registry
- S3 bucket hoac artifact storage tuong duong
- ArgoCD

### 9.4. Model Serving and Monitoring Layer

Lop serving va monitoring bao gom:

- Kubernetes cluster
- model service
- API gateway
- backend service
- online prediction logging
- visualization of metrics and drift

Thanh phan du kien:

- Kubernetes
- model serving container/service
- Prometheus
- Grafana
- EvidentlyAI

### 9.5. GitOps and Cloud-Native Principles

Kien truc duoc xay dung theo cac nguyen tac:

- **declarative deployment**
  - cau hinh duoc quan ly bang file manifest

- **Git as source of truth**
  - moi thay doi deployment di qua git va co the truy vet

- **containerized service**
  - model va cac service chay trong container

- **loosely coupled components**
  - tung thanh phan co the thay the hoac mo rong

- **observable system**
  - he thong co metric, log, va monitoring outputs

## 10. Implemented Scope and Case Study Mapping

### 10.1. Implemented or Near-Term Components

Voi pham vi do an hien tai, nhung thanh phan da co hoac gan voi kha nang hoan thien nhat gom:

- dataset construction
- annotation workflow
- training scripts
- evaluation reports
- MLflow logging
- Evidently monitoring
- model artifact management

### 10.2. Components at Architecture/Proposal Level

Nhung thanh phan co the duoc trinh bay o muc kien truc muc tieu neu chua trien khai day du:

- Harbor registry
- GitHub Actions CI/CD
- ArgoCD sync
- full Kubernetes serving stack
- Prometheus/Grafana dashboards

Neu chua implement tron ven, can viet ro trong paper rang day la:

- `target architecture`
- hoac `proposed deployment architecture`

chu khong tuyen bo nhu da danh gia day du tren production.

### 10.3. Case Study Model Choice

De kiem chung nen tang, de tai co the chon:

- `TF-IDF + Logistic Regression`

lam mo hinh chinh, vi no:

- train nhanh
- artifact nhe
- de dong goi va track
- chi phi van hanh thap
- phu hop voi muc tieu MLOps hon la model optimization

## 11. Case Study: Vietnamese User Comment Analysis

### 11.1. Tasks

Case study hien tai gom 2 task:

- `sentiment`
  - `positive`
  - `negative`
  - `neutral`

- `user_need`
  - `feature_request`
  - `bug_report`
  - `support_need`
  - `service_complaint`
  - `other`

### 11.2. Dataset Construction

Quy trinh bo du lieu gom:

1. Thu thap comment
2. Loai bo duplicate va comment qua ngan
3. Tao file annotation
4. Auto-label de sinh queue review
5. Review tay cac truong hop kho
6. Finalization thanh tap `gold`
7. Huan luyen va so sanh baseline

### 11.3. Why This Case Study Fits the Platform

Case study nay phu hop voi nen tang vi:

- co du lieu text thuc te
- de thuc hien pipeline huan luyen lặp lai
- de log metrics va artifacts
- de xuat predictions phuc vu monitoring
- de minh hoa luong retraining va quan ly model version

## 12. Baselines and Model Strategy

### 12.1. Primary Deployable Model

Mo hinh duoc de xuat lam `production-oriented baseline`:

- `TF-IDF + Logistic Regression`

Ly do:

- Macro-F1 tot tren du lieu hien tai
- training time ngan
- model size nho
- de deploy
- chi phi serving thap
- de rollback va retrain

### 12.2. Comparison Models

De co goc nhin nghien cuu day du hon, co the so sanh them:

- `TF-IDF + SVM`
- `TF-IDF + MLP`
- `BiLSTM`
- optionally `PhoBERT` hoac mot mo hinh pretrained khac

Nhung cac mo hinh nay dong vai tro:

- doi chieu
- tham khao
- phan tich trade-off

khong phai dong gop trung tam cua paper.

## 13. Experimental Setup

### 13.1. Model-Centric Metrics

Cac metric ve mo hinh nen bao gom:

- Accuracy
- Precision
- Recall
- F1-score
- Macro-F1
- training time
- model size

### 13.2. System-Centric Metrics

Vi day la de tai MLOps, can danh gia them:

- reproducibility of training runs
- traceability of artifacts and experiments
- readiness for deployment
- readiness for monitoring
- time to regenerate evaluation outputs
- clarity of versioning and reporting

### 13.3. Deployment-Oriented Criteria

Neu co du lieu thuc nghiem, co the bo sung:

- image build time
- time to push artifact/image
- time to sync deployment
- serving startup time

Neu chua do duoc, nen de o muc:

- future work
- or planned evaluation

### 13.4. Environment Description

[Fill after experiments]

Can dien:

- training environment
- mlops toolchain
- workspace and storage setup
- cluster setup neu co
- software versions

## 14. Results

### 14.1. Model Performance Results

[Fill after experiments]

Suggested table:

| Model | Sentiment Macro-F1 | User-Need Macro-F1 | Train Time | Model Size | Deployment Note |
|---|---:|---:|---:|---:|---|
| TF-IDF + Logistic Regression | [value] | [value] | [value] | [value] | [value] |
| TF-IDF + SVM | [value] | [value] | [value] | [value] | [value] |
| TF-IDF + MLP | [value] | [value] | [value] | [value] | [value] |
| BiLSTM | [value] | [value] | [value] | [value] | [value] |
| Optional pretrained NLP model | [value] | [value] | [value] | [value] | [value] |

### 14.2. Platform and Workflow Results

[Fill after experiments]

Suggested table:

| Metric | Manual Workflow | Proposed MLOps Platform |
|---|---:|---:|
| Reproducible training runs | [value] | [value] |
| Experiment traceability | [value] | [value] |
| Artifact version clarity | [value] | [value] |
| Monitoring readiness | [value] | [value] |
| Time to regenerate evaluation artifacts | [value] | [value] |

### 14.3. Architecture Validation Discussion

Can phan tich:

- thanh phan nao da implement thuc te
- thanh phan nao duoc trinh bay o muc target architecture
- target architecture co kha thi khong
- phan nao can mo rong de dat muc cloud-native day du

## 15. Discussion

### 15.1. About RQ1

Danh gia xem nen tang co cai thien:

- reproducibility
- automation
- traceability
- observability

hay khong.

### 15.2. About RQ2

Danh gia xem luong MLOps de xuat co du kha nang phu day:

- training
- tracking
- packaging
- deployment
- serving
- monitoring

trong mot kien truc thong nhat hay khong.

### 15.3. About RQ3

Danh gia xem viec chon mo hinh nhe co hop ly khong khi:

- muc tieu la MLOps
- dataset chua lon
- can toi uu chi phi van hanh
- can de trien khai va quan sat

## 16. Error Analysis

[Fill after experiments]

Huong phan tich goi y:

- comment mo ho
- mixed sentiment
- confusion giua `bug_report` va `service_complaint`
- confusion giua `feature_request` va `support_need`
- tac dong cua class imbalance

## 17. Limitations

De tai co the co cac gioi han sau:

- case study hien tai moi tap trung vao mot domain
- mot so thanh phan cloud-native co the moi o muc kien truc de xuat
- metric serving/deployment co the chua du phong phu neu chua co cluster thuc nghiem day du
- bai toan model khong phai phan dong gop moi nhat cua de tai

## 18. Future Work

Huong mo rong tiep theo co the gom:

- trien khai day du Harbor + ArgoCD + Kubernetes cluster
- bo sung Prometheus/Grafana dashboards
- bo sung serving API va benchmark online
- mo rong them case study khac ngoai comment analysis
- bo sung canary deployment hoac rollback automation

## 19. Conclusion

De tai nay huong toi viec xay dung mot nen tang MLOps End-to-End tu dong hoa luong trien khai mo hinh hoc may voi kien truc GitOps va Cloud-Native tren Kubernetes. Bai toan phan tich binh luan nguoi dung tieng Viet duoc su dung nhu mot case study de kiem chung tinh kha thi cua nen tang. Dong gop chinh cua nghien cuu khong nam o viec de xuat mot mo hinh AI moi, ma o viec thiet ke mot kien truc co kha nang tai lap, theo doi, mo rong, va giam sat toan bo vong doi cua mo hinh hoc may. Trong boi canh nay, viec su dung mot mo hinh hoc may nhe nhu TF-IDF + Logistic Regression la hop ly ve mat thuc nghiem va van hanh, dong thoi giup lam noi bat gia tri cot loi cua nen tang MLOps de xuat.

## 20. What Still Needs to Be Filled Before Submission

1. Chen hinh kien truc he thong vao bao cao va danh so figure.
2. Lam ro phan nao da implement, phan nao la target architecture.
3. Dien bang ket qua baseline bang so lieu that.
4. Bo sung cac chi so training time va model size.
5. Chen ket qua MLflow va Evidently vao phan danh gia he thong.
6. Bo sung related work va references ve GitOps, Cloud-Native, Kubernetes, MLflow, Evidently.
7. Viet phan discussion theo 3 research questions.
8. Viet error analysis bang prediction examples that.

## 21. Suggested Figures for the Final Paper

- overall end-to-end MLOps architecture
- detailed GitOps deployment flow
- case-study data and training workflow
- model serving and monitoring flow
- confusion matrix
- model size / training time comparison
