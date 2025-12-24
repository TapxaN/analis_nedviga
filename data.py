import pandas as pd

CSV_FILE = "moscow_flats_dataset.csv"

REQUIRED_COLUMNS = [
    "price",
    "min_to_metro",
    "region_of_moscow",
    "total_area",
    "number_of_rooms",
]

REGIONS_9 = ["ЦАО", "ВАО", "ЮВАО", "ЮАО", "ЮЗАО", "ЗАО", "СЗАО", "САО", "СВАО"]

def load_apartments() -> pd.DataFrame:
    df = pd.read_csv(CSV_FILE)

    # Проверка наличия нужных колонок
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise KeyError(f"В CSV нет колонок: {missing}. Есть: {list(df.columns)}")

    # Удаляем строки с NaN в колонке 'region_of_moscow'
    df = df.dropna(subset=["region_of_moscow"])

    # Удаляем строки с NaN в других важных столбцах (например, 'price', 'min_to_metro', 'total_area', 'number_of_rooms')
    df = df.dropna(subset=["price", "min_to_metro", "total_area", "number_of_rooms"])

    # Приводим типы (чтобы фильтры работали)
    for col in ["price", "min_to_metro", "total_area", "number_of_rooms"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["region_of_moscow"] = df["region_of_moscow"].astype(str).str.strip()

    # Убираем строки с некорректными значениями в ключевых столбцах (например, если площадь или цена равны нулю)
    df = df[(df["price"] > 0) & (df["total_area"] > 0) & (df["number_of_rooms"] > 0)]

    return df
