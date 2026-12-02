from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Quản Lý Lục Trà Sữa API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CATEGORIES = [
    {"id": 1, "name": "Lục trà", "description": "Các dòng lục trà thanh mát chủ đạo"},
    {"id": 2, "name": "Lục trà sữa", "description": "Lục trà kết hợp sữa"},
    {"id": 3, "name": "Topping", "description": "Topping ăn kèm"},
]

DRINKS = [
    {
        "id": 1, "category_id": 1, "category_name": "Lục trà",
        "name": "Lục trà đào miếng", "base_price": 32000.0,
        "sizes": [{"size_code": "M", "price_delta": 0.0}, {"size_code": "L", "price_delta": 6000.0}],
    },
    {
        "id": 2, "category_id": 2, "category_name": "Lục trà sữa",
        "name": "Lục trà sữa truyền thống", "base_price": 35000.0,
        "sizes": [{"size_code": "M", "price_delta": 0.0}, {"size_code": "L", "price_delta": 6000.0}],
    },
]

TOPPINGS = [
    {
        "id": 3, "category_id": 3, "category_name": "Topping",
        "name": "Trân châu trắng", "base_price": 7000.0,
        "sizes": [{"size_code": "M", "price_delta": 0.0}],
    }
]

INGREDIENTS = [
    {"id": 1, "name": "Lục trà lài/xanh", "unit": "g", "stock_quantity": 2000.0, "min_threshold": 300.0},
    {"id": 2, "name": "Đào miếng ngâm", "unit": "g", "stock_quantity": 1500.0, "min_threshold": 250.0},
    {"id": 3, "name": "Sữa tươi / kem béo", "unit": "ml", "stock_quantity": 3000.0, "min_threshold": 500.0},
    {"id": 4, "name": "Trân châu trắng", "unit": "g", "stock_quantity": 1200.0, "min_threshold": 200.0},
]

RECIPES = {
    (1, "M"): [(1, 15.0), (2, 40.0)],
    (1, "L"): [(1, 20.0), (2, 60.0)],
    (2, "M"): [(1, 15.0), (3, 120.0)],
    (2, "L"): [(1, 20.0), (3, 160.0)],
    3: [(4, 30.0)],
}

ORDERS = []

class ToppingInput(BaseModel):
    topping_id: int
    quantity: int = 1

class OrderItemInput(BaseModel):
    product_id: int
    size_code: str = "M"
    sugar_level: str = "100%"
    ice_level: str = "100%"
    quantity: int = 1
    note: Optional[str] = None
    toppings: List[ToppingInput] = []

class OrderCreateInput(BaseModel):
    cashier_id: int = 2
    payment_method: str = "CASH"
    discount_amount: float = 0.0
    items: List[OrderItemInput]

class RestockInput(BaseModel):
    added_quantity: float

@app.get("/")
def root():
    return {"status": "ok", "mode": "demo_memory", "service": "Quản Lý Lục Trà Sữa"}

@app.get("/api/menu")
def get_menu():
    return {"categories": CATEGORIES, "drinks": DRINKS, "toppings": TOPPINGS}

@app.post("/api/orders")
def create_order(order: OrderCreateInput):
    if not order.items:
        raise HTTPException(status_code=400, detail="Đơn hàng phải có ít nhất 1 món.")
    drink_map = {d["id"]: d for d in DRINKS}
    top_map = {t["id"]: t for t in TOPPINGS}
    ing_map = {i["id"]: i for i in INGREDIENTS}

    subtotal = 0.0
    for item in order.items:
        drink = drink_map.get(item.product_id)
        if not drink:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy món ID {item.product_id}")
        size_delta = next((s["price_delta"] for s in drink["sizes"] if s["size_code"] == item.size_code), 0.0)
        top_price_total = 0.0
        for t in item.toppings:
            top = top_map.get(t.topping_id)
            if not top:
                raise HTTPException(status_code=404, detail=f"Không tìm thấy topping ID {t.topping_id}")
            top_price_total += top["base_price"] * t.quantity
            for ing_id, qty_need in RECIPES.get(t.topping_id, []):
                ing_map[ing_id]["stock_quantity"] = max(0.0, round(ing_map[ing_id]["stock_quantity"] - qty_need * t.quantity * item.quantity, 2))
        unit_price = drink["base_price"] + size_delta + top_price_total
        subtotal += unit_price * item.quantity
        for ing_id, qty_need in RECIPES.get((item.product_id, item.size_code), []):
            ing_map[ing_id]["stock_quantity"] = max(0.0, round(ing_map[ing_id]["stock_quantity"] - qty_need * item.quantity, 2))

    total_amount = max(0.0, subtotal - float(order.discount_amount))
    order_code = "LTS" + datetime.now().strftime("%Y%m%d%H%M%S%f")[-10:]
    ORDERS.append({"order_code": order_code, "total_amount": total_amount})
    return {"order_code": order_code, "subtotal": subtotal, "total_amount": total_amount, "status": "PAID"}

@app.get("/api/ingredients")
def list_ingredients():
    return [
        {**i, "is_low_stock": i["stock_quantity"] <= i["min_threshold"]}
        for i in INGREDIENTS
    ]

@app.post("/api/ingredients/{ingredient_id}/restock")
def restock_ingredient(ingredient_id: int, payload: RestockInput):
    if payload.added_quantity <= 0:
        raise HTTPException(status_code=400, detail="Số lượng nhập phải lớn hơn 0.")
    for i in INGREDIENTS:
        if i["id"] == ingredient_id:
            i["stock_quantity"] = round(i["stock_quantity"] + payload.added_quantity, 2)
            return {**i, "is_low_stock": i["stock_quantity"] <= i["min_threshold"]}
    raise HTTPException(status_code=404, detail="Không tìm thấy nguyên liệu.")

@app.get("/api/reports/summary")
def get_summary():
    return {
        "total_orders": len(ORDERS),
        "total_revenue": sum(o["total_amount"] for o in ORDERS),
    }
