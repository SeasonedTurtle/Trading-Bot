"""All the knobs. Change these only after a backtest, never mid-panic."""
CAPITAL = 1000.0          # dollars the bot manages, whatever the account balance is
UNIVERSE = ["SPY", "QQQ", "IWM", "EFA", "GLD", "TLT"]  # US, tech, small-cap, foreign, gold, bonds

# --- strategy ---
LOOKBACKS = (63, 126, 252)  # ~3, 6, 12 months of momentum, averaged
TREND_DAYS = 200            # only hold things above their 200-day average
TOP_N = 2
MAX_WEIGHT = 0.50           # max share of the money in one ETF
VOL_TARGET = 0.12           # yearly volatility aimed for; shrinks positions in wild markets
REBALANCE_DAYS = 5          # pick new holdings once a week

# --- risk (these override the strategy) ---
MAX_LOSS = 0.10             # floor = 90% of start, and 90% of the recent peak (it ratchets up)
PEAK_WINDOW = 126           # "recent" = ~6 months of trading days
CUSHION_MULT = 10           # full size at the peak, half size once half the cushion is gone
HALT_BUFFER = 0.02          # sell everything and stop 2% above the floor ($920 on $1000)
MIN_TRADE = 0.05            # ignore trades smaller than 5% of equity (saves costs)

# --- costs assumed in the backtest ---
COST_PER_SIDE = 0.0005      # 0.05% lost on every buy and every sell
