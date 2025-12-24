import tkinter as tk
from tkinter import ttk, messagebox

from data import load_apartments, REGIONS_9
from history import add_query, get_history, SearchQuery
from statistics import average_price_by_region, rating_regions_by_avg_price
from districts import get_district_info
from prediction import simple_price_forecast


# ---------- helpers ----------
def _to_float(s: str):
    s = s.strip()
    if not s:
        return None
    return float(s)


def _to_int(s: str):
    s = s.strip()
    if not s:
        return None
    return int(s)


def _center(win: tk.Toplevel, w: int, h: int):
    win.update_idletasks()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    x = (sw - w) // 2
    y = (sh - h) // 2
    win.geometry(f"{w}x{h}+{x}+{y}")


# ---------- windows ----------
def open_search_window(root: tk.Tk):
    df = load_apartments()

    win = tk.Toplevel(root)
    win.title("Поиск квартиры")
    _center(win, 620, 650)
    win.configure(bg="#f3f5f7")

    card = tk.Frame(win, bg="white", bd=1, relief="solid")
    card.pack(padx=16, pady=16, fill="both", expand=True)

    title = tk.Label(card, text="Фильтры поиска", bg="white", font=("Segoe UI", 16, "bold"))
    title.pack(pady=(14, 6))

    form = tk.Frame(card, bg="white")
    form.pack(padx=16, pady=10, fill="x")

    # поля
    def row(label, widget, r):
        tk.Label(form, text=label, bg="white", font=("Segoe UI", 10)).grid(row=r, column=0, sticky="w", pady=6)
        widget.grid(row=r, column=1, sticky="ew", pady=6, padx=(10, 0))
        form.grid_columnconfigure(1, weight=1)

    e_min_price = ttk.Entry(form)
    e_max_price = ttk.Entry(form)
    e_min_area = ttk.Entry(form)
    e_max_area = ttk.Entry(form)
    e_rooms = ttk.Entry(form)
    e_to_metro = ttk.Entry(form)

    region_var = tk.StringVar(value="Любой")
    cb_region = ttk.Combobox(form, textvariable=region_var, state="readonly",
                             values=["Любой"] + REGIONS_9)

    row("Мин стоимость ", e_min_price, 0)
    row("Макс стоимость ", e_max_price, 1)
    row("Мин площадь ", e_min_area, 2)
    row("Макс площадь ", e_max_area, 3)
    row("Комнатность ", e_rooms, 4)
    row("Сколько идти до метро ", e_to_metro, 5)
    row("Район ", cb_region, 6)

    # результаты
    result_frame = tk.Frame(card, bg="white")
    result_frame.pack(padx=16, pady=(6, 14), fill="both", expand=True)

    cols = ("region_of_moscow", "price", "total_area", "number_of_rooms", "min_to_metro")
    tree = ttk.Treeview(result_frame, columns=cols, show="headings", height=8)
    tree.heading("region_of_moscow", text="Район")
    tree.heading("price", text="Цена, ₽")
    tree.heading("total_area", text="Площадь")
    tree.heading("number_of_rooms", text="Комнат")
    tree.heading("min_to_metro", text="Мин. до метро")

    tree.column("region_of_moscow", width=90, anchor="center")
    tree.column("price", width=120, anchor="e")
    tree.column("total_area", width=90, anchor="center")
    tree.column("number_of_rooms", width=80, anchor="center")
    tree.column("min_to_metro", width=110, anchor="center")

    yscroll = ttk.Scrollbar(result_frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=yscroll.set)
    tree.pack(side="left", fill="both", expand=True)
    yscroll.pack(side="right", fill="y")

    status = tk.Label(card, text="Введите фильтры и нажмите «Поиск».", bg="white", fg="#555", font=("Segoe UI", 10))
    status.pack(pady=(0, 10))

    def do_search():
        try:
            # Преобразуем значения, если они пустые, то присваиваем None
            min_price = _to_float(e_min_price.get()) if e_min_price.get() else None
            max_price = _to_float(e_max_price.get()) if e_max_price.get() else None
            min_area = _to_float(e_min_area.get()) if e_min_area.get() else None
            max_area = _to_float(e_max_area.get()) if e_max_area.get() else None
            rooms = _to_int(e_rooms.get()) if e_rooms.get() else None
            max_to_metro = _to_int(e_to_metro.get()) if e_to_metro.get() else None

            # Проверка на положительность чисел, если они введены
            if any(val is not None and val <= 0 for val in [min_price, max_price, min_area, max_area, rooms, max_to_metro]):
                raise ValueError("Введите положитлеьное значение.")

        except ValueError as e:
            messagebox.showerror("Ошибка", f"Проверь числа: {str(e)}")
            return


        region = region_var.get()

        f = df.copy()

        if min_price is not None:
            f = f[f["price"] >= min_price]
        if max_price is not None:
            f = f[f["price"] <= max_price]
        if min_area is not None:
            f = f[f["total_area"] >= min_area]
        if max_area is not None:
            f = f[f["total_area"] <= max_area]
        if rooms is not None:
            f = f[f["number_of_rooms"] == rooms]
        if max_to_metro is not None:
            f = f[f["min_to_metro"] <= max_to_metro]
        if region != "Любой":
            f = f[f["region_of_moscow"] == region]

        # пишем историю
        add_query(SearchQuery(
            min_price=min_price,
            max_price=max_price,
            min_area=min_area,
            max_area=max_area,
            rooms=rooms,
            max_to_metro=max_to_metro,
            region=region
        ))

        # очищаем таблицу
        for item in tree.get_children():
            tree.delete(item)

        if f.empty:
            status.config(text="Ничего не найдено по заданным условиям.")
            return

        # показываем первые 200 строк, чтобы окно не лагало
        f_show = f[["region_of_moscow", "price", "total_area", "number_of_rooms", "min_to_metro"]].head(200)

        for _, row in f_show.iterrows():
            tree.insert("", "end", values=(
                row["region_of_moscow"],
                int(row["price"]),
                float(row["total_area"]),
                int(row["number_of_rooms"]),
                int(row["min_to_metro"])
            ))

        status.config(text=f"Найдено: {len(f)} (показано: {len(f_show)}).")

    btn = tk.Button(card, text="Поиск", command=do_search, bg="#2ecc71", fg="white",
                    font=("Segoe UI", 12, "bold"), bd=0, padx=18, pady=10)
    btn.pack(pady=(0, 14))


def open_avg_price_window(root: tk.Tk):
    df = load_apartments()

    win = tk.Toplevel(root)
    win.title("Средняя цена по районам")
    _center(win, 520, 240)
    win.configure(bg="#f3f5f7")

    card = tk.Frame(win, bg="white", bd=1, relief="solid")
    card.pack(padx=16, pady=16, fill="both", expand=True)

    tk.Label(card, text="Выбери район", bg="white", font=("Segoe UI", 14, "bold")).pack(pady=(14, 8))

    region_var = tk.StringVar(value=REGIONS_9[0])
    cb = ttk.Combobox(card, textvariable=region_var, state="readonly", values=REGIONS_9)
    cb.pack(pady=6)

    out = tk.Label(card, text="", bg="white", font=("Segoe UI", 12))
    out.pack(pady=10)

    def calc():
        r = region_var.get()
        val = average_price_by_region(df, r)
        if val != val:  # NaN
            out.config(text="Нет данных по району.")
        else:
            out.config(text=f"Средняя цена в {r}: {val:,.0f} ₽".replace(",", " "))

    tk.Button(card, text="Посчитать", command=calc, bg="#27ae60", fg="white",
              font=("Segoe UI", 11, "bold"), bd=0, padx=14, pady=8).pack(pady=(6, 14))

    calc()


def open_district_info_window(root: tk.Tk):
    win = tk.Toplevel(root)
    win.title("Районы и их преимущества")
    _center(win, 620, 450)
    win.configure(bg="#f3f5f7")

    card = tk.Frame(win, bg="white", bd=1, relief="solid")
    card.pack(padx=16, pady=16, fill="both", expand=True)

    tk.Label(card, text="Выбери район", bg="white", font=("Segoe UI", 14, "bold")).pack(pady=(14, 8))

    region_var = tk.StringVar(value=REGIONS_9[0])
    cb = ttk.Combobox(card, textvariable=region_var, state="readonly", values=REGIONS_9)
    cb.pack(pady=6)

    text = tk.Text(card, height=8, wrap="word", font=("Segoe UI", 11))
    text.pack(padx=12, pady=12, fill="both", expand=True)

    def show():
        r = region_var.get()
        info = get_district_info(r)
        text.delete("1.0", "end")
        text.insert("1.0", f"{r}\n\n{info}")

    tk.Button(card, text="Показать", command=show, bg="#27ae60", fg="white",
              font=("Segoe UI", 11, "bold"), bd=0, padx=14, pady=8).pack(pady=(0, 14))

    show()


def open_history_window(root: tk.Tk):
    win = tk.Toplevel(root)
    win.title("История поиска")
    _center(win, 760, 450)
    win.configure(bg="#f3f5f7")

    card = tk.Frame(win, bg="white", bd=1, relief="solid")
    card.pack(padx=16, pady=16, fill="both", expand=True)

    tk.Label(card, text="История запросов", bg="white", font=("Segoe UI", 14, "bold")).pack(pady=(14, 8))

    cols = ("min_price", "max_price", "min_area", "max_area", "rooms", "max_to_metro", "region")
    tree = ttk.Treeview(card, columns=cols, show="headings", height=10)
    headers = {
        "min_price": "Мин цена",
        "max_price": "Макс цена",
        "min_area": "Мин площ.",
        "max_area": "Макс площ.",
        "rooms": "Комнат",
        "max_to_metro": "До метро (<=)",
        "region": "Район",
    }
    for c in cols:
        tree.heading(c, text=headers[c])
        tree.column(c, width=100, anchor="center")
    tree.column("region", width=90)

    tree.pack(padx=12, pady=12, fill="both", expand=True)

    def refresh():
        for item in tree.get_children():
            tree.delete(item)
        for q in get_history():
            tree.insert("", "end", values=(
                "" if q.min_price is None else int(q.min_price),
                "" if q.max_price is None else int(q.max_price),
                "" if q.min_area is None else q.min_area,
                "" if q.max_area is None else q.max_area,
                "" if q.rooms is None else q.rooms,
                "" if q.max_to_metro is None else q.max_to_metro,
                q.region,
            ))

    tk.Button(card, text="Обновить", command=refresh, bg="#3498db", fg="white",
              font=("Segoe UI", 11, "bold"), bd=0, padx=14, pady=8).pack(pady=(0, 14))
    refresh()


def open_rating_window(root: tk.Tk):
    df = load_apartments()
    rating = rating_regions_by_avg_price(df)

    win = tk.Toplevel(root)
    win.title("Рейтинг районов")
    _center(win, 520, 360)
    win.configure(bg="#f3f5f7")

    card = tk.Frame(win, bg="white", bd=1, relief="solid")
    card.pack(padx=16, pady=16, fill="both", expand=True)

    tk.Label(card, text="Рейтинг районов по средней цене", bg="white", font=("Segoe UI", 14, "bold")).pack(pady=(14, 8))

    cols = ("rank", "region_of_moscow", "avg_price")
    tree = ttk.Treeview(card, columns=cols, show="headings", height=10)
    tree.heading("rank", text="№")
    tree.heading("region_of_moscow", text="Район")
    tree.heading("avg_price", text="Средняя цена, ₽")
    tree.column("rank", width=50, anchor="center")
    tree.column("region_of_moscow", width=100, anchor="center")
    tree.column("avg_price", width=180, anchor="e")
    tree.pack(padx=12, pady=12, fill="both", expand=True)

    for _, r in rating.iterrows():
        tree.insert("", "end", values=(int(r["rank"]), r["region_of_moscow"], f"{r['avg_price']:,.0f}".replace(",", " ")))

    tk.Label(card, text="* Рассчитано на 2024 .", bg="white", fg="#666",
             font=("Segoe UI", 10)).pack(pady=(0, 12))


def open_prediction_window(root: tk.Tk):
    df = load_apartments()
    forecast = simple_price_forecast(df)

    win = tk.Toplevel(root)
    win.title("Прогнозирование цен")
    _center(win, 660, 380)
    win.configure(bg="#f3f5f7")

    card = tk.Frame(win, bg="white", bd=1, relief="solid")
    card.pack(padx=16, pady=16, fill="both", expand=True)

    tk.Label(card, text=" Прогноз по средней цены ", bg="white",
             font=("Segoe UI", 14, "bold")).pack(pady=(14, 6))

    tk.Label(card, text="Средняя цена по району + 7% условного роста.",
             bg="white", fg="#666", font=("Segoe UI", 10)).pack(pady=(0, 10))

    cols = ("region_of_moscow", "avg_price_now", "avg_price_forecast")
    tree = ttk.Treeview(card, columns=cols, show="headings", height=10)
    tree.heading("region_of_moscow", text="Район")
    tree.heading("avg_price_now", text="Средняя сейчас, ₽")
    tree.heading("avg_price_forecast", text="Прогноз, ₽")
    tree.column("region_of_moscow", width=100, anchor="center")
    tree.column("avg_price_now", width=180, anchor="e")
    tree.column("avg_price_forecast", width=180, anchor="e")
    tree.pack(padx=12, pady=12, fill="both", expand=True)

    for _, r in forecast.iterrows():
        tree.insert("", "end", values=(
            r["region_of_moscow"],
            f"{r['avg_price_now']:,.0f}".replace(",", " "),
            f"{r['avg_price_forecast']:,.0f}".replace(",", " "),
        ))


# ---------- main window ----------
def main():
    root = tk.Tk()
    root.title("Анализ рынка недвижимости в Москве")
    root.geometry("520x640")
    root.configure(bg="#f3f5f7")

    tk.Label(root, text="Анализ рынка недвижимости", bg="#f3f5f7",
             font=("Segoe UI", 18, "bold")).pack(pady=(18, 6))
    tk.Label(root, text="Город Москва", bg="#f3f5f7",
             font=("Segoe UI", 11), fg="#666").pack(pady=(0, 12))

    panel = tk.Frame(root, bg="#f3f5f7")
    panel.pack(padx=18, pady=10, fill="both", expand=True)

    def big_btn(text, color, cmd):
        return tk.Button(panel, text=text, command=cmd, bg=color, fg="white",
                         font=("Segoe UI", 14, "bold"), bd=0, padx=18, pady=14)

    big_btn("Поиск квартиры", "#2ecc71", lambda: open_search_window(root)).pack(fill="x", pady=8)
    big_btn("Средняя цена по районам", "#2ecc71", lambda: open_avg_price_window(root)).pack(fill="x", pady=8)
    big_btn("Районы и их преимущества", "#2ecc71", lambda: open_district_info_window(root)).pack(fill="x", pady=8)
    big_btn("Прогнозирование цен", "#2ecc71", lambda: open_prediction_window(root)).pack(fill="x", pady=8)
    big_btn("История поиска", "#3498db", lambda: open_history_window(root)).pack(fill="x", pady=8)
    big_btn("Рейтинг районов", "#9b59b6", lambda: open_rating_window(root)).pack(fill="x", pady=8)
    big_btn("Выход", "#e74c3c", root.destroy).pack(fill="x", pady=(18, 8))
    # В основной интерфейс добавляем кнопку:
   

    root.mainloop()




import tkinter as tk
from tkinter import ttk, messagebox

# Pre-set values for the rental prices based on the district and the number of rooms
price_data = {
    "ЦАО": {
        1: "~64,000 – 75,000",
        2: "~99,000 – 135,000",
        3: "~136,000 – 180,000",
        4: "~200,000+"
    },
    "ЗАО": {
        1: "~41,000 – 50,000",
        2: "~48,000 – 60,000",
        3: "~62,000 – 85,000",
        4: "~90,000+"
    },
    "ЮЗАО": {
        1: "~40,000 – 50,000",
        2: "~45,000 – 65,000",
        3: "~54,000 – 85,000",
        4: "~90,000+"
    },
    "САО": {
        1: "~40,000 – 50,000",
        2: "~46,000 – 60,000",
        3: "~58,000 – 90,000",
        4: "~95,000+"
    },
    "СЗАО": {
        1: "~35,000 – 48,000",
        2: "~42,000 – 58,000",
        3: "~54,000 – 85,000",
        4: "~90,000+"
    },
    "ЮАО": {
        1: "~32,000 – 45,000",
        2: "~39,000 – 58,000",
        3: "~47,000 – 80,000",
        4: "~85,000+"
    },
    "СВАО": {
        1: "~33,000 – 45,000",
        2: "~38,000 – 55,000",
        3: "~46,000 – 78,000",
        4: "~85,000+"
    },
    "ЮВАО": {
        1: "~32,000 – 46,000",
        2: "~40,000 – 60,000",
        3: "~49,000 – 85,000",
        4: "~90,000+"
    },
    "ВАО": {
        1: "~30,000 – 44,000",
        2: "~36,000 – 55,000",
        3: "~44,000 – 75,000",
        4: "~80,000+"
    }
}

def open_rent_calculator_window(root: tk.Tk):
    win = tk.Toplevel(root)
    win.title("Калькулятор аренды")
    win.geometry("520x380")  # Size for the rent calculator window
    win.configure(bg="#f3f5f7")

    card = tk.Frame(win, bg="white", bd=1, relief="solid")
    card.pack(padx=16, pady=16, fill="both", expand=True)

    tk.Label(card, text="Калькулятор аренды", bg="white", font=("Segoe UI", 14, "bold")).pack(pady=(14, 8))

    form = tk.Frame(card, bg="white")
    form.pack(padx=16, pady=10, fill="x")

    def row(label, widget, r):
        tk.Label(form, text=label, bg="white", font=("Segoe UI", 10)).grid(row=r, column=0, sticky="w", pady=6)
        widget.grid(row=r, column=1, sticky="ew", pady=6, padx=(10, 0))
        form.grid_columnconfigure(1, weight=1)

    # Entry fields for rent calculation
    e_rooms = ttk.Combobox(form, values=[1, 2, 3, 4], state="readonly")
    e_region = ttk.Combobox(form, values=list(price_data.keys()), state="readonly")

    row("Количество комнат:", e_rooms, 0)
    row("Район:", e_region, 1)

    out = tk.Label(card, text="Ежемесячный платёж: ", bg="white", font=("Segoe UI", 12))
    out.pack(pady=10)

    def calculate_rent():
        try:
            rooms = int(e_rooms.get())
            region = e_region.get()
        except ValueError:
            messagebox.showerror("Ошибка", "Пожалуйста, выберите корректные значения.")
            return

        if region not in price_data:
            messagebox.showerror("Ошибка", "Выберите корректный район.")
            return

        # Get the price range for the selected district and room count
        price_range = price_data.get(region, {}).get(rooms)

        if not price_range:
            out.config(text="Не найдено данных для этих параметров.")
        else:
            out.config(text=f"Цена аренды: {price_range}")

    tk.Button(card, text="Рассчитать", command=calculate_rent, bg="#27ae60", fg="white",
              font=("Segoe UI", 11, "bold"), bd=0, padx=14, pady=8).pack(pady=(6, 14))






# ---------- Mortgage calculator ----------
def open_mortgage_calculator_window(root: tk.Tk):
    win = tk.Toplevel(root)
    win.title("Калькулятор ипотеки")
    _center(win, 520, 380)
    win.configure(bg="#f3f5f7")

    card = tk.Frame(win, bg="white", bd=1, relief="solid")
    card.pack(padx=16, pady=16, fill="both", expand=True)

    tk.Label(card, text="Калькулятор ипотеки", bg="white", font=("Segoe UI", 14, "bold")).pack(pady=(14, 8))

    form = tk.Frame(card, bg="white")
    form.pack(padx=16, pady=10, fill="x")

    def row(label, widget, r):
        tk.Label(form, text=label, bg="white", font=("Segoe UI", 10)).grid(row=r, column=0, sticky="w", pady=6)
        widget.grid(row=r, column=1, sticky="ew", pady=6, padx=(10, 0))
        form.grid_columnconfigure(1, weight=1)

    # Entry fields for mortgage calculation
    e_loan_amount = ttk.Entry(form)
    e_interest_rate = ttk.Entry(form)
    e_loan_term = ttk.Entry(form)
    e_down_payment = ttk.Entry(form)  # Down payment input field

    row("Сумма кредита (₽):", e_loan_amount, 0)
    row("Процентная ставка (%):", e_interest_rate, 1)
    row("Срок кредита (лет):", e_loan_term, 2)
    row("Первоначальный взнос (%):", e_down_payment, 3)  # Label for down payment

    out = tk.Label(card, text="Ежемесячный платёж: ", bg="white", font=("Segoe UI", 12))
    out.pack(pady=10)

    def calculate_mortgage():
        try:
            loan_amount = float(e_loan_amount.get())
            interest_rate = float(e_interest_rate.get()) / 100 / 12  # Monthly interest rate
            loan_term = int(e_loan_term.get()) * 12  # Loan term in months
            down_payment_percentage = float(e_down_payment.get())  # Direct percentage value, not divided by 100 yet
        except ValueError:
            messagebox.showerror("Ошибка", "Пожалуйста, введите корректные значения.")
            return

        # Validate input to ensure values are within expected ranges
        if loan_amount <= 0 or interest_rate <= 0 or loan_term <= 0 or down_payment_percentage < 0 or down_payment_percentage > 100:
            messagebox.showerror("Ошибка", "Пожалуйста, убедитесь, что все значения положительные и корректные.")
            return

        # Calculate the down payment and remaining loan amount
        down_payment = loan_amount * (down_payment_percentage / 100)  # Convert to decimal
        remaining_loan = loan_amount - down_payment  # Loan principal after down payment

        # Mortgage formula: M = P * [r(1+r)^n] / [(1+r)^n - 1]
        numerator = interest_rate * (1 + interest_rate) ** loan_term
        denominator = (1 + interest_rate) ** loan_term - 1
        monthly_payment = remaining_loan * numerator / denominator

        out.config(text=f"Ежемесячный платёж: {monthly_payment:,.2f} ₽")

    tk.Button(card, text="Рассчитать", command=calculate_mortgage, bg="#27ae60", fg="white",
              font=("Segoe UI", 11, "bold"), bd=0, padx=14, pady=8).pack(pady=(6, 14))


# ---------- main window ----------
def main():
    root = tk.Tk()
    root.title("Анализ рынка недвижимости в Москве")
    root.geometry("520x640")
    root.configure(bg="#f3f5f7")

    tk.Label(root, text="Анализ рынка недвижимости", bg="#f3f5f7",
             font=("Segoe UI", 18, "bold")).pack(pady=(18, 6))
    tk.Label(root, text="Город Москва", bg="#f3f5f7",
             font=("Segoe UI", 11), fg="#666").pack(pady=(0, 12))

    panel = tk.Frame(root, bg="#f3f5f7")
    panel.pack(padx=18, pady=10, fill="both", expand=True)

    def big_btn(text, color, cmd):
        return tk.Button(panel, text=text, command=cmd, bg=color, fg="white",
                         font=("Segoe UI", 14, "bold"), bd=0, padx=18, pady=14)

    big_btn("Поиск квартиры", "#2ecc71", lambda: open_search_window(root)).pack(fill="x", pady=8)
    big_btn("Средняя цена по районам", "#2ecc71", lambda: open_avg_price_window(root)).pack(fill="x", pady=8)
    big_btn("Районы и их преимущества", "#2ecc71", lambda: open_district_info_window(root)).pack(fill="x", pady=8)
    big_btn("Прогнозирование цен", "#2ecc71", lambda: open_prediction_window(root)).pack(fill="x", pady=8)
    big_btn("История поиска", "#3498db", lambda: open_history_window(root)).pack(fill="x", pady=8)
    big_btn("Рейтинг районов", "#9b59b6", lambda: open_rating_window(root)).pack(fill="x", pady=8)
    # Button for rent calculator
    big_btn("Калькулятор аренды", "#e67e22", lambda: open_rent_calculator_window(root)).pack(fill="x", pady=8)
    # Button for mortgage calculator
    big_btn("Калькулятор ипотеки", "#e67e22", lambda: open_mortgage_calculator_window(root)).pack(fill="x", pady=8)
    big_btn("Выход", "#e74c3c", root.destroy).pack(fill="x", pady=(18, 8))

    root.mainloop()

if __name__ == "__main__":
    main()
