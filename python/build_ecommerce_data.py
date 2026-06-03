import pandas as pd
import numpy as np
from datetime import datetime

path = '/Users/wagihemadwagih/Downloads/olist_customers_dataset/'
out = '/Users/wagihemadwagih/Downloads/olist_customers_dataset/output/'

import os
os.makedirs(out, exist_ok=True)

print("📂 Loading raw data...")

# Load files
customers = pd.read_csv(f'{path}olist_customers_dataset.csv')
orders = pd.read_csv(f'{path}olist_orders_dataset.csv')
order_items = pd.read_csv(f'{path}olist_order_items_dataset.csv')
payments = pd.read_csv(f'{path}olist_order_payments_dataset.csv')
products = pd.read_csv(f'{path}olist_products_dataset.csv')
sellers = pd.read_csv(f'{path}olist_sellers_dataset.csv')
reviews = pd.read_csv(f'{path}olist_order_reviews_dataset.csv')
translation = pd.read_csv(f'{path}product_category_name_translation.csv')
geo = pd.read_csv(f'{path}olist_geolocation_dataset.csv')

print("✅ Raw data loaded!")

# ============================================
# FACT_SALES
# ============================================
print("\n🔨 Building Fact_Sales...")

orders['order_purchase_timestamp'] = pd.to_datetime(orders['order_purchase_timestamp'])
orders_delivered = orders[orders['order_status'] == 'delivered'].copy()

fact = orders_delivered.merge(order_items, on='order_id', how='inner')
fact = fact.merge(payments.groupby('order_id')['payment_value'].sum().reset_index(), on='order_id', how='left')
fact = fact.merge(customers[['customer_id','customer_unique_id','customer_state','customer_city']], on='customer_id', how='left')
fact = fact.merge(products[['product_id','product_category_name']], on='product_id', how='left')
fact = fact.merge(translation, on='product_category_name', how='left')

fact['order_date'] = fact['order_purchase_timestamp'].dt.date
fact['year'] = fact['order_purchase_timestamp'].dt.year
fact['month'] = fact['order_purchase_timestamp'].dt.month
fact['date_key'] = fact['order_purchase_timestamp'].dt.strftime('%Y%m%d').astype(int)

fact['total_revenue'] = fact['price'] + fact['freight_value']
fact['order_cost'] = fact['price'] * 0.6
fact['gross_profit'] = fact['price'] - fact['order_cost']

fact_sales = fact[[
    'order_id', 'customer_unique_id', 'product_id', 'seller_id',
    'date_key', 'order_date', 'year', 'month',
    'price', 'freight_value', 'total_revenue',
    'order_cost', 'gross_profit',
    'product_category_name_english', 'customer_state', 'customer_city'
]].copy()

fact_sales.columns = [
    'OrderID', 'CustomerKey', 'ProductKey', 'SellerKey',
    'DateKey', 'OrderDate', 'Year', 'Month',
    'UnitPrice', 'ShippingCost', 'TotalRevenue',
    'OrderCost', 'GrossProfit',
    'Category', 'CustomerState', 'CustomerCity'
]

fact_sales = fact_sales.reset_index(drop=True)
fact_sales.index += 1
fact_sales.index.name = 'SalesKey'

fact_sales.to_csv(f'{out}Fact_Sales.csv')
print(f"✅ Fact_Sales: {len(fact_sales):,} rows")

# ============================================
# DIM_CUSTOMER + RFM
# ============================================
print("\n🔨 Building Dim_Customer with RFM...")

snapshot_date = orders_delivered['order_purchase_timestamp'].max() + pd.Timedelta(days=1)

rfm_base = fact.groupby('customer_unique_id').agg(
    LastPurchase=('order_purchase_timestamp', 'max'),
    Frequency=('order_id', 'nunique'),
    Monetary=('price', 'sum')
).reset_index()

rfm_base['Recency'] = (snapshot_date - rfm_base['LastPurchase']).dt.days

rfm_base['R_Score'] = pd.qcut(rfm_base['Recency'], 5, labels=[5,4,3,2,1]).astype(int)
rfm_base['F_Score'] = pd.qcut(rfm_base['Frequency'].rank(method='first'), 5, labels=[1,2,3,4,5]).astype(int)
rfm_base['M_Score'] = pd.qcut(rfm_base['Monetary'], 5, labels=[1,2,3,4,5]).astype(int)
rfm_base['RFM_Score'] = rfm_base['R_Score'] + rfm_base['F_Score'] + rfm_base['M_Score']

def rfm_segment(row):
    r, f, m = row['R_Score'], row['F_Score'], row['M_Score']
    if r >= 4 and f >= 4 and m >= 4:
        return 'Champions'
    elif r >= 3 and f >= 3:
        return 'Loyal Customers'
    elif r >= 4 and f <= 2:
        return 'New Customers'
    elif r >= 3 and f >= 2 and m >= 3:
        return 'Potential Loyalists'
    elif r == 2 and f >= 3:
        return 'At Risk'
    elif r <= 2 and f >= 3 and m >= 3:
        return 'Cannot Lose Them'
    elif r <= 2 and f <= 2:
        return 'Hibernating'
    else:
        return 'Need Attention'

rfm_base['RFM_Segment'] = rfm_base.apply(rfm_segment, axis=1)

avg_order = rfm_base['Monetary'] / rfm_base['Frequency']
rfm_base['CLV'] = (avg_order * rfm_base['Frequency'] * 12 * 0.1).round(2)

customer_info = customers[['customer_unique_id','customer_state','customer_city']].drop_duplicates('customer_unique_id')
dim_customer = rfm_base.merge(customer_info, on='customer_unique_id', how='left')

dim_customer = dim_customer[[
    'customer_unique_id', 'customer_state', 'customer_city',
    'Recency', 'Frequency', 'Monetary',
    'R_Score', 'F_Score', 'M_Score', 'RFM_Score',
    'RFM_Segment', 'CLV'
]]

dim_customer.columns = [
    'CustomerKey', 'State', 'City',
    'Recency_Days', 'Frequency', 'Monetary_Value',
    'R_Score', 'F_Score', 'M_Score', 'RFM_Score',
    'RFM_Segment', 'CLV'
]

dim_customer.to_csv(f'{out}Dim_Customer.csv', index=False)
print(f"✅ Dim_Customer: {len(dim_customer):,} rows")
print(f"   Segments: {dim_customer['RFM_Segment'].value_counts().to_dict()}")

# ============================================
# DIM_PRODUCT
# ============================================
print("\n🔨 Building Dim_Product...")

dim_product = products.merge(translation, on='product_category_name', how='left')
dim_product = dim_product[['product_id','product_category_name','product_category_name_english',
                            'product_weight_g','product_length_cm']].copy()
dim_product.columns = ['ProductKey','CategoryPT','Category','WeightG','LengthCM']
dim_product['Category'] = dim_product['Category'].fillna('Other')

dim_product.to_csv(f'{out}Dim_Product.csv', index=False)
print(f"✅ Dim_Product: {len(dim_product):,} rows")

# ============================================
# DIM_DATE
# ============================================
print("\n🔨 Building Dim_Date...")

dates = pd.date_range(start='2016-01-01', end='2018-12-31', freq='D')
dim_date = pd.DataFrame({
    'DateKey': dates.strftime('%Y%m%d').astype(int),
    'Date': dates,
    'Year': dates.year,
    'Quarter': dates.quarter,
    'Month': dates.month,
    'MonthName': dates.strftime('%B'),
    'MonthShort': dates.strftime('%b'),
    'Week': dates.isocalendar().week.astype(int),
    'DayOfWeek': dates.strftime('%A'),
    'YearMonth': dates.strftime('%Y-%m'),
    'IsWeekend': dates.dayofweek >= 5
})

dim_date.to_csv(f'{out}Dim_Date.csv', index=False)
print(f"✅ Dim_Date: {len(dim_date):,} rows")

# ============================================
# DIM_GEOGRAPHY
# ============================================
print("\n🔨 Building Dim_Geography...")

dim_geo = geo.groupby('geolocation_state').agg(
    Latitude=('geolocation_lat', 'mean'),
    Longitude=('geolocation_lng', 'mean'),
    City=('geolocation_city', 'first')
).reset_index()

dim_geo.columns = ['State', 'Latitude', 'Longitude', 'MainCity']

state_names = {
    'SP': 'São Paulo', 'RJ': 'Rio de Janeiro', 'MG': 'Minas Gerais',
    'RS': 'Rio Grande do Sul', 'PR': 'Paraná', 'SC': 'Santa Catarina',
    'BA': 'Bahia', 'GO': 'Goiás', 'ES': 'Espírito Santo', 'PE': 'Pernambuco',
    'CE': 'Ceará', 'PA': 'Pará', 'MT': 'Mato Grosso', 'MS': 'Mato Grosso do Sul',
    'DF': 'Distrito Federal', 'AM': 'Amazonas', 'MA': 'Maranhão',
    'RN': 'Rio Grande do Norte', 'PB': 'Paraíba', 'AL': 'Alagoas',
    'PI': 'Piauí', 'SE': 'Sergipe', 'RO': 'Rondônia', 'TO': 'Tocantins',
    'AC': 'Acre', 'AP': 'Amapá', 'RR': 'Roraima'
}
dim_geo['StateName'] = dim_geo['State'].map(state_names)

dim_geo.to_csv(f'{out}Dim_Geography.csv', index=False)
print(f"✅ Dim_Geography: {len(dim_geo):,} rows")

# ============================================
# COHORT TABLE
# ============================================
print("\n🔨 Building Cohort Table...")

orders_cohort = orders_delivered[['customer_id','order_purchase_timestamp']].copy()
orders_cohort = orders_cohort.merge(customers[['customer_id','customer_unique_id']], on='customer_id')
orders_cohort['OrderMonth'] = orders_cohort['order_purchase_timestamp'].dt.to_period('M')

first_purchase = orders_cohort.groupby('customer_unique_id')['OrderMonth'].min().reset_index()
first_purchase.columns = ['customer_unique_id', 'CohortMonth']

orders_cohort = orders_cohort.merge(first_purchase, on='customer_unique_id')
orders_cohort['CohortIndex'] = (orders_cohort['OrderMonth'] - orders_cohort['CohortMonth']).apply(lambda x: x.n)

cohort_data = orders_cohort.groupby(['CohortMonth','CohortIndex'])['customer_unique_id'].nunique().reset_index()
cohort_data.columns = ['CohortMonth', 'CohortIndex', 'CustomerCount']

cohort_sizes = cohort_data[cohort_data['CohortIndex'] == 0][['CohortMonth','CustomerCount']]
cohort_sizes.columns = ['CohortMonth', 'CohortSize']

cohort_data = cohort_data.merge(cohort_sizes, on='CohortMonth')
cohort_data['RetentionRate'] = (cohort_data['CustomerCount'] / cohort_data['CohortSize'] * 100).round(2)
cohort_data['CohortMonth'] = cohort_data['CohortMonth'].astype(str)

cohort_data.to_csv(f'{out}Fact_Cohort.csv', index=False)
print(f"✅ Fact_Cohort: {len(cohort_data):,} rows")

# ============================================
# SUMMARY
# ============================================
print("\n" + "="*50)
print("🎉 E-Commerce Dataset Ready!")
print("="*50)
print(f"📊 Fact_Sales:     {len(fact_sales):>8,} rows")
print(f"👥 Dim_Customer:   {len(dim_customer):>8,} rows")
print(f"📦 Dim_Product:    {len(dim_product):>8,} rows")
print(f"📅 Dim_Date:       {len(dim_date):>8,} rows")
print(f"🗺️  Dim_Geography:  {len(dim_geo):>8,} rows")
print(f"🔄 Fact_Cohort:    {len(cohort_data):>8,} rows")
print(f"\n📁 Output: {out}")
