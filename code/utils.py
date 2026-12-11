"""Small helpers shared by the scripts."""
import pandas as pd
import config


def save_table(df: pd.DataFrame, name: str, index: bool = False, float_format="%.3f") -> None:
    """Write a table to output/tables/<name>.csv and .tex (the paper uses the .tex)."""
    config.TABLES.mkdir(parents=True, exist_ok=True)
    df.to_csv(config.TABLES / f"{name}.csv", index=index)
    df.to_latex(config.TABLES / f"{name}.tex", index=index, float_format=float_format,
                escape=True)
    print(f"  wrote output/tables/{name}.csv/.tex")
