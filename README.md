# 🛒 E-Commerce Revenue Intelligence

> A premium Power BI analytics platform analyzing 110,000+ real Brazilian e-commerce transactions — featuring RFM Customer Segmentation, Cohort Retention Analysis, Customer Lifetime Value, Revenue Waterfall Chart, and Geographic Intelligence across 4 interactive pages.

---

## 📸 Dashboard Preview

### Page 1 — Executive Revenue Overview
![Revenue](screenshots/revenue.png)

### Page 2 — Customer Intelligence
![Customers](screenshots/customers.png)

### Page 3 — Retention & Cohort Analysis
![Retention](screenshots/retention.png)

### Page 4 — Product Performance
![Products](screenshots/products.png)

---

## 🎯 Project Objective

Build an end-to-end e-commerce intelligence platform to:
- Track revenue trends, waterfall analysis, and profitability
- Segment customers using RFM methodology (Python + Power BI)
- Analyze customer retention through Cohort Analysis
- Calculate Customer Lifetime Value (CLV) per segment
- Identify top and bottom performing product categories
- Visualize geographic revenue distribution across Brazil

---

## 🔍 Key Insights

| Insight | Finding |
|---|---|
| 💰 Total Revenue | **$15.42M** across all categories |
| 🛒 Total Orders | **96,000+** unique orders |
| 👥 Total Customers | **93,000+** unique customers |
| 📊 Avg Order Value | **$159.83** |
| 📈 Profit Margin | **34.30%** overall |
| 🏆 Top Category | Health & Beauty — highest revenue |
| 🥇 Champions CLV | **$350+** avg lifetime value |
| ⚠️ At Risk Customers | **11,150** customers need re-engagement |
| 📉 Retention Drop | 80%+ churn after Month 1 |

---

## 🐍 Python — RFM Segmentation Engine

The RFM analysis was built entirely in Python before loading into Power BI:

```python
# RFM Scoring
rfm_base['R_Score'] = pd.qcut(rfm_base['Recency'], 5, labels=[5,4,3,2,1])
rfm_base['F_Score'] = pd.qcut(rfm_base['Frequency'].rank(method='first'), 5, labels=[1,2,3,4,5])
rfm_base['M_Score'] = pd.qcut(rfm_base['Monetary'], 5, labels=[1,2,3,4,5])

# Segment Assignment
def rfm_segment(row):
    if r >= 4 and f >= 4 and m >= 4: return 'Champions'
    elif r >= 3 and f >= 3: return 'Loyal Customers'
    elif r >= 4 and f <= 2: return 'New Customers'
    elif r <= 2 and f >= 3 and m >= 3: return 'Cannot Lose Them'
    elif r <= 2 and f <= 2: return 'Hibernating'
    ...
```

**RFM Segments:**
| Segment | Count | Avg CLV |
|---|---|---|
| Loyal Customers | 27,336 | $160 |
| Hibernating | 14,986 | $170 |
| New Customers | 14,984 | $165 |
| At Risk | 11,150 | $185 |
| Champions | 6,449 | $350+ |
| Cannot Lose Them | 6,278 | $260 |

---

## 🗂️ Data Model — Star Schema

```
                    ┌─────────────────┐
                    │   dim_date      │
                    │ (DateKey, Year, │
                    │  Month, Quarter)│
                    └────────┬────────┘
                             │
          ┌──────────────────┼──────────────────┐
          │                  │                  │
┌─────────┴────────┐         │        ┌─────────┴────────┐
│   fact_sales     │         │        │   fact_cohort    │
│ (Revenue, Cost,  │         │        │ (RetentionRate,  │
│  Profit, Orders) │         │        │  CohortMonth)    │
└────────┬─────────┘         │        └──────────────────┘
         │                   │
    ┌────┴────┐               │
    │         │               │
┌───┴──────┐ ┌┴──────────┐ ┌─┴──────────┐
│   Dim    │ │    Dim     │ │    Dim     │
│ Customer │ │  Product   │ │ Geography  │
│ + RFM    │ │ (Category) │ │ (States)   │
└──────────┘ └───────────┘ └────────────┘
```

---

## 🛠️ Tech Stack

| Tool | Usage |
|---|---|
| **PostgreSQL** | Data storage & Star Schema |
| **Power BI Desktop** | Dashboard & 4-page report |
| **Python** | RFM segmentation, CLV, Cohort analysis |
| **pandas / numpy** | Data transformation |
| **scikit-learn** | Customer segmentation support |
| **DAX** | Revenue, Profit, CLV measures |

---

## 📁 Project Structure

```
ecommerce-revenue-intelligence/
│
├── data/
│   ├── raw/                          # Original Olist CSV files
│   └── output/
│       ├── Fact_Sales.csv            # 110,197 rows
│       ├── Fact_Cohort.csv           # 219 cohort records
│       ├── Dim_Customer.csv          # 93,358 customers + RFM
│       ├── Dim_Product.csv           # 32,951 products
│       ├── Dim_Date.csv              # 1,096 days
│       └── Dim_Geography.csv         # 27 Brazilian states
│
├── python/
│   └── build_ecommerce_data.py       # Full ETL + RFM + Cohort pipeline
│
├── dashboard/
│   └── ecommerce-intelligence.pbix   # Power BI file
│
├── screenshots/
│   ├── revenue.png
│   ├── customers.png
│   ├── retention.png
│   └── products.png
│
└── README.md
```

---

## ⚙️ How to Run

### 1. Install Python Dependencies

```bash
pip install pandas numpy scikit-learn
```

### 2. Run ETL Pipeline

```bash
python build_ecommerce_data.py
```

### 3. Setup PostgreSQL

```bash
psql -U postgres -c "CREATE DATABASE ecommerce_intelligence;"
psql -U postgres -d ecommerce_intelligence < schema.sql
```

### 4. Import Data

```bash
psql -U postgres -d ecommerce_intelligence -c "\COPY fact_sales FROM 'output/Fact_Sales.csv' DELIMITER ',' CSV HEADER;"
psql -U postgres -d ecommerce_intelligence -c "\COPY dim_customer FROM 'output/Dim_Customer.csv' DELIMITER ',' CSV HEADER;"
# ... repeat for all tables
```

### 5. Open Power BI

- Open `ecommerce-intelligence.pbix`
- Update PostgreSQL connection to your server

---

## 📊 DAX Measures

```dax
-- Total Revenue
Total Revenue = SUM('public fact_sales'[TotalRevenue])

-- Avg Order Value
Avg Order Value =
VAR AOV = DIVIDE([Total Revenue], [Total Orders], 0)
RETURN ROUND(AOV, 2)

-- Profit Margin
Profit Margin % =
VAR Margin = DIVIDE([Gross Profit], [Total Revenue], 0)
RETURN ROUND(Margin, 4)

-- Avg Customer Lifetime Value
Avg CLV =
VAR AvgCLV = AVERAGE('public dim_customer'[CLV])
RETURN ROUND(AvgCLV, 2)
```

---

## 📈 Dashboard Features

**Page 1 — Executive Revenue Overview:**
- 5 KPI Cards (Revenue, Orders, Customers, AOV, Margin)
- Revenue trend line chart (Jan → Dec)
- Revenue by category (Top 10)
- Revenue Waterfall Chart (monthly breakdown)

**Page 2 — Customer Intelligence:**
- RFM Segments Treemap (8 segments)
- Geographic Map (Brazil states bubble map)
- CLV by Segment bar chart

**Page 3 — Retention & Cohort:**
- Cohort Retention Matrix with Heatmap (Conditional Formatting)
- Customer Retention Drop-off Curve

**Page 4 — Product Performance:**
- Top categories by revenue
- Profit margin by category
- Orders distribution (Donut Chart)

**Navigation Bar** — 4 bookmark buttons for seamless navigation

---

## 📦 Dataset

- **Source:** [Brazilian E-Commerce Public Dataset by Olist — Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
- **Size:** 100,000+ real orders (2016–2018)
- **Coverage:** 27 Brazilian states
- **Tables:** 9 raw files → 6 processed tables

---

## 💡 Business Recommendations

1. **Re-engage At Risk segment** (11,150 customers) — targeted discount campaign
2. **Protect Champions** (6,449 customers) — loyalty program with exclusive benefits
3. **Health & Beauty** — top revenue category, increase inventory investment
4. **Month 1 retention crisis** — 80%+ churn after first purchase, improve onboarding
5. **São Paulo concentration** — largest bubble on map, optimize logistics there first

---

## 👤 Author

**Wagih Emad (Goose)**
BI Developer | Data Analyst
> *Transforming raw data into actionable business intelligence.*
