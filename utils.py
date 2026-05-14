from datetime import datetime

def generate_sale_id():
    return "SALE" + datetime.now().strftime("%Y%m%d%H%M%S")