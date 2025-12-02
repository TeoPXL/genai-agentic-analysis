import pandas as pd

def analyze_data(file_path):
    df = pd.read_csv(file_path)
    # Just some pandas usage to trigger library detection
    return df.describe()
