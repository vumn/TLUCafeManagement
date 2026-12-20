-- =====================================================================
-- KHỞI TẠO CSDL MYSQL: canteen_manager_db (TLU Cafe)
-- =====================================================================
DROP DATABASE IF EXISTS tlucafe_db;
DROP DATABASE IF EXISTS canteen_manager_db;

CREATE DATABASE canteen_manager_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE canteen_manager_db;

-- 1. Bảng người dùng / nhân viên
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    role ENUM('Admin', 'Staff') NOT NULL DEFAULT 'Staff',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATE NOT NULL DEFAULT (CURRENT_DATE)
) ENGINE=InnoDB;

-- 2. Bảng danh mục món ăn
CREATE TABLE categories (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- 3. Bảng món ăn
CREATE TABLE products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    product_name VARCHAR(150) NOT NULL,
    category_id INT NOT NULL,
    price BIGINT NOT NULL DEFAULT 0,
    is_available TINYINT(1) NOT NULL DEFAULT 1,
    image_path VARCHAR(500) DEFAULT NULL,
    is_deleted TINYINT(1) NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_products_category
        FOREIGN KEY (category_id) REFERENCES categories(category_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

-- 4. Bảng đơn hàng
CREATE TABLE orders (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    order_code VARCHAR(20) NOT NULL UNIQUE,
    user_id INT DEFAULT NULL,
    payment_method ENUM('QR', 'Tiền mặt') NOT NULL DEFAULT 'QR',
    total_amount BIGINT NOT NULL DEFAULT 0,
    status ENUM('Chờ thanh toán', 'Đã thanh toán', 'Đã hủy') NOT NULL DEFAULT 'Chờ thanh toán',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_orders_created_at (created_at),
    INDEX idx_orders_status (status),
    CONSTRAINT fk_orders_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB;

-- 5. Bảng chi tiết đơn hàng
CREATE TABLE order_items (
    item_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    product_id INT DEFAULT NULL,
    product_name_snapshot VARCHAR(150) NOT NULL,
    quantity INT NOT NULL,
    unit_price BIGINT NOT NULL,
    CONSTRAINT fk_items_order
        FOREIGN KEY (order_id) REFERENCES orders(order_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_items_product
        FOREIGN KEY (product_id) REFERENCES products(product_id)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB;

-- =====================================================================
-- TÀI KHOẢN KHỞI TẠO (Mật khẩu: 123456)
-- =====================================================================
INSERT INTO users (username, password, full_name, role, is_active) VALUES
('admin', SHA2('123456', 256), 'Nguyễn Minh Vũ', 'Admin', 1),
('staff', SHA2('123456', 256), 'Thanh Long',     'Staff', 1);
