# Security Metrics and Benchmarking Analytics Platform for Enterprise Risk Assessment
---

## Problem Statement

Many organisations face a fundamental resource allocation dilemma: with limited security resources and an ever-expanding threat landscape, it is increasingly difficult to determine which assets and vulnerabilities should be addressed first to achieve the greatest reduction in cyber risk.  

This challenge is compounded by:
- Scattered and inconsistent security metrics  
- Absence of meaningful industry benchmarks  
- Backward-looking assessments  
- Constant emergence of new vulnerabilities across the IT estate

Anchored in the banking sector, where cybersecurity is operationally and regulatorily critical, the solution integrates standardised cybersecurity metrics, industry benchmarking with time-series forecasting and a graph-based risk assessment model within a unified web application.

---

## Demo Walkthrough
[Click here to view the demo walkthrough!](https://drive.google.com/file/d/1PB0nDG67UW-PD6TcQX1r6xvFF-4MNc5Z/view?usp=sharing)

---

## Tech Stack
- **Frontend:** Next.js + React 
- **UI Library:** Ant Design v5
- **Backend:** FastAPI 
- **Database:** MongoDB Atlas

---

## Environment Variables

### Frontend 

#### Description of frontend `.env` variables:
   - **`NEXT_PUBLIC_API_BASE_URL`**: Base URL of the backend API.
   - **`NEXT_PUBLIC_VITE_ENV`**: Environment of project, currently set at Development for local hosting.

#### Create .env for Frontend
A environment variables templates for frontend is provided in the `env.frontend` file provided in the submission zip. 

1. Create a `.env` file in `/frontend`, e.g `/frontend/.env`
2. Add the required environment variables according to `env.frontend` over into the `.env` file.

### Backend 

#### Description of backend `.env` variables:

  - **`MONGODB_USERNAME_DEV`**: Username for connecting to the development MongoDB database.
  - **`MONGODB_PASSWORD_DEV`**: Password for the development MongoDB database.
  - **`DATABASE_NAME`**: Name of the MongoDB database used by the application.
  - **`ENV`**: Runtime environment of the backend 
  - **`CVE_API_KEY`**: API key used for querying CVE vulnerability data from external sources.
  - **`JWT_SECRET_KEY`**: Secret key used to sign and verify JWT authentication tokens.
  - **`ALGORITHM`**: Cryptographic algorithm used for JWT encoding
  - **`TOKEN_EXPIRY_MINUTES`**: Duration (in minutes) before an access token expires.
  - **`REFRESH_TTL_DAYS`**: Validity period (in days) of a refresh token.
  - **`SMTP_HOST`**: SMTP email server host used for sending emails.
  - **`SMTP_PORT`**: Port for the SMTP server 
  - **`SMTP_USERNAME`**: Username or email used for SMTP authentication.
  - **`SMTP_PASSWORD`**: Password or app-specific key used for SMTP authentication.
  - **`MAIL_FROM`**: Default sender email address for outgoing system emails.
  - **`MAIL_FROM_NAME`**: Display name shown as the sender for outgoing emails.
  - **`FRONTEND_BASE_URL`**: Base URL of the frontend application, used for callbacks such as password reset links and verification links.

#### Create .env for Backend
A environment variables templates for backend is provided in the `env.backend` file provided in the submission zip. 

1. Create a `.env` file in `/backend`, e.g `/backend/.env`
2. Add the required environment variables according to `env.backend` over into the `.env` file.

---

## Setup

### Frontend 
### Working Directory
Ensure that your current working directory is /frontend

1. Ensure **Node.js** is installed in your device and install dependencies :

```bash
npm install
```

2. Run development server:

```bash
npm run dev
```

3. The frontend should be running on [http://localhost:3000](http://localhost:3000).

### Backend 
### Working Directory
Ensure that your current working directory is /backend

1. Create a virtual enviroment :

**Mac**
```bash
python3 -m venv venv
source venv/bin/activate   
```

**Windows**
```bash
python3 -m venv venv
venv\Scripts\activate
```

2. Install the required dependencies :

Install the required packages from `requirements.txt`
```bash
pip install -r requirements.txt
```

3. Running the backend app
   
Run the FastAPI application using Uvicorn:
```bash
uvicorn app.main:app --host 0.0.0.0 --port 4000 --reload
```
- `app.main:app` : Specifies the FastAPI app instance located in app/main.py.
- `--host 0.0.0.0` : Makes the application accessible on all network interfaces (i.e., allows external access).
- `--port 4000` : Specifies the port to run the application on (4000 in this case).
- `--reload` : This option enables live reloading, so you don’t have to restart the server manually after making changes to the code.

4. Once the server is running, you should be able to access it via: http://localhost:4000 (locally)
---

## Core Features

### 1. Security Posture Score

The Security Posture Score card on the dashboard provides a single, research-backed indicator that quantifies an organisation’s overall cyber resilience, addressing the difficulty of interpreting numerous, scattered cybersecurity metrics collectively.  

Key characteristics:

- Score out of **100** with an associated **grade tier** (e.g. Excellent, Strong, Moderate, Developing, Significant Deviation).  
- Based on the **most recent month** of uploaded metrics, with a short narrative summary of the organisation’s current state.  
- Shows **month-over-month percentage change**, allowing users to quickly see whether resilience has improved or declined.  
- Underpinned by a theoretical resilience framework and mapping of operational metrics to resilience objectives, with detailed methodology documented in the report’s scoring section.

The score is used by roles such as cybersecurity managers and heads of cyber defence to track resilience trends, tailor objective weights to risk appetite and communicate performance to non-technical stakeholders through an intuitive A–F grade scale.

---

### 2. Metrics Benchmarking & Forecasting

The benchmarking module enables banks to compare their cybersecurity metrics against peers and understand both historical and forecasted performance.

Key characteristics:

- **Standardised metrics:** Benchmarks are based on 9 operational metrics covering different stages of the cybersecurity lifecycle, such as mean time to detect, mean time to patch.  
- **Industry benchmarking:** Companies are benchmarked against the overall industry average (for this prototype, major banks in Singapore), with future extensions allowing more sophisticated peer selection by size or segment.
- **Related components:**
   -    Latest month's cybersecurity metrics performance
   -    Cybersecurity metrics trend and forecast graph (with time-series forecasting models employed)
- **Time-series forecasting:**  
  - SARIMA models for **continuous** metrics  
  - Negative Binomial - INGARCH for **security incident count** metric
  - Forecast horizon of up to **6 months**, providing a forward-looking view of operational risk.

These insights support use cases such as audit preparation, budget justification and early identification of deteriorating metrics before they breach risk thresholds. 

---

### 3. Graph-Based Risk Assessment

The graph-based risk assessment module is inspired by the [VulRG: Multi-level explainable vulnerability patch ranking for complex systems using graphs](https://arxiv.org/abs/2502.11143) framework and focuses on network-aware risk aggregation at both asset and system levels for prioritisation of remediation efforts. 

Key characteristics:

- **Network Aware System and Asset Risk aggregation:**  
  - Aggregates vulnerability risks to asset level and further to system level, accounting for network dependencies so that highly connected or critical assets are prioritised.  
- **User interface:**  
  - Dashboard widgets summarising the number of open vulnerabilities by severity and highlighting top at-risk assets.
  - Interactive asset and vulnerability tables with search, filters, sortable columns, expandable rows for detailed context, and adjustable risk-weight controls for drilling into high-risk nodes.
- **Outcome:** Highlights impacted high-risk assets and critical vulnerabilities tailored to the organisation’s unique infrastructure, enabling data-driven remediation instead of manual guesswork.

---

## Additional Feature: File Upload & Data Validation Flows

The platform includes a structured file upload and validation pipeline for three key data files: metrics, infrastructure network and vulnerabilities. For each file upload, if there are validation errors present, they are all consolidated and displayed to users.

### Metrics Upload & Validation
- File Uploaded: Metrics File _(Remark: The web application supports monthly metrics data upload.)_
- Validation:
   - Validates file structure: required columns, data types, metric logical consistency and no missing month in uploaded data before persisting records.
 - Web App Components to Render:
   1. Security Posture Score
   2. Metrics Benchmarking & Forecasting

### Infrastructure Network Upload & Validation
- Files Uploaded:
   1. Assets File
   2. Asset Dependencies File
   3. Components File
   4. Component Dependencies File
   5. Vulnerabilities File
- Captures the data required for graph-based risk asssessment
- Validation:
  - Performs referential checks to ensure that relationships between entities are valid and consistent.
- Web App Components to Render:
   1. Graph-Based Risk Assessment components
 
### Vulnerability Upload
- File Uploaded: Vulnerabilities File
- Validation:
   - Validates that each `cve_id` exists in the National Vulnerability Database (NVD) and that referenced components appear in the latest infrastructure upload.
- Web App Components to Render:
  1. Graph-Based Risk Assessment components
---
