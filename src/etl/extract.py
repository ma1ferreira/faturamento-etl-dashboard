import pandas as pd
import yaml
from src.paths import CONFIG_PATH

def carregar_config(caminho=CONFIG_PATH) -> dict:
    with open(caminho, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
    
def extrair_dados(arquivo, config: dict | None = None) -> pd.DataFrame:
    config = config or carregar_config()

    try:
        df = pd.read_csv(arquivo, encoding="utf-8-sig")
    except UnicodeDecodeError:
        if hasattr(arquivo, "seek"):
            arquivo.seek(0)
        df = pd.read_csv(arquivo, encoding="latin-1")


    df.columns = df.columns.str.strip()
    df = df.drop(columns=[c for c in config.get("descartar", []) if c in df.columns])
    return df.rename(columns=config["renomear"])