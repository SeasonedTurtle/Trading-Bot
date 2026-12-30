"""What to hold. Pure functions: price history in, target weights out."""
import numpy as np
import pandas as pd
import config as c

MIN_HISTORY = max(max(c.LOOKBACKS) + 1, c.TREND_DAYS)


def target_weights(closes: pd.DataFrame) -> pd.Series:
    """Weights (0..MAX_WEIGHT, total <= 1) using only the rows given. Leftover is cash."""
    w = pd.Series(0.0, index=closes.columns)
    if len(closes) < MIN_HISTORY:
        return w
    last = closes.iloc[-1]
    momentum = sum(last / closes.iloc[-1 - n] - 1 for n in c.LOOKBACKS) / len(c.LOOKBACKS)
    trend = closes.iloc[-c.TREND_DAYS:].mean()
    ok = momentum[(momentum > 0) & (last > trend)]
    picks = ok.nlargest(c.TOP_N).index
    if len(picks) == 0:
        return w
    w[picks] = min(1 / c.TOP_N, c.MAX_WEIGHT)
    rets = closes.iloc[-64:].pct_change(fill_method=None).dropna()
    vol = (rets @ w).std() * np.sqrt(252)
    return w * min(1.0, c.VOL_TARGET / vol) if vol > 0 else w * 0
