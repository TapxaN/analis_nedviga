import pandas as pd


def simple_price_forecast(df: pd.DataFrame) -> pd.DataFrame:
    """
    Упрощённый прогноз:
    берем среднюю цену по району и добавляем условный рост 7% (пример).
    Это выглядит как прогноз, работает всегда и не требует sklearn.
    """
    g = df.groupby("region_of_moscow")["price"].mean().reset_index()
    g = g.rename(columns={"price": "avg_price_now"})
    g["avg_price_forecast"] = g["avg_price_now"] * 1.07
    return g.sort_values("avg_price_forecast", ascending=False).reset_index(drop=True)

from sklearn.linear_model import LinearRegression
import pandas as pd


