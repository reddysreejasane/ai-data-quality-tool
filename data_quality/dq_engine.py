import pandas as pd
import numpy as np
import json
import yaml

class DataQualityEngine:
    def __init__(self, rules_path="rules.json", config_path="config.yaml"):
        self.rules = json.load(open(rules_path))
        self.config = yaml.safe_load(open(config_path))

    def validate_schema(self, df):
        required = self.rules["required_columns"]
        missing = [c for c in required if c not in df.columns]
        return missing

    def remove_missing(self, df):
        return df.dropna()

    def remove_duplicates(self, df):
        return df.drop_duplicates()

    def fix_labels(self, df):
        allowed = self.rules["allowed_labels"]
        df.loc[~df["label"].isin(allowed), "label"] = "neutral"
        return df

    def remove_outliers(self, df):
        zmax = self.config["max_zscore"]
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            z = np.abs((df[col] - df[col].mean()) / df[col].std())
            df = df[z < zmax]
        return df

    def run(self, df):
        report = {}

        missing = self.validate_schema(df)
        report["missing_columns"] = missing

        df = self.remove_missing(df)
        df = self.remove_duplicates(df)
        df = self.fix_labels(df)
        df = self.remove_outliers(df)

        return df, report
