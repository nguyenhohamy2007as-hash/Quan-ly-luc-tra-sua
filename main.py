import csv
import io
import json
import os
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "store_data.json")

DEFAULT_STATE = {
    "categories": [
        {"id": 1, "name": "Lục trà", "description": "Các dòng lục trà thanh mát chủ đạo"},
        {"id": 2, "name": "Lục trà sữa", "description": "Lục trà kết hợp sữa tươi hoặc sữa béo"},
        {"id": 3, "name": "Topping", "description": "Topping ăn kèm cho lục trà và lục trà sữa"},
    ],
    "drinks": [
        {
            "id": 1, "category_id": 1, "category_name": "Lục trà",
            "name": "Lục trà đào miếng", "base_price": 32000.0, "is_available": True,
            "sizes": [{"size_code": "M", "price_delta": 0.0}, {"size_code": "L", "price_delta": 6000.0}],
        },
        {
            "id": 2, "category_id": 2, "category_name": "Lục trà sữa",
            "name": "Lục trà sữa truyền thống", "base_price": 35000.0, "is_available": True,
            "sizes": [{"size_code": "M", "price_delta": 0.0}, {"size_code": "L", "price_delta": 6000.0}],
        },
    ],
    "toppings": [
        {
            "id": 3, "category_id": 3, "category_name": "Topping",
            "name": "Trân châu trắng", "base_price": 7000.0, "is_available": True,
            "sizes": [{"size_code": "M", "price_delta": 0.0}],
        }
    ],
    "ingredients": [
        {"id": 1, "name": "Lục trà lài/xanh", "unit": "g", "stock_quantity": 2000.0, "min_threshold": 300.0},
        {"id": 2, "name": "Đào miếng ngâm", "unit": "g", "stock_quantity": 1500.0, "min_threshold": 250.0},
        {"id": 3, "name": "Sữa tươi / kem béo", "unit": "ml", "stock_quantity": 3000.0, "min_threshold": 500.0},
        {"id": 4, "name": "Trân châu trắng", "unit": "g", "stock_quantity": 1200.0, "min_threshold": 200.0},
    ],
    "recipes": {
        "1:M": [[1, 15.0], [2, 40.0]],
        "1:L": [[1, 20.0], [2, 60.0]],
        "2:M": [[1, 15.0], [3, 120.0]],
        "2:L": [[1, 20.0], [3, 160.0]],
        "topping:3": [[4, 30.0]],
    },
    "orders": [],
    "stock_logs": [],
    "next_product_id": 4,
    "next_ingredient_id": 5,
}

def load_state():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        data.setdefault("stock_logs", [])
        return data
    save_state(DEFAULT_STATE)
    return json.loads(json.dumps(DEFAULT_STATE))

def save_state(state):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def add_stock_log(ing_id: int, ing_name: str, unit: str, delta: float, reason: str):
    STATE["stock_logs"].append({
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "ingredient_id": ing_id,
        "ingredient_name": ing_name,
        "unit": unit,
        "delta": round(delta, 2),
        "reason": reason,
    })

STATE = load_state()

app = FastAPI(title="Quản Lý Lục Trà Sữa API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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

class ProductCreateInput(BaseModel):
    category_id: int
    name: str
    base_price: float
    size_l_delta: float = 6000.0
    tea_grams_m: float = 15.0
    second_ing_id: Optional[int] = None
    second_qty_m: float = 0.0

class IngredientCreateInput(BaseModel):
    name: str
    unit: str
    stock_quantity: float
    min_threshold: float

@app.get("/")
def root():
    return {"status": "ok", "mode": "persistent_json_v2", "service": "Quản Lý Lục Trà Sữa"}

@app.get("/api/menu")
def get_menu():
    cat_map = {c["id"]: c["name"] for c in STATE["categories"]}
    drinks = [{**d, "category_name": cat_map.get(d["category_id"], "Khác")} for d in STATE["drinks"] if d.get("is_available", True)]
    toppings = [{**t, "category_name": cat_map.get(t["category_id"], "Topping")} for t in STATE["toppings"] if t.get("is_available", True)]
    return {"categories": STATE["categories"], "drinks": drinks, "toppings": toppings, "recipes": STATE["recipes"]}

@app.post("/api/menu/products")
def create_product(payload: ProductCreateInput):
    cat = next((c for c in STATE["categories"] if c["id"] == payload.category_id), None)
    if not cat:
        raise HTTPException(status_code=404, detail="Danh mục không tồn tại.")
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Tên món không được để trống.")
    pid = STATE["next_product_id"]
    STATE["next_product_id"] += 1
    is_topping = payload.category_id == 3
    item = {
        "id": pid,
        "category_id": payload.category_id,
        "category_name": cat["name"],
        "name": payload.name.strip(),
        "base_price": float(payload.base_price),
        "is_available": True,
        "sizes": [{"size_code": "M", "price_delta": 0.0}] if is_topping else [
            {"size_code": "M", "price_delta": 0.0},
            {"size_code": "L", "price_delta": float(payload.size_l_delta)},
        ],
    }
    if is_topping:
        STATE["toppings"].append(item)
        if payload.second_ing_id and payload.second_qty_m > 0:
            STATE["recipes"][f"topping:{pid}"] = [[payload.second_ing_id, float(payload.second_qty_m)]]
    else:
        STATE["drinks"].append(item)
        recipe_m = [[1, float(payload.tea_grams_m)]]
        recipe_l = [[1, round(float(payload.tea_grams_m) * 1.35, 2)]]
        if payload.second_ing_id and payload.second_qty_m > 0:
            recipe_m.append([payload.second_ing_id, float(payload.second_qty_m)])
            recipe_l.append([payload.second_ing_id, round(float(payload.second_qty_m) * 1.35, 2)])
        STATE["recipes"][f"{pid}:M"] = recipe_m
        STATE["recipes"][f"{pid}:L"] = recipe_l
    save_state(STATE)
    return item

@app.get("/api/orders")
def list_orders():
    return list(reversed(STATE["orders"]))

@app.post("/api/orders")
def create_order(order: OrderCreateInput):
    if not order.items:
        raise HTTPException(status_code=400, detail="Đơn hàng phải có ít nhất 1 món.")
    drink_map = {d["id"]: d for d in STATE["drinks"]}
    top_map = {t["id"]: t for t in STATE["toppings"]}
    ing_map = {i["id"]: i for i in STATE["ingredients"]}

    needed_totals = {}
    subtotal = 0.0
    detailed_items = []

    for item in order.items:
        drink = drink_map.get(item.product_id)
        if not drink:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy món ID {item.product_id}")
        size_delta = next((s["price_delta"] for s in drink["sizes"] if s["size_code"] == item.size_code), 0.0)
        top_price_total = 0.0
        top_names = []
        for t in item.toppings:
            top = top_map.get(t.topping_id)
            if not top:
                raise HTTPException(status_code=404, detail=f"Không tìm thấy topping ID {t.topping_id}")
            top_price_total += float(top["base_price"]) * t.quantity
            top_names.append(f"{top['name']} x{t.quantity}")
            for ing_id, qty_need in STATE["recipes"].get(f"topping:{t.topping_id}", []):
                needed_totals[ing_id] = needed_totals.get(ing_id, 0.0) + float(qty_need) * t.quantity * item.quantity

        unit_price = float(drink["base_price"]) + float(size_delta) + top_price_total
        line_total = unit_price * item.quantity
        subtotal += line_total
        for ing_id, qty_need in STATE["recipes"].get(f"{item.product_id}:{item.size_code}", []):
            needed_totals[ing_id] = needed_totals.get(ing_id, 0.0) + float(qty_need) * item.quantity

        detailed_items.append({
            "name": drink["name"],
            "size_code": item.size_code,
            "sugar_level": item.sugar_level,
            "ice_level": item.ice_level,
            "quantity": item.quantity,
            "unit_price": unit_price,
            "line_total": line_total,
            "toppings": top_names,
            "note": item.note or "",
        })

    for ing_id, req_qty in needed_totals.items():
        ing = ing_map.get(ing_id)
        if ing and float(ing["stock_quantity"]) < req_qty:
            raise HTTPException(
                status_code=400,
                detail=f"Không đủ nguyên liệu '{ing['name']}' (cần {req_qty}{ing['unit']}, còn {ing['stock_quantity']}{ing['unit']})."
            )

    order_code = "LTS" + datetime.now().strftime("%Y%m%d%H%M%S%f")[-10:]
    for ing_id, req_qty in needed_totals.items():
        ing = ing_map.get(ing_id)
        if ing and req_qty > 0:
            ing["stock_quantity"] = round(float(ing["stock_quantity"]) - req_qty, 2)
            add_stock_log(ing["id"], ing["name"], ing["unit"], -req_qty, f"Bán đơn {order_code}")

    total_amount = max(0.0, subtotal - float(order.discount_amount))
    record = {
        "order_code": order_code,
        "cashier_id": order.cashier_id,
        "payment_method": order.payment_method,
        "subtotal": subtotal,
        "discount_amount": float(order.discount_amount),
        "total_amount": total_amount,
        "status": "PAID",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "items": detailed_items,
        "deducted": needed_totals,
    }
    STATE["orders"].append(record)
    save_state(STATE)
    return record

@app.post("/api/orders/{order_code}/cancel")
def cancel_order(order_code: str):
    ing_map = {i["id"]: i for i in STATE["ingredients"]}
    for o in STATE["orders"]:
        if o["order_code"] == order_code:
            if o["status"] == "CANCELLED":
                raise HTTPException(status_code=400, detail="Đơn hàng đã hủy trước đó.")
            o["status"] = "CANCELLED"
            for ing_id_str, qty in o.get("deducted", {}).items():
                ing = ing_map.get(int(ing_id_str))
                if ing and float(qty) > 0:
                    ing["stock_quantity"] = round(float(ing["stock_quantity"]) + float(qty), 2)
                    add_stock_log(ing["id"], ing["name"], ing["unit"], float(qty), f"Hoàn kho hủy đơn {order_code}")
            save_state(STATE)
            return o
    raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng.")

@app.get("/api/ingredients")
def list_ingredients():
    return [
        {**i, "is_low_stock": float(i["stock_quantity"]) <= float(i["min_threshold"])}
        for i in STATE["ingredients"]
    ]

@app.get("/api/ingredients/logs")
def list_stock_logs():
    return list(reversed(STATE["stock_logs"][-50:]))

@app.post("/api/ingredients")
def create_ingredient(payload: IngredientCreateInput):
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Tên nguyên liệu không được để trống.")
    iid = STATE["next_ingredient_id"]
    STATE["next_ingredient_id"] += 1
    item = {
        "id": iid,
        "name": payload.name.strip(),
        "unit": payload.unit.strip() or "g",
        "stock_quantity": float(payload.stock_quantity),
        "min_threshold": float(payload.min_threshold),
    }
    STATE["ingredients"].append(item)
    if item["stock_quantity"] > 0:
        add_stock_log(item["id"], item["name"], item["unit"], item["stock_quantity"], "Khởi tạo tồn đầu")
    save_state(STATE)
    return {**item, "is_low_stock": item["stock_quantity"] <= item["min_threshold"]}

@app.post("/api/ingredients/{ingredient_id}/restock")
def restock_ingredient(ingredient_id: int, payload: RestockInput):
    if payload.added_quantity <= 0:
        raise HTTPException(status_code=400, detail="Số lượng nhập phải lớn hơn 0.")
    for i in STATE["ingredients"]:
        if i["id"] == ingredient_id:
            qty = round(float(payload.added_quantity), 2)
            i["stock_quantity"] = round(float(i["stock_quantity"]) + qty, 2)
            add_stock_log(i["id"], i["name"], i["unit"], qty, "Nhập thêm kho")
            save_state(STATE)
            return {**i, "is_low_stock": float(i["stock_quantity"]) <= float(i["min_threshold"])}
    raise HTTPException(status_code=404, detail="Không tìm thấy nguyên liệu.")

@app.get("/api/reports/summary")
def get_summary():
    paid_orders = [o for o in STATE["orders"] if o.get("status") != "CANCELLED"]
    item_counts = {}
    by_payment = {}
    for o in paid_orders:
        pm = o.get("payment_method", "CASH")
        by_payment[pm] = round(by_payment.get(pm, 0.0) + float(o["total_amount"]), 2)
        for it in o.get("items", []):
            key = f"{it['name']} ({it['size_code']})"
            item_counts[key] = item_counts.get(key, 0) + int(it["quantity"])
    top_items = sorted([{"name": k, "quantity": v} for k, v in item_counts.items()], key=lambda x: x["quantity"], reverse=True)
    return {
        "total_orders": len(paid_orders),
        "total_revenue": sum(float(o["total_amount"]) for o in paid_orders),
        "by_payment": by_payment,
        "top_items": top_items,
    }

@app.get("/api/reports/export.csv")
def export_orders_csv():
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Ma_don", "Thoi_gian", "Thanh_toan", "Tam_tinh", "Giam_gia", "Tong_tien", "Trang_thai", "Chi_tiet_mon"])
    for o in reversed(STATE["orders"]):
        desc = " | ".join(
            f"{i['name']} ({i['size_code']}) x{i['quantity']}" + (f" [{', '.join(i['toppings'])}]" if i.get("toppings") else "")
            for i in o.get("items", [])
        )
        writer.writerow([
            o["order_code"], o["created_at"], o.get("payment_method", "CASH"),
            o["subtotal"], o["discount_amount"], o["total_amount"], o["status"], desc
        ])
    csv_bytes = ("\ufeff" + buf.getvalue()).encode("utf-8")
    return StreamingResponse(
        io.BytesIO(csv_bytes),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="bao_cao_luc_tra_sua.csv"'},
    )
