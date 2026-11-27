"""
AgniSense AI — Machine Learning Splitting Pipeline (Phase 4B)
Leakage-resistant spatial and temporal splitters for reproducible model evaluation.
Guarantees zero spatial autocorrelation leakage and zero temporal lookahead leakage.
"""

from typing import List, Dict, Any, Tuple, Set
import random
from datetime import datetime, timezone
import pandas as pd


class GroupedSpatialSplitter:
    """
    Partitions records by spatial group (e.g., facility ID or 0.1° geographic cell).
    Guarantees that observations from the same industrial facility or geographic cluster
    NEVER cross train, validation, and test partitions.
    """

    def __init__(self, train_ratio: float = 0.70, val_ratio: float = 0.15, seed: int = 42):
        self.train_ratio = train_ratio
        self.val_ratio = val_ratio
        self.test_ratio = 1.0 - (train_ratio + val_ratio)
        self.seed = seed

    def split_dataframe(
        self,
        df: pd.DataFrame,
        group_col: str = "split_group",
        label_col: str = "label"
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
        """
        Splits a pandas DataFrame by group_col while stratifying groups to ensure
        balanced class representation across partitions where feasible.
        """
        groups = df[group_col].unique().tolist()
        rng = random.Random(self.seed)
        rng.shuffle(groups)

        # For balanced allocation, inspect predominant class per group
        group_class_map = {}
        for g in groups:
            sub = df[df[group_col] == g]
            top_class = sub[label_col].mode().iloc[0] if len(sub) > 0 else "UNKNOWN"
            group_class_map[g] = top_class

        # Partition groups by class to maintain stratification across splits
        classes = sorted(list({c for c in group_class_map.values()}))
        train_groups: Set[str] = set()
        val_groups: Set[str] = set()
        test_groups: Set[str] = set()

        for c in classes:
            c_groups = [g for g in groups if group_class_map[g] == c]
            n_c = len(c_groups)
            if n_c == 1:
                # If only 1 group for a class, place in train
                train_groups.add(c_groups[0])
            elif n_c == 2:
                # 1 in train, 1 in test
                train_groups.add(c_groups[0])
                test_groups.add(c_groups[1])
            else:
                n_train = max(1, int(round(n_c * self.train_ratio)))
                n_val = max(1, int(round(n_c * self.val_ratio))) if n_c >= 4 else 0
                c_train = c_groups[:n_train]
                c_val = c_groups[n_train:n_train + n_val]
                c_test = c_groups[n_train + n_val:]
                if not c_test and len(c_train) > 1:
                    c_test = [c_train.pop()]

                train_groups.update(c_train)
                val_groups.update(c_val)
                test_groups.update(c_test)

        # Disjointness assertion (Zero spatial leakage guarantee)
        assert not (train_groups & val_groups), "Spatial leakage between train and val groups!"
        assert not (train_groups & test_groups), "Spatial leakage between train and test groups!"
        assert not (val_groups & test_groups), "Spatial leakage between val and test groups!"

        train_df = df[df[group_col].isin(train_groups)].copy()
        val_df = df[df[group_col].isin(val_groups)].copy()
        test_df = df[df[group_col].isin(test_groups)].copy()

        metadata = {
            "strategy": "GroupedSpatialSplitter",
            "seed": self.seed,
            "train_groups": sorted(list(train_groups)),
            "val_groups": sorted(list(val_groups)),
            "test_groups": sorted(list(test_groups)),
            "train_count": len(train_df),
            "val_count": len(val_df),
            "test_count": len(test_df),
        }

        return train_df, val_df, test_df, metadata


class TemporalSplitter:
    """
    Partitions records chronologically by acquisition datetime.
    Guarantees zero forward-looking temporal leakage.
    """

    def __init__(self, train_ratio: float = 0.70, val_ratio: float = 0.15):
        self.train_ratio = train_ratio
        self.val_ratio = val_ratio

    def split_dataframe(
        self,
        df: pd.DataFrame,
        time_col: str = "acq_datetime"
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
        sorted_df = df.sort_values(by=time_col).copy()
        n = len(sorted_df)
        n_train = max(1, int(round(n * self.train_ratio)))
        n_val = max(1, int(round(n * self.val_ratio)))

        train_df = sorted_df.iloc[:n_train].copy()
        val_df = sorted_df.iloc[n_train:n_train + n_val].copy()
        test_df = sorted_df.iloc[n_train + n_val:].copy()

        metadata = {
            "strategy": "TemporalSplitter",
            "train_date_range": [str(train_df[time_col].min()), str(train_df[time_col].max())],
            "val_date_range": [str(val_df[time_col].min()), str(val_df[time_col].max())] if len(val_df) > 0 else [],
            "test_date_range": [str(test_df[time_col].min()), str(test_df[time_col].max())] if len(test_df) > 0 else [],
            "train_count": len(train_df),
            "val_count": len(val_df),
            "test_count": len(test_df)
        }

        return train_df, val_df, test_df, metadata
