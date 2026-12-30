"""Rules that outrank the strategy. No profit target appears here on purpose:
a bot that is behind on a target would have to bet bigger to catch up."""
import config as c


def floor(start: float, recent_equity) -> float:
    """Lowest value we accept. Rises with the recent peak, never below 90% of the start."""
    peak = max([start, *list(recent_equity)[-c.PEAK_WINDOW:]])
    return (1 - c.MAX_LOSS) * peak


def must_halt(equity: float, start: float, recent_equity) -> bool:
    peak = floor(start, recent_equity) / (1 - c.MAX_LOSS)
    return equity <= peak * (1 - c.MAX_LOSS + c.HALT_BUFFER)


def exposure(equity: float, start: float, recent_equity) -> float:
    """1.0 at the peak, shrinking smoothly to 0 as equity falls to the floor."""
    cushion = (equity - floor(start, recent_equity)) / equity
    return max(0.0, min(1.0, c.CUSHION_MULT * cushion))
