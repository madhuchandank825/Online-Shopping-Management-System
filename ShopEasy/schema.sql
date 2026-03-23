-- ============================================================
-- ONLINE SHOPPING MANAGEMENT SYSTEM - DATABASE SCHEMA
-- ============================================================

CREATE DATABASE IF NOT EXISTS shopping_db;
USE shopping_db;

-- Customers Table
CREATE TABLE customers (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    email       VARCHAR(150) UNIQUE NOT NULL,
    password    VARCHAR(255) NOT NULL,
    phone       VARCHAR(15),
    address     TEXT,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_email (email)
);

-- Categories (denormalized into products for simplicity)
-- Products Table
CREATE TABLE products (
    product_id     INT AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(200) NOT NULL,
    description    TEXT,
    price          DECIMAL(10,2) NOT NULL,
    category       VARCHAR(100) NOT NULL,
    stock_quantity INT DEFAULT 0,
    image_url      VARCHAR(300),
    created_at     DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_category (category),
    INDEX idx_price (price),
    INDEX idx_name (name)
);

-- Orders Table
CREATE TABLE orders (
    order_id         INT AUTO_INCREMENT PRIMARY KEY,
    customer_id      INT NOT NULL,
    total_amount     DECIMAL(10,2) NOT NULL,
    status           ENUM('Pending','Processing','Shipped','Delivered','Cancelled') DEFAULT 'Pending',
    shipping_address TEXT,
    order_date       DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE,
    INDEX idx_customer_id (customer_id),
    INDEX idx_status (status),
    INDEX idx_order_date (order_date)
);

-- Order Items Table
CREATE TABLE order_items (
    item_id    INT AUTO_INCREMENT PRIMARY KEY,
    order_id   INT NOT NULL,
    product_id INT NOT NULL,
    quantity   INT NOT NULL,
    price      DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (order_id)   REFERENCES orders(order_id)   ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(product_id),
    INDEX idx_order_id   (order_id),
    INDEX idx_product_id (product_id)
);

-- Reviews Table
CREATE TABLE reviews (
    review_id   INT AUTO_INCREMENT PRIMARY KEY,
    product_id  INT NOT NULL,
    customer_id INT NOT NULL,
    rating      TINYINT CHECK (rating BETWEEN 1 AND 5),
    comment     TEXT,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id)  REFERENCES products(product_id)  ON DELETE CASCADE,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE,
    INDEX idx_product_rating (product_id, rating)
);

-- ─────────────────────────────────────────────
-- SAMPLE DATA
-- ─────────────────────────────────────────────

INSERT INTO customers (name, email, password, phone, address) VALUES
('Alice Johnson',  'alice@example.com',  'alice123',  '9876543210', '12 MG Road, Bangalore'),
('Bob Smith',      'bob@example.com',    'bob123',    '9123456780', '45 Park Street, Mumbai'),
('Carol Williams', 'carol@example.com',  'carol123',  '9988776655', '78 Anna Salai, Chennai'),
('David Kumar',    'david@example.com',  'david123',  '9871234567', '33 Banjara Hills, Hyderabad');

INSERT INTO products (name, description, price, category, stock_quantity, image_url) VALUES
-- Electronics
('Samsung Galaxy S24',   'Latest Samsung flagship with AI features',         74999.00, 'Electronics', 50,  'https://via.placeholder.com/300x200?text=Galaxy+S24'),
('Apple iPhone 15',      '6.1-inch Super Retina XDR display',                79999.00, 'Electronics', 40,  'https://via.placeholder.com/300x200?text=iPhone+15'),
('Sony WH-1000XM5',      'Industry-leading noise cancelling headphones',      29999.00, 'Electronics', 100, 'https://via.placeholder.com/300x200?text=Sony+WH1000XM5'),
('Dell Inspiron 15',     '15.6-inch laptop, Intel i5, 16GB RAM',              65000.00, 'Electronics', 25,  'https://via.placeholder.com/300x200?text=Dell+Inspiron'),
('OnePlus 12',           'Snapdragon 8 Gen 3, 50MP camera',                   64999.00, 'Electronics', 60,  'https://via.placeholder.com/300x200?text=OnePlus+12'),
-- Clothing
('Nike Air Max 270',     'Comfortable running shoes with Air Max cushioning', 8999.00,  'Clothing',    200, 'https://via.placeholder.com/300x200?text=Nike+AirMax'),
('Levis 501 Jeans',      'Classic straight fit denim jeans',                  3499.00,  'Clothing',    150, 'https://via.placeholder.com/300x200?text=Levis+501'),
('Adidas T-Shirt',       'Dry-fit sportswear cotton blend',                   1299.00,  'Clothing',    300, 'https://via.placeholder.com/300x200?text=Adidas+Tshirt'),
-- Books
('Python Crash Course',  'A beginner-friendly Python programming guide',       599.00,  'Books',       500, 'https://via.placeholder.com/300x200?text=Python+Book'),
('Clean Code',           'Best practices for writing maintainable code',       799.00,  'Books',       300, 'https://via.placeholder.com/300x200?text=Clean+Code'),
('Database Concepts',    'Silberschatz 7th Edition DBMS textbook',            1200.00,  'Books',       200, 'https://via.placeholder.com/300x200?text=DBMS+Book'),
-- Home & Kitchen
('Prestige Mixer',       '750W mixer grinder with 3 stainless jars',          3299.00,  'Home',        80,  'https://via.placeholder.com/300x200?text=Mixer'),
('Philips Air Fryer',    '4.1L digital air fryer, 7 presets',                 7499.00,  'Home',        60,  'https://via.placeholder.com/300x200?text=AirFryer'),
('Instant Pot Duo',      '7-in-1 electric pressure cooker',                   8999.00,  'Home',        45,  'https://via.placeholder.com/300x200?text=InstantPot');

INSERT INTO orders (customer_id, total_amount, status, shipping_address) VALUES
(1, 74999.00, 'Delivered', '12 MG Road, Bangalore'),
(1, 9598.00,  'Shipped',   '12 MG Road, Bangalore'),
(2, 79999.00, 'Delivered', '45 Park Street, Mumbai'),
(3, 1998.00,  'Processing','78 Anna Salai, Chennai'),
(4, 65000.00, 'Pending',   '33 Banjara Hills, Hyderabad');

INSERT INTO order_items (order_id, product_id, quantity, price) VALUES
(1, 1, 1, 74999.00),
(2, 6, 1, 8999.00),
(2, 8, 1, 599.00),
(3, 2, 1, 79999.00),
(4, 9, 1, 599.00),
(4, 10, 1, 799.00),
(5, 4, 1, 65000.00);

INSERT INTO reviews (product_id, customer_id, rating, comment) VALUES
(1, 1, 5, 'Excellent phone! Great camera and battery life.'),
(2, 2, 4, 'Smooth performance, but a bit expensive.'),
(6, 1, 5, 'Very comfortable for long runs!'),
(9, 3, 5, 'Perfect for beginners. Highly recommend.'),
(4, 4, 4, 'Good laptop for work and study.'),
(3, 2, 5, 'Best noise cancelling headphones I have used.');

-- ─────────────────────────────────────────────
-- USEFUL VIEWS FOR REPORTS
-- ─────────────────────────────────────────────

CREATE OR REPLACE VIEW v_order_summary AS
SELECT 
    o.order_id,
    c.name AS customer_name,
    c.email,
    o.total_amount,
    o.status,
    o.order_date,
    COUNT(oi.item_id) AS total_items
FROM orders o
JOIN customers c   ON o.customer_id = c.customer_id
JOIN order_items oi ON o.order_id   = oi.order_id
GROUP BY o.order_id;

CREATE OR REPLACE VIEW v_product_sales AS
SELECT 
    p.product_id,
    p.name,
    p.category,
    p.price,
    p.stock_quantity,
    COALESCE(SUM(oi.quantity), 0) AS total_sold,
    COALESCE(AVG(r.rating), 0)    AS avg_rating
FROM products p
LEFT JOIN order_items oi ON p.product_id = oi.product_id
LEFT JOIN reviews r       ON p.product_id = r.product_id
GROUP BY p.product_id;

CREATE OR REPLACE VIEW v_monthly_revenue AS
SELECT 
    DATE_FORMAT(order_date, '%Y-%m') AS month,
    COUNT(*)                          AS total_orders,
    SUM(total_amount)                 AS revenue
FROM orders
WHERE status = 'Delivered'
GROUP BY month
ORDER BY month;
