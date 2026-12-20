import calendar
import hashlib
import re
from datetime import datetime
import mysql.connector
from mysql.connector import Error


VIET_WEEKDAYS = {
    0: "Thứ Hai",
    1: "Thứ Ba",
    2: "Thứ Tư",
    3: "Thứ Năm",
    4: "Thứ Sáu",
    5: "Thứ Bảy",
    6: "Chủ Nhật",
}


class Database:
    """Lớp kết nối cấp thấp tới MySQL (canteen_manager_db)."""

    def __init__(self):
        self.config = {
            "host": "localhost",
            "user": "root",
            "password": "123456789",
            "database": "canteen_manager_db",
            "port": 3306,
            "charset": "utf8mb4",
        }

    def get_connection(self):
        try:
            conn = mysql.connector.connect(**self.config)
            if conn.is_connected():
                return conn
        except Error as e:
            print(f"[MySQL] Lỗi kết nối DB: {e}")
        return None

    @staticmethod
    def hash_password(raw_password: str) -> str:
        return hashlib.sha256(raw_password.encode("utf-8")).hexdigest()

    def fetch_all(self, query: str, params=None) -> list[dict]:
        conn = self.get_connection()
        if not conn:
            return []
        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(query, params or ())
            return cursor.fetchall()
        except Error as e:
            print(f"[MySQL] Lỗi fetch_all: {e}")
            return []
        finally:
            if cursor:
                cursor.close()
            conn.close()

    def fetch_one(self, query: str, params=None) -> dict | None:
        conn = self.get_connection()
        if not conn:
            return None
        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(query, params or ())
            return cursor.fetchone()
        except Error as e:
            print(f"[MySQL] Lỗi fetch_one: {e}")
            return None
        finally:
            if cursor:
                cursor.close()
            conn.close()

    def execute_query(self, query: str, params=None):
        conn = self.get_connection()
        if not conn:
            return None
        cursor = None
        try:
            cursor = conn.cursor()
            cursor.execute(query, params or ())
            conn.commit()
            return cursor.lastrowid if cursor.lastrowid else cursor.rowcount
        except Error as e:
            conn.rollback()
            print(f"[MySQL] Lỗi execute_query: {e}")
            return None
        finally:
            if cursor:
                cursor.close()
            conn.close()


class CanteenDBStore:
    """Kho truy vấn nghiệp vụ kết nối trực tiếp MySQL cho toàn bộ các màn hình Views."""

    def __init__(self, database: Database):
        self.db = database
        self.current_user: dict = {
            "user_id": 1,
            "username": "admin",
            "full_name": "Nguyễn Minh Vũ",
            "role": "Admin",
            "status": "Hoạt động",
        }
        self.active_pos_order_code: str | None = self._find_initial_pending_qr_order()

    @property
    def canteen_info(self) -> dict:
        now = datetime.now()
        wday = VIET_WEEKDAYS[now.weekday()]
        return {
            "name": "TLU Cafe",
            "subtitle": "Quản lý bán hàng",
            "current_date_display": f"{wday}, {now.strftime('%d/%m/%Y')}",
            "default_filter_date": now.strftime("%d/%m/%Y"),
        }

    def _find_initial_pending_qr_order(self) -> str | None:
        row = self.db.fetch_one(
            """
            SELECT order_code
            FROM orders
            WHERE status = 'Chờ thanh toán' AND payment_method = 'QR'
            ORDER BY created_at DESC, order_id DESC
            LIMIT 1
            """
        )
        return row["order_code"] if row else None

    # ==================== 1. ĐĂNG NHẬP & ĐỔI MẬT KHẨU ====================
    def authenticate(self, username: str, raw_password: str) -> tuple[dict | None, str | None]:
        hashed = self.db.hash_password(raw_password)
        row = self.db.fetch_one(
            """
            SELECT user_id, username, full_name, role, is_active
            FROM users
            WHERE username = %s AND password = %s
            """,
            (username, hashed),
        )
        if not row:
            return None, "Tài khoản hoặc mật khẩu không chính xác!"
        if int(row["is_active"]) == 0:
            return None, "Tài khoản này hiện đang bị khóa!"

        self.current_user = {
            "user_id": row["user_id"],
            "username": row["username"],
            "full_name": row["full_name"],
            "role": row["role"],
            "status": "Hoạt động",
        }
        return self.current_user, None

    def change_current_password(self, old_pw: str, new_pw: str) -> tuple[bool, str]:
        uid = self.current_user.get("user_id")
        if not uid:
            return False, "Không xác định được phiên đăng nhập hiện tại."
        if len(new_pw) < 6:
            return False, "Mật khẩu mới phải từ 6 ký tự trở lên."

        row = self.db.fetch_one(
            "SELECT user_id FROM users WHERE user_id = %s AND password = %s",
            (uid, self.db.hash_password(old_pw)),
        )
        if not row:
            return False, "Mật khẩu hiện tại không đúng."

        res = self.db.execute_query(
            "UPDATE users SET password = %s WHERE user_id = %s",
            (self.db.hash_password(new_pw), uid),
        )
        if res is None:
            return False, "Lỗi CSDL khi cập nhật mật khẩu."
        return True, "Đã đổi mật khẩu thành công!"

    # ==================== 2. DANH MỤC & MÓN ĂN ====================
    @property
    def categories(self) -> list[str]:
        rows = self.db.fetch_all("SELECT category_name FROM categories ORDER BY category_id ASC")
        return [r["category_name"] for r in rows]

    @property
    def products(self) -> list[dict]:
        return self.get_visible_products()

    def get_visible_products(self, search: str = "", category: str = "Tất cả") -> list[dict]:
        sql = """
            SELECT p.product_id AS id,
                   p.product_name AS name,
                   c.category_name AS category,
                   p.price,
                   p.is_available,
                   p.image_path
            FROM products p
            JOIN categories c ON p.category_id = c.category_id
            WHERE p.is_deleted = 0
        """
        params: list = []
        if category and category != "Tất cả":
            sql += " AND c.category_name = %s"
            params.append(category)
        if search.strip():
            sql += " AND p.product_name LIKE %s"
            params.append(f"%{search.strip()}%")
        sql += " ORDER BY p.product_id ASC"

        rows = self.db.fetch_all(sql, tuple(params))
        return [
            {
                "id": r["id"],
                "name": r["name"],
                "category": r["category"],
                "price": int(r["price"]),
                "available": bool(r["is_available"]),
                "image_path": r["image_path"],
            }
            for r in rows
        ]

    def get_product_by_id(self, product_id: int) -> dict | None:
        r = self.db.fetch_one(
            """
            SELECT p.product_id AS id,
                   p.product_name AS name,
                   c.category_name AS category,
                   p.price,
                   p.is_available,
                   p.image_path
            FROM products p
            JOIN categories c ON p.category_id = c.category_id
            WHERE p.product_id = %s AND p.is_deleted = 0
            """,
            (product_id,),
        )
        if not r:
            return None
        return {
            "id": r["id"],
            "name": r["name"],
            "category": r["category"],
            "price": int(r["price"]),
            "available": bool(r["is_available"]),
            "image_path": r["image_path"],
        }

    def add_category(self, name: str) -> tuple[bool, str]:
        clean = name.strip()
        if not clean:
            return False, "Tên danh mục không được để trống."
        exists = self.db.fetch_one("SELECT category_id FROM categories WHERE category_name = %s", (clean,))
        if exists:
            return False, "Danh mục này đã tồn tại."
        res = self.db.execute_query("INSERT INTO categories (category_name) VALUES (%s)", (clean,))
        if res is None:
            return False, "Không thể thêm danh mục vào CSDL."
        return True, clean

    def _ensure_category_id(self, category_name: str) -> int | None:
        row = self.db.fetch_one("SELECT category_id FROM categories WHERE category_name = %s", (category_name,))
        if row:
            return int(row["category_id"])
        new_id = self.db.execute_query("INSERT INTO categories (category_name) VALUES (%s)", (category_name,))
        return int(new_id) if new_id else None

    def save_product(
        self,
        product_id: int | None,
        name: str,
        category: str,
        price: int,
        available: bool,
        image_path: str | None = None,
    ) -> tuple[bool, str, dict | None]:
        clean_name = name.strip()
        if not clean_name:
            return False, "Tên món không được để trống.", None
        if price < 0:
            return False, "Giá phải là số nguyên từ 0 trở lên.", None

        cat_id = self._ensure_category_id(category)
        if not cat_id:
            return False, "Không xác định được danh mục món ăn.", None

        avail_int = 1 if available else 0

        if product_id is None:
            new_id = self.db.execute_query(
                """
                INSERT INTO products (product_name, category_id, price, is_available, image_path, is_deleted)
                VALUES (%s, %s, %s, %s, %s, 0)
                """,
                (clean_name, cat_id, price, avail_int, image_path),
            )
            if not new_id:
                return False, "Lỗi CSDL khi thêm món mới.", None
            saved = self.get_product_by_id(int(new_id))
            return True, f"Đã thêm món #{new_id}: {clean_name}", saved

        res = self.db.execute_query(
            """
            UPDATE products
            SET product_name = %s, category_id = %s, price = %s, is_available = %s, image_path = %s
            WHERE product_id = %s AND is_deleted = 0
            """,
            (clean_name, cat_id, price, avail_int, image_path, product_id),
        )
        if res is None:
            return False, "Lỗi CSDL khi cập nhật món ăn.", None
        saved = self.get_product_by_id(product_id)
        return True, f"Đã cập nhật món #{product_id}: {clean_name}", saved

    def soft_delete_product(self, product_id: int) -> tuple[bool, str]:
        prod = self.get_product_by_id(product_id)
        if not prod:
            return False, "Không tìm thấy món ăn."
        res = self.db.execute_query("UPDATE products SET is_deleted = 1 WHERE product_id = %s", (product_id,))
        if res is None:
            return False, "Lỗi CSDL khi ẩn món ăn."
        return True, f"Đã ẩn món '{prod['name']}' khỏi menu."

    # ==================== 3. ĐƠN HÀNG & BÁN HÀNG (TRANSACTION) ====================
    def create_order(
        self,
        cart_items: list[dict],
        payment_method: str = "QR",
        mark_paid: bool = False,
    ) -> tuple[bool, str, dict | None]:
        if not cart_items:
            return False, "Giỏ hàng đang trống.", None

        conn = self.db.get_connection()
        if not conn:
            return False, "Không thể kết nối CSDL MySQL.", None

        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            conn.start_transaction()

            # Kiểm tra các món trong giỏ vẫn còn bán
            total = 0
            validated_items = []
            for item in cart_items:
                pid = item["product_id"]
                qty = int(item["qty"])
                cursor.execute(
                    """
                    SELECT product_id, product_name, price, is_available, is_deleted
                    FROM products
                    WHERE product_id = %s FOR UPDATE
                    """,
                    (pid,),
                )
                prod = cursor.fetchone()
                if not prod or prod["is_deleted"] == 1 or prod["is_available"] == 0:
                    raise ValueError(f"Món '{item.get('name', pid)}' hiện đã tạm hết hàng!")
                unit_price = int(prod["price"])
                total += unit_price * qty
                validated_items.append(
                    {
                        "product_id": pid,
                        "name": prod["product_name"],
                        "qty": qty,
                        "price": unit_price,
                    }
                )

            # Sinh mã đơn hàng kế tiếp (DH000xxx)
            cursor.execute("SELECT order_code FROM orders ORDER BY order_id DESC LIMIT 1 FOR UPDATE")
            last_row = cursor.fetchone()
            next_num = 129
            if last_row and last_row["order_code"]:
                m = re.search(r"(\d+)$", last_row["order_code"])
                if m:
                    next_num = int(m.group(1)) + 1
            order_code = f"DH{next_num:06d}"

            status = "Đã thanh toán" if mark_paid else "Chờ thanh toán"
            uid = self.current_user.get("user_id")

            cursor.execute(
                """
                INSERT INTO orders (order_code, user_id, payment_method, total_amount, status)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (order_code, uid, payment_method, total, status),
            )
            order_id = cursor.lastrowid

            for vi in validated_items:
                cursor.execute(
                    """
                    INSERT INTO order_items (order_id, product_id, product_name_snapshot, quantity, unit_price)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (order_id, vi["product_id"], vi["name"], vi["qty"], vi["price"]),
                )

            conn.commit()
            created_order = self.get_order_by_code(order_code)
            return True, f"Đã tạo đơn {order_code}", created_order

        except ValueError as ve:
            conn.rollback()
            return False, str(ve), None
        except Error as e:
            conn.rollback()
            return False, f"Lỗi CSDL khi tạo đơn hàng: {e}", None
        finally:
            if cursor:
                cursor.close()
            conn.close()

    def get_order_by_code(self, code: str | None) -> dict | None:
        if not code:
            return None
        row = self.db.fetch_one(
            """
            SELECT o.order_id,
                   o.order_code,
                   o.payment_method,
                   o.total_amount,
                   o.status,
                   DATE_FORMAT(o.created_at, '%H:%i') AS time_str,
                   DATE_FORMAT(o.created_at, '%d/%m/%Y') AS date_str,
                   COALESCE(u.full_name, 'Nhân viên') AS staff_name
            FROM orders o
            LEFT JOIN users u ON o.user_id = u.user_id
            WHERE o.order_code = %s
            """,
            (code,),
        )
        if not row:
            return None

        items = self.db.fetch_all(
            """
            SELECT product_id, product_name_snapshot AS name, quantity AS qty, unit_price AS price
            FROM order_items
            WHERE order_id = %s
            ORDER BY item_id ASC
            """,
            (row["order_id"],),
        )
        return {
            "order_id": row["order_id"],
            "code": row["order_code"],
            "time": row["time_str"],
            "date": row["date_str"],
            "staff_name": row["staff_name"],
            "payment_method": row["payment_method"],
            "total": int(row["total_amount"]),
            "status": row["status"],
            "items": [
                {
                    "product_id": it["product_id"],
                    "name": it["name"],
                    "qty": int(it["qty"]),
                    "price": int(it["price"]),
                }
                for it in items
            ],
        }

    def mark_order_paid(self, code: str) -> tuple[bool, str]:
        order = self.get_order_by_code(code)
        if not order:
            return False, "Không tìm thấy đơn hàng."
        if order["status"] != "Chờ thanh toán":
            return False, "Chỉ đơn chờ thanh toán mới có thể xác nhận."
        res = self.db.execute_query(
            "UPDATE orders SET status = 'Đã thanh toán' WHERE order_code = %s AND status = 'Chờ thanh toán'",
            (code,),
        )
        if not res:
            return False, "Không thể cập nhật trạng thái đơn hàng."
        return True, f"Đã xác nhận nhận tiền cho đơn {code}!"

    def cancel_order(self, code: str) -> tuple[bool, str]:
        order = self.get_order_by_code(code)
        if not order:
            return False, "Không tìm thấy đơn hàng."
        if order["status"] == "Đã thanh toán":
            return False, "Đơn đã thanh toán không thể hủy."
        if order["status"] == "Đã hủy":
            return False, "Đơn này đã được hủy trước đó."
        res = self.db.execute_query(
            "UPDATE orders SET status = 'Đã hủy' WHERE order_code = %s",
            (code,),
        )
        if not res:
            return False, "Lỗi CSDL khi hủy đơn hàng."
        return True, f"Đã hủy đơn {code}."

    def filter_orders(
        self,
        code_query: str = "",
        date_from: str = "",
        date_to: str = "",
        status: str = "Tất cả",
    ) -> list[dict]:
        sql = """
            SELECT o.order_id,
                   o.order_code,
                   o.payment_method,
                   o.total_amount,
                   o.status,
                   DATE_FORMAT(o.created_at, '%H:%i') AS time_str,
                   DATE_FORMAT(o.created_at, '%d/%m/%Y') AS date_str,
                   COALESCE(u.full_name, 'Nhân viên') AS staff_name
            FROM orders o
            LEFT JOIN users u ON o.user_id = u.user_id
            WHERE 1=1
        """
        params: list = []

        if code_query.strip():
            sql += " AND o.order_code LIKE %s"
            params.append(f"%{code_query.strip()}%")

        if status and status != "Tất cả":
            sql += " AND o.status = %s"
            params.append(status)

        d_from = self._parse_vn_date(date_from)
        if d_from:
            sql += " AND DATE(o.created_at) >= %s"
            params.append(d_from.strftime("%Y-%m-%d"))

        d_to = self._parse_vn_date(date_to)
        if d_to:
            sql += " AND DATE(o.created_at) <= %s"
            params.append(d_to.strftime("%Y-%m-%d"))

        sql += " ORDER BY o.created_at DESC, o.order_id DESC"
        rows = self.db.fetch_all(sql, tuple(params))
        if not rows:
            return []

        order_ids = [r["order_id"] for r in rows]
        placeholders = ",".join(["%s"] * len(order_ids))
        all_items = self.db.fetch_all(
            f"""
            SELECT order_id, product_id, product_name_snapshot AS name, quantity AS qty, unit_price AS price
            FROM order_items
            WHERE order_id IN ({placeholders})
            ORDER BY item_id ASC
            """,
            tuple(order_ids),
        )

        items_by_order: dict[int, list[dict]] = {}
        for it in all_items:
            items_by_order.setdefault(it["order_id"], []).append(
                {
                    "product_id": it["product_id"],
                    "name": it["name"],
                    "qty": int(it["qty"]),
                    "price": int(it["price"]),
                }
            )

        return [
            {
                "order_id": r["order_id"],
                "code": r["order_code"],
                "time": r["time_str"],
                "date": r["date_str"],
                "staff_name": r["staff_name"],
                "payment_method": r["payment_method"],
                "total": int(r["total_amount"]),
                "status": r["status"],
                "items": items_by_order.get(r["order_id"], []),
            }
            for r in rows
        ]

    @staticmethod
    def _parse_vn_date(val: str):
        val = val.strip()
        if not val:
            return None
        try:
            return datetime.strptime(val, "%d/%m/%Y").date()
        except ValueError:
            return None

    # ==================== 4. QUẢN LÝ NHÂN VIÊN ====================
    @property
    def staff(self) -> list[dict]:
        rows = self.db.fetch_all(
            """
            SELECT user_id, username, full_name, role, is_active,
                   DATE_FORMAT(created_at, '%d/%m/%Y') AS created_str
            FROM users
            ORDER BY user_id ASC
            """
        )
        return [
            {
                "user_id": r["user_id"],
                "username": r["username"],
                "full_name": r["full_name"],
                "role": r["role"],
                "status": "Hoạt động" if int(r["is_active"]) == 1 else "Bị khóa",
                "created_at": r["created_str"],
            }
            for r in rows
        ]

    def create_staff_account(
        self,
        username: str,
        full_name: str,
        password: str,
        confirm_pw: str,
    ) -> tuple[bool, str, dict | None]:
        uname = username.strip()
        fname = full_name.strip()
        if not re.fullmatch(r"[a-z0-9_.]{3,50}", uname):
            return False, "Tên đăng nhập phải từ 3–50 ký tự: chữ thường, số, dấu _ và .", None
        if not fname:
            return False, "Vui lòng nhập họ tên nhân viên.", None
        if len(password) < 6:
            return False, "Mật khẩu phải tối thiểu 6 ký tự.", None
        if password != confirm_pw:
            return False, "Mật khẩu nhập lại không khớp.", None

        exists = self.db.fetch_one("SELECT user_id FROM users WHERE username = %s", (uname,))
        if exists:
            return False, "Tên đăng nhập này đã tồn tại trong CSDL.", None

        hashed = self.db.hash_password(password)
        new_id = self.db.execute_query(
            """
            INSERT INTO users (username, password, full_name, role, is_active)
            VALUES (%s, %s, %s, 'Staff', 1)
            """,
            (uname, hashed, fname),
        )
        if not new_id:
            return False, "Lỗi CSDL khi tạo tài khoản nhân viên.", None

        created = next((s for s in self.staff if s["username"] == uname), None)
        return True, f"Đã tạo tài khoản nhân viên '{uname}'.", created

    def toggle_staff_lock(self, username: str) -> tuple[bool, str]:
        row = self.db.fetch_one("SELECT user_id, role, is_active FROM users WHERE username = %s", (username,))
        if not row:
            return False, "Không tìm thấy nhân viên."
        if row["role"] == "Admin":
            return False, "Không thể khóa tài khoản Admin."

        new_active = 0 if int(row["is_active"]) == 1 else 1
        res = self.db.execute_query(
            "UPDATE users SET is_active = %s WHERE user_id = %s",
            (new_active, row["user_id"]),
        )
        if res is None:
            return False, "Lỗi CSDL khi cập nhật trạng thái tài khoản."
        action = "Đã mở khóa" if new_active == 1 else "Đã khóa"
        return True, f"{action} tài khoản '{username}'."

    def reset_staff_password(self, username: str, new_pw: str) -> tuple[bool, str]:
        if len(new_pw) < 6:
            return False, "Mật khẩu mới phải từ 6 ký tự trở lên."
        row = self.db.fetch_one("SELECT user_id FROM users WHERE username = %s", (username,))
        if not row:
            return False, "Không tìm thấy nhân viên."
        res = self.db.execute_query(
            "UPDATE users SET password = %s WHERE user_id = %s",
            (self.db.hash_password(new_pw), row["user_id"]),
        )
        if res is None:
            return False, "Lỗi CSDL khi đặt lại mật khẩu."
        return True, f"Đã đặt lại mật khẩu cho '{username}' thành công!"

    # ==================== 5. BÁO CÁO DOANH SỐ (SQL THỰC TẾ) ====================
    def get_available_report_months(self) -> list[str]:
        now = datetime.now()
        current_ym = f"{now.month:02d}/{now.year}"
        rows = self.db.fetch_all(
            """
            SELECT DISTINCT YEAR(created_at) AS yr, MONTH(created_at) AS mo
            FROM orders
            ORDER BY yr DESC, mo DESC
            """
        )
        months = [f"{int(r['mo']):02d}/{int(r['yr'])}" for r in rows]
        if current_ym not in months:
            months.insert(0, current_ym)
        return months

    def get_monthly_report(self, month_year: str | None = None) -> dict:
        now = datetime.now()
        year, month = now.year, now.month
        if month_year:
            try:
                m_str, y_str = month_year.split("/")
                month, year = int(m_str), int(y_str)
            except ValueError:
                pass

        days_in_month = calendar.monthrange(year, month)[1]
        start_date = f"{year:04d}-{month:02d}-01"
        end_date = f"{year:04d}-{month:02d}-{days_in_month:02d}"

        # 1. KPIs tổng hợp
        summary = self.db.fetch_one(
            """
            SELECT COALESCE(SUM(total_amount), 0) AS total_rev,
                   COUNT(*) AS paid_cnt,
                   COALESCE(ROUND(AVG(total_amount)), 0) AS avg_val
            FROM orders
            WHERE status = 'Đã thanh toán'
              AND DATE(created_at) BETWEEN %s AND %s
            """,
            (start_date, end_date),
        ) or {"total_rev": 0, "paid_cnt": 0, "avg_val": 0}

        total_rev = int(summary["total_rev"] or 0)
        paid_cnt = int(summary["paid_cnt"] or 0)
        avg_val = int(summary["avg_val"] or 0)

        # 2. Top 5 món bán chạy trong tháng
        top_rows = self.db.fetch_all(
            """
            SELECT oi.product_name_snapshot AS name,
                   SUM(oi.quantity) AS sold
            FROM order_items oi
            JOIN orders o ON oi.order_id = o.order_id
            WHERE o.status = 'Đã thanh toán'
              AND DATE(o.created_at) BETWEEN %s AND %s
            GROUP BY oi.product_name_snapshot
            ORDER BY sold DESC, name ASC
            LIMIT 5
            """,
            (start_date, end_date),
        )
        max_sold = max((int(r["sold"]) for r in top_rows), default=1)
        top_items = [
            {
                "name": r["name"],
                "sold": int(r["sold"]),
                "ratio": round(int(r["sold"]) / max_sold, 2) if max_sold > 0 else 0.0,
            }
            for r in top_rows
        ]

        best_name = top_items[0]["name"] if top_items else "Chưa có dữ liệu"
        best_sub = f"{top_items[0]['sold']} phần đã bán" if top_items else "0 phần đã bán"

        # 3. Doanh thu từng ngày trong tháng
        daily_rows = self.db.fetch_all(
            """
            SELECT DAY(created_at) AS d, COALESCE(SUM(total_amount), 0) AS rev
            FROM orders
            WHERE status = 'Đã thanh toán'
              AND DATE(created_at) BETWEEN %s AND %s
            GROUP BY DAY(created_at)
            """,
            (start_date, end_date),
        )
        rev_by_day = {int(r["d"]): int(r["rev"]) for r in daily_rows}
        daily_revenue = [{"day": d, "revenue": rev_by_day.get(d, 0)} for d in range(1, days_in_month + 1)]

        # 4. Doanh thu theo nhân viên
        staff_rows = self.db.fetch_all(
            """
            SELECT COALESCE(u.full_name, 'Khác') AS staff_name,
                   COUNT(o.order_id) AS orders_count,
                   COALESCE(SUM(o.total_amount), 0) AS revenue
            FROM orders o
            LEFT JOIN users u ON o.user_id = u.user_id
            WHERE o.status = 'Đã thanh toán'
              AND DATE(o.created_at) BETWEEN %s AND %s
            GROUP BY o.user_id, u.full_name
            ORDER BY revenue DESC
            """,
            (start_date, end_date),
        )
        staff_revenue = []
        for sr in staff_rows:
            rev = int(sr["revenue"])
            pct = round((rev / total_rev) * 100) if total_rev > 0 else 0
            staff_revenue.append(
                {
                    "staff_name": sr["staff_name"],
                    "orders_count": int(sr["orders_count"]),
                    "revenue": rev,
                    "share": f"{pct}%",
                }
            )

        return {
            "month_year": f"{month:02d}/{year}",
            "month_label": f"tháng {month:02d}/{year}",
            "period_note": f"01/{month:02d}/{year} đến {days_in_month:02d}/{month:02d}/{year}, chỉ tính đơn đã thanh toán",
            "badge": "Dữ liệu MySQL",
            "kpis": {
                "total_revenue": total_rev,
                "total_revenue_sub": f"Tháng {month:02d}/{year}",
                "paid_orders": paid_cnt,
                "paid_orders_sub": "Không tính đơn chờ và đơn hủy",
                "avg_order_value": avg_val,
                "avg_order_sub": "Doanh thu chia số đơn",
                "best_seller_name": best_name,
                "best_seller_sub": best_sub,
            },
            "daily_revenue": daily_revenue,
            "top_items": top_items,
            "staff_revenue": staff_revenue,
        }


db = Database()
db_store = CanteenDBStore(db)


if __name__ == "__main__":
    print(f"Đang kiểm tra kết nối tới '{db.config['database']}'...")
    for p in db_store.get_visible_products():
        st = "Còn bán" if p["available"] else "Tạm hết"
        print(f" - [{p['id']}] {p['name']} ({p['category']}): {p['price']:,}đ | {st}")

