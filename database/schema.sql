-- =====================================================================
-- XÓA DATABASE CŨ VÀ KHỞI TẠO DATABASE MỚI: canteen_manager_db
-- =====================================================================
DROP DATABASE IF EXISTS tlucafe_db;
DROP DATABASE IF EXISTS canteen_manager_db;

CREATE DATABASE canteen_manager_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE canteen_manager_db;

-- 1. Bảng người dùng / nhân viên (Phục vụ LoginView, MainView, StaffView)
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    role ENUM('Admin', 'Staff') NOT NULL DEFAULT 'Staff',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATE NOT NULL DEFAULT (CURRENT_DATE)
) ENGINE=InnoDB;

-- 2. Bảng danh mục món ăn (Phục vụ PosView, ProductView)
CREATE TABLE categories (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- 3. Bảng món ăn (Phục vụ PosView, ProductView, ReportView)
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

-- 4. Bảng đơn hàng (Phục vụ PosView, OrdersView, ReportView)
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

-- 5. Bảng chi tiết đơn hàng (Phục vụ PosView, OrdersView, ReportView)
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
-- DỮ LIỆU KHỞI TẠO (SEED DATA)
-- Mật khẩu mặc định cho tất cả tài khoản mẫu: 123456 (SHA-256)
-- =====================================================================
INSERT INTO users (username, password, full_name, role, is_active, created_at) VALUES
('admin',      SHA2('123456', 256), 'Minh Trần',      'Admin', 1, '2026-09-01'),
('lan.nguyen', SHA2('123456', 256), 'Lan Nguyễn',     'Staff', 1, '2026-09-05'),
('hung.pham',  SHA2('123456', 256), 'Hùng Phạm',      'Staff', 1, '2026-09-12'),
('thu.le',     SHA2('123456', 256), 'Thu Lê',         'Staff', 0, '2026-09-20'),
('staff',      SHA2('123456', 256), 'Nguyễn Minh Vũ', 'Staff', 1, '2026-09-25');

INSERT INTO categories (category_name) VALUES
('Cơm'),
('Món nước'),
('Ăn vặt'),
('Đồ uống');

INSERT INTO products (product_name, category_id, price, is_available, image_path, is_deleted) VALUES
('Cơm gà xối mỡ',   1, 25000, 1, NULL, 0),
('Cơm sườn nướng',  1, 30000, 1, NULL, 0),
('Phở bò',          2, 30000, 1, NULL, 0),
('Bún chả',         2, 28000, 0, NULL, 0),
('Mì xào bò',       2, 32000, 1, NULL, 0),
('Bánh mì trứng',   3, 15000, 1, NULL, 0),
('Trà đào',         4, 18000, 1, NULL, 0),
('Nước cam ép',     4, 20000, 1, NULL, 0),
('Trà đá',          4, 10000, 1, NULL, 0);

-- Đơn hàng các ngày trước trong tháng hiện tại (để biểu đồ Báo cáo hiển thị trực quan)
INSERT INTO orders (order_code, user_id, payment_method, total_amount, status, created_at) VALUES
('DH000111', 2, 'QR',       145000, 'Đã thanh toán', DATE_SUB(CONCAT(CURDATE(), ' 10:15:00'), INTERVAL 18 DAY)),
('DH000112', 3, 'Tiền mặt', 120000, 'Đã thanh toán', DATE_SUB(CONCAT(CURDATE(), ' 11:20:00'), INTERVAL 15 DAY)),
('DH000113', 2, 'QR',       185000, 'Đã thanh toán', DATE_SUB(CONCAT(CURDATE(), ' 11:45:00'), INTERVAL 12 DAY)),
('DH000114', 4, 'QR',        96000, 'Đã thanh toán', DATE_SUB(CONCAT(CURDATE(), ' 12:05:00'), INTERVAL 10 DAY)),
('DH000115', 3, 'Tiền mặt', 160000, 'Đã thanh toán', DATE_SUB(CONCAT(CURDATE(), ' 11:30:00'), INTERVAL 8 DAY)),
('DH000116', 2, 'QR',       210000, 'Đã thanh toán', DATE_SUB(CONCAT(CURDATE(), ' 12:10:00'), INTERVAL 6 DAY)),
('DH000117', 3, 'QR',       135000, 'Đã thanh toán', DATE_SUB(CONCAT(CURDATE(), ' 11:50:00'), INTERVAL 4 DAY)),
('DH000118', 2, 'Tiền mặt', 175000, 'Đã thanh toán', DATE_SUB(CONCAT(CURDATE(), ' 12:15:00'), INTERVAL 3 DAY)),
('DH000119', 4, 'QR',       110000, 'Đã thanh toán', DATE_SUB(CONCAT(CURDATE(), ' 11:05:00'), INTERVAL 2 DAY)),
('DH000120', 2, 'QR',       195000, 'Đã thanh toán', DATE_SUB(CONCAT(CURDATE(), ' 12:25:00'), INTERVAL 1 DAY));

INSERT INTO order_items (order_id, product_id, product_name_snapshot, quantity, unit_price) VALUES
(1,  1, 'Cơm gà xối mỡ',  3, 25000),
(1,  3, 'Phở bò',         2, 30000),
(1,  9, 'Trà đá',         1, 10000),
(2,  2, 'Cơm sườn nướng', 3, 30000),
(2,  6, 'Bánh mì trứng',  2, 15000),
(3,  1, 'Cơm gà xối mỡ',  5, 25000),
(3,  3, 'Phở bò',         2, 30000),
(4,  5, 'Mì xào bò',      3, 32000),
(5,  1, 'Cơm gà xối mỡ',  4, 25000),
(5,  8, 'Nước cam ép',    3, 20000),
(6,  2, 'Cơm sườn nướng', 4, 30000),
(6,  7, 'Trà đào',        5, 18000),
(7,  3, 'Phở bò',         3, 30000),
(7,  6, 'Bánh mì trứng',  3, 15000),
(8,  1, 'Cơm gà xối mỡ',  5, 25000),
(8,  9, 'Trà đá',         5, 10000),
(9,  1, 'Cơm gà xối mỡ',  2, 25000),
(9,  2, 'Cơm sườn nướng', 2, 30000),
(10, 3, 'Phở bò',         4, 30000),
(10, 1, 'Cơm gà xối mỡ',  3, 25000);

-- Đơn hàng hôm nay (khớp màn Đơn hàng & Bán hàng QR DH000123)
INSERT INTO orders (order_code, user_id, payment_method, total_amount, status, created_at) VALUES
('DH000121', 2, 'QR',        48000, 'Đã thanh toán', CONCAT(CURDATE(), ' 11:10:00')),
('DH000122', 3, 'Tiền mặt',  15000, 'Đã thanh toán', CONCAT(CURDATE(), ' 11:18:00')),
('DH000123', 2, 'QR',        90000, 'Chờ thanh toán', CONCAT(CURDATE(), ' 11:24:00')),
('DH000124', 2, 'QR',        63000, 'Đã thanh toán', CONCAT(CURDATE(), ' 11:30:00')),
('DH000125', 3, 'QR',        25000, 'Đã hủy',        CONCAT(CURDATE(), ' 11:36:00')),
('DH000126', 2, 'QR',        78000, 'Đã thanh toán', CONCAT(CURDATE(), ' 11:41:00')),
('DH000127', 3, 'Tiền mặt',  30000, 'Đã thanh toán', CONCAT(CURDATE(), ' 11:47:00')),
('DH000128', 2, 'QR',        55000, 'Đã thanh toán', CONCAT(CURDATE(), ' 11:52:00'));

INSERT INTO order_items (order_id, product_id, product_name_snapshot, quantity, unit_price) VALUES
(11, 3, 'Phở bò',         1, 30000),
(11, 7, 'Trà đào',        1, 18000),
(12, 6, 'Bánh mì trứng',  1, 15000),
(13, 1, 'Cơm gà xối mỡ',  2, 25000),
(13, 3, 'Phở bò',         1, 30000),
(13, 9, 'Trà đá',         1, 10000),
(14, 1, 'Cơm gà xối mỡ',  1, 25000),
(14, 8, 'Nước cam ép',    1, 20000),
(14, 7, 'Trà đào',        1, 18000),
(15, 1, 'Cơm gà xối mỡ',  1, 25000),
(16, 2, 'Cơm sườn nướng', 2, 30000),
(16, 7, 'Trà đào',        1, 18000),
(17, 2, 'Cơm sườn nướng', 1, 30000),
(18, 1, 'Cơm gà xối mỡ',  1, 25000),
(18, 3, 'Phở bò',         1, 30000);

