# Smart Crop Advisor (Flask + ML + MongoDB)

Smart Crop Advisor is a farmer-friendly web application that recommends the most suitable crop based on environmental and soil conditions.

The system uses a machine learning model trained on `dataset.csv` with these input features:

- `N`
- `P`
- `K`
- `temperature`
- `humidity`
- `ph`
- `rainfall`

It also includes:

- Farmer registration/login
- Admin login and analytics dashboard
- MongoDB persistence for registrations, login history, and prediction records

---

## Features

### Farmer/User Panel
- Interactive hero section with animated elements
- "Our Services" demo section with static illustration and animated flow
- Registration and login flow
- Recommendation form (accessible after login)
- Prediction result with top recommendation and alternate likely crops

### Admin Panel
- Separate admin login
- Protected dashboard with:
  - Dataset summary stats
  - Crop distribution chart
  - Model comparison chart
  - Feature range chart (min/mean/max)

### Machine Learning
- Trains and compares:
  - Random Forest
  - Decision Tree
  - Naive Bayes
  - Linear Regression baseline
- Automatically selects and saves the best model by accuracy

---

## Project Structure

```text
crop_recommendation/
+-- app.py                   # Flask app (routes, auth flow, prediction API)
+-- train_model.py           # Model training + algorithm comparison
+-- dataset.csv              # Training dataset
+-- requirements.txt         # Python dependencies
+-- mongo_db.py              # MongoDB connection + collection helpers
+-- user_db.py               # User account operations on MongoDB
+-- model/
�   +-- best_model.joblib    # Saved trained model
�   +-- training_meta.json   # Training summary for admin dashboard
+-- templates/
�   +-- index.html
�   +-- user_login.html
�   +-- user_register.html
�   +-- admin_login.html
�   +-- admin_dashboard.html
+-- static/
    +-- css/style.css
    +-- js/app.js
    +-- js/admin.js
    +-- img/farm-demo.svg
```

---

## MongoDB Database Design

Database name: **`crop_recmd_proj`**

Collections:

1. **`u_reg`** (user registration data)
   - `first_name`
   - `middle_name`
   - `last_name`
   - `username` (unique)
   - `village`
   - `taluka`
   - `district`
   - `phone`
   - `password_hash`
   - `created_at`

2. **`u_log`** (login history)
   - `username`
   - `success`
   - `login_at`
   - `ip_address`
   - `user_agent`
   - `message` (optional)

3. **`crop_data`** (prediction records)
   - `N`, `P`, `K`, `temperature`, `humidity`, `ph`, `rainfall`
   - `label` (predicted crop)
   - `source`
   - `user_id`
   - `algorithm`
   - `saved_at`

---

## Setup Instructions

### 1) Clone / open project
Open this folder in Cursor/VS Code:

```bash
d:\stu_project\crop_recommendation
```

### 2) Create virtual environment (recommended)

```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3) Install dependencies

```bash
pip install -r requirements.txt
```

### 4) Configure MongoDB
By default, app uses:

- `MONGO_URI = mongodb://localhost:27017/`
- `MONGO_DB = crop_recmd_proj`

If needed, set environment variables:

```bash
set MONGO_URI=mongodb://localhost:27017/
set MONGO_DB=crop_recmd_proj
```

### 5) Train model

```bash
python train_model.py
```

This generates:

- `model/best_model.joblib`
- `model/training_meta.json`

### 6) Run Flask app

```bash
python app.py
```

Open: [http://127.0.0.1:5000](http://127.0.0.1:5000)

---

## Authentication

### Farmer Login
- Register first at `/register`
- Then login at `/login`
- Recommendation API is protected and requires farmer session

### Admin Login
- URL: `/admin/login`
- Default credentials:
  - Username: `admin`
  - Password: `Prachi@123`

---

## Main Routes

### Frontend Pages
- `/` : User landing page
- `/login` : Farmer login
- `/register` : Farmer registration
- `/admin/login` : Admin login
- `/admin` : Admin dashboard (protected)

### APIs
- `GET /api/summary` : Admin dataset summary (protected)
- `POST /api/predict` : Predict crop from input features (farmer login required)

---

## Example Prediction Request

```json
{
  "N": 90,
  "P": 42,
  "K": 43,
  "temperature": 24.5,
  "humidity": 82.0,
  "ph": 6.5,
  "rainfall": 200.0
}
```

---

## Notes

- Keep `FLASK_SECRET_KEY` set in production.
- Admin credentials are hardcoded for now; move them to environment variables for deployment.
- Validate model recommendations with local agricultural experts and real field conditions.

---

## Author

**Pranav Pawar**  
Contact: `9175371207`  
Email: `prachipol1207@gmail.com`
