import pandas as pd
import numpy as np

# Create 12 months data
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

data = {
    "Month": months,
    # Payroll: Base + New hires in Q2
    "Payroll_Eng": [45000, 45000, 45000, 60000, 60000, 60000, 75000, 75000, 75000, 75000, 75000, 75000],
    "Payroll_Sales": [20000, 20000, 25000, 25000, 30000, 30000, 35000, 40000, 40000, 45000, 50000, 50000],
    "Payroll_Exec": [30000] * 12,
    
    # OpEx: Variable
    "Marketing_Ads": [5000, 6000, 8000, 12000, 15000, 12000, 10000, 15000, 20000, 25000, 30000, 10000],
    "Marketing_Events": [0, 0, 15000, 0, 0, 5000, 0, 0, 20000, 0, 0, 0], # Lump sums
    
    # COGS / Infrastructure (Scaling with growth)
    "AWS_Servers": [2000, 2200, 2400, 2800, 3200, 3600, 4100, 4600, 5200, 5800, 6500, 7200],
    
    # G&A
    "Office_Rent": [4000] * 12,
    "Legal_Professional": [1000, 1000, 5000, 1000, 1000, 1000, 1000, 8000, 1000, 1000, 1000, 1000], # One-offs
    "Software_SaaS": [3000, 3000, 3200, 3200, 3500, 3500, 3800, 3800, 4000, 4000, 4500, 4500],
    "Travel": [1500, 2000, 5000, 3000, 3000, 4000, 2000, 2000, 6000, 3000, 2000, 1000]
}

df = pd.DataFrame(data)
df.to_csv("complex_startup_expenses.csv", index=False)
print("✅ File 'complex_startup_expenses.csv' created.")