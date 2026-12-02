CREATE DATABASE IF NOT EXISTS quan_ly_luc_tra_sua
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE quan_ly_luc_tra_sua;

-- 1. Người dùng & phân quyền
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    role ENUM('ADMIN', 'CASHIER', 'BARISTA') NOT NULL DEFAULT 'CASHIER',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Danh mục món (Lục trà, Trà sữa, Topping...)
CREATE TABLE categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    description VARCHAR(255)
);

-- 3. Sản phẩm / món & topping
CREATE TABLE products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category_id INT NOT NULL,
    name VARCHAR(120) NOT NULL,
    base_price DECIMAL(10, 2) NOT NULL,
    is_topping BOOLEAN NOT NULL DEFAULT FALSE,
    is_available BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_products_category FOREIGN KEY (category_id) REFERENCES categories(id)
);

-- 4. Giá theo size (M / L)
CREATE TABLE product_sizes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    size_code ENUM('M', 'L') NOT NULL,
    price_delta DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    UNIQUE KEY uq_product_size (product_id, size_code),
    CONSTRAINT fk_sizes_product FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
);

-- 5. Kho nguyên liệu
CREATE TABLE ingredients (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE,
    unit VARCHAR(20) NOT NULL, -- vd: ml, g, vien, ly
    stock_quantity DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    min_threshold DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 6. Định lượng nguyên liệu theo món & size
CREATE TABLE product_recipes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    size_code ENUM('M', 'L') NOT NULL DEFAULT 'M',
    ingredient_id INT NOT NULL,
    quantity_needed DECIMAL(10, 2) NOT NULL,
    UNIQUE KEY uq_recipe (product_id, size_code, ingredient_id),
    CONSTRAINT fk_recipe_product FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    CONSTRAINT fk_recipe_ingredient FOREIGN KEY (ingredient_id) REFERENCES ingredients(id)
);

-- 7. Đơn hàng / hóa đơn
CREATE TABLE orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_code VARCHAR(30) NOT NULL UNIQUE,
    cashier_id INT NOT NULL,
    order_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    subtotal DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    discount_amount DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    total_amount DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    payment_method ENUM('CASH', 'TRANSFER', 'CARD') NOT NULL DEFAULT 'CASH',
    status ENUM('PENDING', 'PREPARING', 'COMPLETED', 'CANCELLED') NOT NULL DEFAULT 'PENDING',
    CONSTRAINT fk_orders_cashier FOREIGN KEY (cashier_id) REFERENCES users(id)
);

-- 8. Chi tiết từng ly trong đơn hàng
CREATE TABLE order_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    size_code ENUM('M', 'L') NOT NULL DEFAULT 'M',
    sugar_level VARCHAR(20) NOT NULL DEFAULT '100%',
    ice_level VARCHAR(20) NOT NULL DEFAULT '100%',
    quantity INT NOT NULL DEFAULT 1,
    unit_price DECIMAL(10, 2) NOT NULL,
    note VARCHAR(255),
    CONSTRAINT fk_items_order FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    CONSTRAINT fk_items_product FOREIGN KEY (product_id) REFERENCES products(id)
);

-- 9. Topping đi kèm từng ly
CREATE TABLE order_item_toppings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_item_id INT NOT NULL,
    topping_product_id INT NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    unit_price DECIMAL(10, 2) NOT NULL,
    CONSTRAINT fk_item_toppings_item FOREIGN KEY (order_item_id) REFERENCES order_items(id) ON DELETE CASCADE,
    CONSTRAINT fk_item_toppings_topping FOREIGN KEY (topping_product_id) REFERENCES products(id)
);
