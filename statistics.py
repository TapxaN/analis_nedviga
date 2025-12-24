import pandas as pd


def average_price_by_region(df: pd.DataFrame, region: str) -> float:
    # Фильтруем данные по региону
    part = df[df["region_of_moscow"] == region]
    
    # Если данных для региона нет, возвращаем 0.0 вместо NaN
    if part.empty:
        return 0.0  # Здесь мы заменяем NaN на 0.0
    
    # Вычисляем среднюю цену по району
    return float(part["price"].mean())



def rating_regions_by_avg_price(df: pd.DataFrame) -> pd.DataFrame:
    # Рейтинг районов по средней цене (убывание)
    g = df.groupby("region_of_moscow")["price"].mean().reset_index()
    g = g.rename(columns={"price": "avg_price"})
    g = g.sort_values("avg_price", ascending=False).reset_index(drop=True)
    g["rank"] = g.index + 1
    return g[["rank", "region_of_moscow", "avg_price"]]
