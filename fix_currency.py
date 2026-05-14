# fix_currency.py
import os

files = ["admin_dashboard.py", "sales.py", "inventory.py"]

for filename in files:
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            content = f.read()
        content = content.replace("₹", "Ksh ")
        with open(filename, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Updated: {filename}")

print("Done! All prices now show Ksh.")