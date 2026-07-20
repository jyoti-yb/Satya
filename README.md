# SATYA – AI-Powered Catalog Intelligence Platform for E-commerce

**SATYA** is an AI-powered catalog intelligence platform designed to help e-commerce sellers create high-quality product listings before they go live. Instead of reacting to returns after they happen, SATYA predicts listing risks during catalog creation and provides actionable recommendations to reduce customer expectation mismatch, thereby reducing Return-to-Origin (RTO) and product returns.

The platform combines **multimodal AI**, **vector similarity search**, **counterfactual explanations**, and **machine learning** to provide explainable recommendations that improve listing quality while maintaining a fast and scalable architecture.

# FEATURES

## AI-POWERED LISTING VALIDATION

* Predicts return risk before product publication
* Detects customer expectation mismatches
* Identifies missing or inconsistent catalog information
* Generates explainable seller recommendations
* Confidence-aware prediction using Conformal Prediction

## MULTIMODAL PRODUCT UNDERSTANDING

* Product image understanding using multimodal embeddings
* Product identity representation using image + textual metadata
* Structured attribute extraction
* Product similarity search using vector embeddings
* Stable identity representation for retrieval

## SMART RECOMMENDATION ENGINE

* Counterfactual recommendation generation
* Feature importance analysis
* Recommendation ranking based on predicted risk reduction
* Seller-friendly natural language explanations
* Multilingual recommendation support

## SIMILAR PRODUCT RETRIEVAL

* Semantic nearest-neighbor search
* Historical product comparison
* Retrieval based on product identity rather than listing quality
* Fast Approximate Nearest Neighbor search using vector indexes


## SCALABLE ARCHITECTURE

* Asynchronous processing pipeline
* Event-driven worker architecture
* Background AI inference
* Server-Sent Events (SSE) for live status updates
* Designed for Kubernetes + KEDA deployment


## DATA INTELLIGENCE

* Continuous learning from historical return data
* Feature engineering pipeline
* Risk calibration
* Explainable prediction outputs
* Audit logging


# PROJECT STRUCTURE

```text
SATYA/

backend/
│
├── api/
├── workers/
├── ml/
│   ├── embeddings/
│   ├── models/
│   ├── retrieval/
│   ├── counterfactual/
│   └── features/
│
├── database/
├── services/
├── utils/
├── orchestrator.py
├── app.py
│
frontend/
│
├── pages/
├── assets/
├── components/
│
models/
│
data/
│
docker/
│
README.md
requirements.txt
docker-compose.yml
```

---

# SYSTEM ARCHITECTURE

## DATA FLOW

```
Seller Listing
        │
        ▼
Catalog Submission
        │
        ▼
Identity Representation
        │
        ▼
Multimodal Embedding Generation
        │
        ▼
Vector Search
        │
        ▼
Historical Neighbor Retrieval
        │
        ▼
Feature Engineering
        │
        ▼
Risk Prediction
        │
        ▼
Counterfactual Analysis
        │
        ▼
Recommendation Engine
        │
        ▼
Seller Dashboard
```


# AI PIPELINE

## PRODUCT IDENTITY REPRESENTATION

SATYA separates **Product Identity** from **Listing Quality**.

Identity includes:

* Category
* Product Type
* Color
* Pattern
* Brand
* Fabric
* Fit
* Sleeve
* Neckline
* Occasion
* Product Images

These attributes create a stable embedding used for similarity retrieval.


## LISTING QUALITY ANALYSIS

Quality features include:

* Missing Fabric Information
* Missing Size Chart
* Photo-Text Consistency
* Color Specificity
* Image Quality
* Attribute Completeness
* OCR Validation
* Visual Attribute Consistency

These features are used exclusively for return risk prediction.


## NEAREST NEIGHBOR RETRIEVAL

SATYA retrieves historically similar products using vector similarity search.

Retrieved products provide:

* Historical return behavior
* Similar listing quality
* Category statistics
* Return patterns
* Risk context



## RETURN RISK PREDICTION

Machine learning predicts the probability that a listing will result in a customer return.

Prediction uses:

* Listing Quality Features
* Neighbor Statistics
* Historical Product Behavior
* Structured Product Metadata


## COUNTERFACTUAL RECOMMENDATION ENGINE

Instead of simply explaining why a listing is risky, SATYA identifies the smallest set of improvements that would reduce predicted return probability.

Example:

```
Current Risk
↓

22%

↓

Add Fabric Composition

↓

Predicted Risk

15%
```

Recommendations are ranked according to expected impact.

---

# REAL-TIME PROCESSING

Seller requests are processed asynchronously.

```
Seller

↓

FastAPI

↓

Queue

↓

Worker

↓

Embedding

↓

Retrieval

↓

Prediction

↓

Recommendation

↓

Database

↓

Seller Notification
```

Server-Sent Events (SSE) provide live progress updates.

---

# DATABASE

Transactional Data

* PostgreSQL

Vector Search

* pgvector

Cache

* Redis (optional)

Background Queue

* PostgreSQL Queue / Redis Streams

---

# SETUP

## Clone Repository

```bash
git clone https://github.com/<username>/satya.git

cd satya
```

---

## Create Virtual Environment

```bash
python -m venv venv

source venv/bin/activate

# Windows

venv\Scripts\activate
```

---

## Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Environment Variables

Create

```
.env
```

Example

```
DATABASE_URL=

GROQ_API_KEY=

HF_TOKEN=

POSTGRES_USER=

POSTGRES_PASSWORD=
```

---

## Start Database

```bash
docker compose up
```

---

## Start Backend

```bash
python app.py
```

---

## Start Frontend

```bash
npm install

npm run dev
```

---

# TECHNICAL IMPLEMENTATION

## MACHINE LEARNING

* Gradient Boosted Trees (LightGBM/XGBoost)
* Counterfactual Explanation Engine
* Conformal Prediction
* Feature Engineering Pipeline

---

## MULTIMODAL AI

* Product Identity Embeddings
* Image Understanding
* Vision-Language Attribute Extraction
* Semantic Similarity Retrieval

---

## VECTOR SEARCH

* pgvector
* Approximate Nearest Neighbor Search
* Cosine Similarity
* Product Identity Retrieval

---

## EVENT-DRIVEN PROCESSING

* Async Worker Queue
* Background Processing
* SSE Notifications
* Stateless API

---

# OPEN SOURCE ATTRIBUTION

| Library / Tool                                    | License            | Usage                              | Source                                                                                     |
| ------------------------------------------------- | ------------------ | ---------------------------------- | ------------------------------------------------------------------------------------------ |
| FastAPI                                           | MIT                | Backend API Framework              | [https://fastapi.tiangolo.com](https://fastapi.tiangolo.com)                               |
| PostgreSQL                                        | PostgreSQL License | Primary Database                   | [https://www.postgresql.org](https://www.postgresql.org)                                   |
| pgvector                                          | PostgreSQL License | Vector Similarity Search           | [https://github.com/pgvector/pgvector](https://github.com/pgvector/pgvector)               |
| SQLAlchemy                                        | MIT                | ORM                                | [https://www.sqlalchemy.org](https://www.sqlalchemy.org)                                   |
| Alembic                                           | MIT                | Database Migrations                | [https://alembic.sqlalchemy.org](https://alembic.sqlalchemy.org)                           |
| LightGBM                                          | MIT                | Return Risk Prediction             | [https://github.com/microsoft/LightGBM](https://github.com/microsoft/LightGBM)             |
| scikit-learn                                      | BSD-3-Clause       | Feature Engineering & ML Utilities | [https://scikit-learn.org](https://scikit-learn.org)                                       |
| NumPy                                             | BSD-3-Clause       | Numerical Computing                | [https://numpy.org](https://numpy.org)                                                     |
| Pandas                                            | BSD-3-Clause       | Data Processing                    | [https://pandas.pydata.org](https://pandas.pydata.org)                                     |
| Hugging Face Transformers                         | Apache 2.0         | Multimodal / NLP Models            | [https://github.com/huggingface/transformers](https://github.com/huggingface/transformers) |
| Sentence Transformers                             | Apache 2.0         | Text Embeddings                    | [https://www.sbert.net](https://www.sbert.net)                                             |
| OpenCLIP / SigLIP *(depending on implementation)* | MIT / Apache 2.0   | Image Embeddings                   | [https://github.com/mlfoundations/open_clip](https://github.com/mlfoundations/open_clip)   |
| PyTorch                                           | BSD-style          | Deep Learning Backend              | [https://pytorch.org](https://pytorch.org)                                                 |
| OpenCV                                            | Apache 2.0         | Image Processing                   | [https://opencv.org](https://opencv.org)                                                   |
| PaddleOCR *(optional)*                            | Apache 2.0         | OCR & Text Extraction              | [https://github.com/PaddlePaddle/PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR)     |
| Uvicorn                                           | BSD-3-Clause       | ASGI Server                        | [https://www.uvicorn.org](https://www.uvicorn.org)                                         |
| Docker                                            | Apache 2.0         | Containerization                   | [https://www.docker.com](https://www.docker.com)                                           |
| Redis *(optional)*                                | BSD-3-Clause       | Caching & Queue                    | [https://redis.io](https://redis.io)                                                       |
| Pydantic                                          | MIT                | Data Validation                    | [https://docs.pydantic.dev](https://docs.pydantic.dev)                                     |


---

# FUTURE ENHANCEMENTS

* Fully multimodal retrieval using image + text embeddings
* Dedicated vector database (Qdrant) for large-scale similarity search
* Kubernetes deployment with KEDA-based autoscaling
* Active learning from post-purchase outcomes
* Real-time seller feedback analytics
* Multi-language voice-based seller onboarding
* Automated catalog enrichment
* Batch catalog validation for enterprise sellers
* Integration with e-commerce marketplaces

---

# LICENSE

This project is developed for research, educational, and prototype purposes. Third-party libraries are used under their respective open-source licenses. See the `LICENSE` file for complete details.

---

# CREDITS

* Inspired by modern AI-powered recommendation and catalog intelligence systems.
* Built using open-source machine learning, computer vision, and vector search technologies.
* Developed as a prototype for **Meesho ScriptedByHer**, demonstrating how Agentic AI can reduce customer expectation mismatch and improve seller catalog quality.

