import csv
import math
from tkinter import filedialog, messagebox
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont

from database import db_store
from views import theme


class ReportView(ctk.CTkFrame):
    """Màn hình Báo cáo doanh số truy vấn trực tiếp từ MySQL."""

    STAFF_COL_WEIGHTS = [3, 2, 2, 2]

    def __init__(self, master, store=db_store):
        super().__init__(master, fg_color=theme.BG_MAIN, corner_radius=0)
        self.store = store
        self._chart_img = None
        months = self.store.get_available_report_months()
        self.selected_month: str | None = months[0] if months else None

        self._build_layout()
        self.refresh_all()

    def _build_layout(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.scroll = ctk.CTkScrollableFrame(self, fg_color=theme.BG_MAIN, corner_radius=0)
        self.scroll.grid(row=0, column=0, sticky="nsew")
        self.scroll.grid_columnconfigure(0, weight=1)

        self.content = ctk.CTkFrame(self.scroll, fg_color="transparent")
        self.content.grid(row=0, column=0, sticky="nsew", padx=24, pady=20)
        self.content.grid_columnconfigure(0, weight=1)

    def refresh_all(self):
        for w in self.content.winfo_children():
            w.destroy()

        months = self.store.get_available_report_months()
        if self.selected_month not in months:
            self.selected_month = months[0] if months else None

        rpt = self.store.get_monthly_report(self.selected_month)
        self._current_report = rpt
        kpis = rpt["kpis"]

        # ==================== 1. HEADER ====================
        header = ctk.CTkFrame(self.content, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 16))

        left_hdr = ctk.CTkFrame(header, fg_color="transparent")
        left_hdr.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            left_hdr,
            text=f"Báo cáo doanh số {rpt['month_label']}",
            font=theme.get_font(22, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="left")
        ctk.CTkLabel(
            left_hdr,
            text=rpt["period_note"],
            font=theme.get_font(13),
            text_color=theme.TEXT_MUTED,
        ).pack(side="left", padx=(12, 0), pady=(5, 0))

        right_hdr = ctk.CTkFrame(header, fg_color="transparent")
        right_hdr.pack(side="right")

        ctk.CTkButton(
            right_hdr,
            text="Xuất CSV",
            image=theme.get_icon("download", 18, "#12304F", "#F1F5F9"),
            compound="left",
            width=120,
            height=40,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(14),
            command=self._export_csv,
        ).pack(side="right", padx=(8, 0))

        cmb_month = ctk.CTkOptionMenu(
            right_hdr,
            values=months,
            width=116,
            height=40,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            button_color=theme.BORDER_BUTTON,
            button_hover_color=theme.BG_HOVER_LIGHT,
            text_color=theme.TEXT_PRIMARY,
            dropdown_fg_color=theme.BG_SURFACE,
            dropdown_text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(13, "bold"),
            command=self._on_month_change,
        )
        if self.selected_month:
            cmb_month.set(self.selected_month)
        cmb_month.pack(side="right", padx=(8, 0))

        badge = theme.create_badge(right_hdr, rpt["badge"], "success")
        badge.pack(side="right", pady=8)

        # ==================== 2. KPI CARDS ====================
        kpi_row = ctk.CTkFrame(self.content, fg_color="transparent")
        kpi_row.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        for i in range(4):
            kpi_row.grid_columnconfigure(i, weight=1, uniform="kpi_col")

        kpi_specs = [
            ("Tổng doanh thu", theme.format_vnd(kpis["total_revenue"]), kpis["total_revenue_sub"], 24),
            ("Số đơn đã thanh toán", str(kpis["paid_orders"]), kpis["paid_orders_sub"], 24),
            ("Giá trị đơn trung bình", theme.format_vnd(kpis["avg_order_value"]), kpis["avg_order_sub"], 24),
            ("Món bán chạy nhất", kpis["best_seller_name"], kpis["best_seller_sub"], 20),
        ]
        for idx, (label, value, sub, val_size) in enumerate(kpi_specs):
            pad_l = 0 if idx == 0 else 6
            pad_r = 0 if idx == 3 else 6
            card = ctk.CTkFrame(
                kpi_row,
                fg_color=theme.BG_SURFACE,
                corner_radius=12,
                border_width=1,
                border_color=theme.BORDER_CARD,
            )
            card.grid(row=0, column=idx, sticky="nsew", padx=(pad_l, pad_r))
            ctk.CTkLabel(
                card,
                text=label,
                font=theme.get_font(13),
                text_color=theme.TEXT_MUTED,
                anchor="w",
            ).pack(fill="x", padx=16, pady=(14, 4))
            ctk.CTkLabel(
                card,
                text=value,
                font=theme.get_font(val_size, "bold"),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            ).pack(fill="x", padx=16, pady=(0, 4))
            ctk.CTkLabel(
                card,
                text=sub,
                font=theme.get_font(12),
                text_color=theme.TEXT_MUTED,
                anchor="w",
            ).pack(fill="x", padx=16, pady=(0, 14))

        # ==================== 3. CHARTS ROW ====================
        mid_row = ctk.CTkFrame(self.content, fg_color="transparent")
        mid_row.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        mid_row.grid_columnconfigure(0, weight=2)
        mid_row.grid_columnconfigure(1, weight=1)

        # 3a. Daily Revenue Bar Chart Card
        chart_card = ctk.CTkFrame(
            mid_row,
            fg_color=theme.BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )
        chart_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(
            chart_card,
            text="Doanh thu theo ngày",
            font=theme.get_font(16, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", padx=16, pady=(16, 10))

        self._chart_img = self._build_bar_chart_image(rpt["daily_revenue"], width=620, height=230)
        ctk.CTkLabel(chart_card, text="", image=self._chart_img).pack(fill="x", padx=16, pady=(0, 6))

        ctk.CTkLabel(
            chart_card,
            text="Ngày không có đơn được tính là 0.",
            font=theme.get_font(12),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", padx=16, pady=(0, 14))

        # 3b. Top 5 Best-Selling Items Card
        top_card = ctk.CTkFrame(
            mid_row,
            fg_color=theme.BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )
        top_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(
            top_card,
            text="Top 5 món bán chạy",
            font=theme.get_font(16, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", padx=16, pady=(16, 10))

        if not rpt["top_items"]:
            ctk.CTkLabel(
                top_card,
                text="Chưa có món ăn đã bán trong tháng này.",
                font=theme.get_font(13),
                text_color=theme.TEXT_MUTED,
            ).pack(padx=16, pady=24)
        else:
            for item in rpt["top_items"]:
                item_wrap = ctk.CTkFrame(top_card, fg_color="transparent")
                item_wrap.pack(fill="x", padx=16, pady=5)
                lbl_row = ctk.CTkFrame(item_wrap, fg_color="transparent")
                lbl_row.pack(fill="x", pady=(0, 4))
                ctk.CTkLabel(
                    lbl_row,
                    text=item["name"],
                    font=theme.get_font(14),
                    text_color=theme.TEXT_PRIMARY,
                ).pack(side="left")
                ctk.CTkLabel(
                    lbl_row,
                    text=f"{item['sold']} phần",
                    font=theme.get_font(13),
                    text_color=theme.TEXT_MUTED,
                ).pack(side="right")

                bar = ctk.CTkProgressBar(
                    item_wrap,
                    height=10,
                    corner_radius=5,
                    fg_color=theme.BG_THUMB,
                    progress_color=theme.ACCENT,
                )
                bar.pack(fill="x")
                bar.set(float(item["ratio"]))

        # ==================== 4. STAFF REVENUE TABLE ====================
        staff_section = ctk.CTkFrame(
            self.content,
            fg_color=theme.BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )
        staff_section.grid(row=3, column=0, sticky="ew")
        ctk.CTkLabel(
            staff_section,
            text="Doanh thu theo nhân viên",
            font=theme.get_font(16, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", padx=16, pady=(16, 12))

        inner_tbl = ctk.CTkFrame(
            staff_section,
            fg_color=theme.BG_SURFACE,
            corner_radius=10,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )
        inner_tbl.pack(fill="x", padx=16, pady=(0, 16))
        inner_tbl.grid_columnconfigure(0, weight=1)

        thead = ctk.CTkFrame(inner_tbl, height=44, fg_color=theme.BG_SUBTLE, corner_radius=8)
        thead.pack(fill="x", padx=2, pady=(2, 0))
        thead.pack_propagate(False)
        for i, w in enumerate(self.STAFF_COL_WEIGHTS):
            thead.grid_columnconfigure(i, weight=w, uniform="rep_staff")

        for idx, (title, anc) in enumerate([("Nhân viên", "w"), ("Số đơn", "e"), ("Doanh thu", "e"), ("Tỷ trọng", "e")]):
            ctk.CTkLabel(
                thead,
                text=title,
                font=theme.get_font(13, "bold"),
                text_color=theme.TEXT_MUTED,
                anchor=anc,
            ).grid(row=0, column=idx, sticky="ew", padx=14, pady=10)

        ctk.CTkFrame(inner_tbl, height=1, fg_color=theme.BORDER_CARD).pack(fill="x")

        for row_data in rpt["staff_revenue"]:
            r = ctk.CTkFrame(inner_tbl, height=48, fg_color="transparent")
            r.pack(fill="x", padx=2)
            r.pack_propagate(False)
            for i, w in enumerate(self.STAFF_COL_WEIGHTS):
                r.grid_columnconfigure(i, weight=w, uniform="rep_staff")

            ctk.CTkLabel(r, text=row_data["staff_name"], font=theme.get_font(14), text_color=theme.TEXT_PRIMARY, anchor="w").grid(
                row=0, column=0, sticky="ew", padx=14, pady=10
            )
            ctk.CTkLabel(r, text=str(row_data["orders_count"]), font=theme.get_font(14), text_color=theme.TEXT_PRIMARY, anchor="e").grid(
                row=0, column=1, sticky="ew", padx=14
            )
            ctk.CTkLabel(
                r, text=theme.format_vnd(row_data["revenue"]), font=theme.get_font(14, "bold"), text_color=theme.TEXT_PRIMARY, anchor="e"
            ).grid(row=0, column=2, sticky="ew", padx=14)
            ctk.CTkLabel(r, text=row_data["share"], font=theme.get_font(14), text_color=theme.TEXT_MUTED, anchor="e").grid(
                row=0, column=3, sticky="ew", padx=14
            )
            ctk.CTkFrame(inner_tbl, height=1, fg_color=theme.BORDER_ROW).pack(fill="x")

        tfoot = ctk.CTkFrame(inner_tbl, height=48, fg_color=theme.BG_SUBTLE, corner_radius=8)
        tfoot.pack(fill="x", padx=2, pady=(0, 2))
        tfoot.pack_propagate(False)
        for i, w in enumerate(self.STAFF_COL_WEIGHTS):
            tfoot.grid_columnconfigure(i, weight=w, uniform="rep_staff")

        total_orders = sum(x["orders_count"] for x in rpt["staff_revenue"])
        total_rev = sum(x["revenue"] for x in rpt["staff_revenue"])
        share_total = "100%" if total_rev > 0 else "0%"
        for idx, (val, anc) in enumerate(
            [("Tổng", "w"), (str(total_orders), "e"), (theme.format_vnd(total_rev), "e"), (share_total, "e")]
        ):
            ctk.CTkLabel(
                tfoot,
                text=val,
                font=theme.get_font(14, "bold"),
                text_color=theme.TEXT_PRIMARY,
                anchor=anc,
            ).grid(row=0, column=idx, sticky="ew", padx=14, pady=10)

    def _on_month_change(self, val: str):
        self.selected_month = val
        self.refresh_all()

    @staticmethod
    def _compute_nice_y_axis(peak: int) -> list[tuple[int, str]]:
        if peak <= 0:
            ceiling = 400_000
        elif peak <= 400_000:
            ceiling = int(math.ceil(peak / 100_000) * 100_000)
            ceiling = max(ceiling, 200_000)
        elif peak <= 2_000_000:
            ceiling = int(math.ceil(peak / 400_000) * 400_000)
        else:
            ceiling = int(math.ceil(peak / 1_000_000) * 1_000_000)

        ticks = []
        for i in range(5):
            val = int(round(ceiling * i / 4))
            if val == 0:
                lbl = "0"
            elif val >= 1_000_000 and val % 1_000_000 == 0:
                lbl = f"{val // 1_000_000} tr"
            elif val >= 1_000_000:
                lbl = f"{val / 1_000_000:.1f} tr"
            else:
                lbl = f"{val // 1_000}k"
            ticks.append((val, lbl))
        return ticks

    def _build_bar_chart_image(self, daily_data: list, width: int = 620, height: int = 230) -> ctk.CTkImage:
        peak = max((d["revenue"] for d in daily_data), default=0)
        y_ticks = self._compute_nice_y_axis(peak)
        max_val = max(y_ticks[-1][0], 1)

        def render_mode(bg_hex: str, grid_hex: str, text_hex: str, bar_hex: str) -> Image.Image:
            scale = 2
            W, H = width * scale, height * scale
            img = Image.new("RGB", (W, H), bg_hex)
            draw = ImageDraw.Draw(img)

            try:
                font = ImageFont.truetype("segoeui.ttf", 11 * scale)
            except OSError:
                font = ImageFont.load_default()

            left_pad = 48 * scale
            right_pad = 12 * scale
            top_pad = 12 * scale
            bottom_y = H - 28 * scale
            plot_h = bottom_y - top_pad

            for val, label in y_ticks:
                y = bottom_y - int((val / max_val) * plot_h)
                draw.line([(left_pad, y), (W - right_pad, y)], fill=grid_hex, width=scale)
                bbox = draw.textbbox((0, 0), label, font=font)
                tw = bbox[2] - bbox[0]
                th = bbox[3] - bbox[1]
                draw.text((left_pad - tw - 8 * scale, y - th // 2 - 2), label, fill=text_hex, font=font)

            n = max(len(daily_data), 1)
            slot_w = (W - left_pad - right_pad) / n
            bar_w = max(int(slot_w * 0.62), 4 * scale)

            last_day = daily_data[-1]["day"] if daily_data else 30
            tick_days = {1, 5, 10, 15, 20, 25, last_day}
            for i, entry in enumerate(daily_data):
                cx = left_pad + (i + 0.5) * slot_w
                rev = entry["revenue"]
                if rev > 0:
                    bh = max(int((min(rev, max_val) / max_val) * plot_h), 3 * scale)
                    x0 = int(cx - bar_w / 2)
                    x1 = int(cx + bar_w / 2)
                    y0 = bottom_y - bh
                    draw.rounded_rectangle([x0, y0, x1, bottom_y], radius=2 * scale, fill=bar_hex)

                day = entry["day"]
                if day in tick_days:
                    d_str = str(day)
                    bbox = draw.textbbox((0, 0), d_str, font=font)
                    tw = bbox[2] - bbox[0]
                    draw.text((int(cx - tw / 2), bottom_y + 6 * scale), d_str, fill=text_hex, font=font)

            return img

        img_light = render_mode("#FFFFFF", "#D3E6FA", "#4F6580", "#1F6FC9")
        img_dark = render_mode("#1E293B", "#334155", "#94A3B8", "#3B82F6")
        return ctk.CTkImage(light_image=img_light, dark_image=img_dark, size=(width, height))

    def _export_csv(self):
        rpt = self._current_report
        safe_ym = rpt["month_year"].replace("/", "_")
        path = filedialog.asksaveasfilename(
            title="Xuất báo cáo doanh số CSV",
            defaultextension=".csv",
            initialfile=f"bao_cao_doanh_so_{safe_ym}.csv",
            filetypes=[("CSV Files", "*.csv")],
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["BÁO CÁO DOANH SỐ", rpt["month_label"]])
            writer.writerow([])
            writer.writerow(["Nhân viên", "Số đơn", "Doanh thu (VNĐ)", "Tỷ trọng"])
            for s in rpt["staff_revenue"]:
                writer.writerow([s["staff_name"], s["orders_count"], s["revenue"], s["share"]])
            writer.writerow([])
            writer.writerow(["Ngày", "Doanh thu (VNĐ)"])
            for d in rpt["daily_revenue"]:
                writer.writerow([f"Ngày {d['day']:02d}/{rpt['month_year']}", d["revenue"]])
        messagebox.showinfo("Xuất CSV thành công", f"Đã lưu báo cáo tại:\n{path}")
