import collections
from typing import Optional, Tuple
from processing import G2Y_VALUE, Y2R_VALUE

class ThresholdAlarm:
    def __init__(self,
                 T1: float = G2Y_VALUE,
                 T2: float = Y2R_VALUE,
                 persist: int = 1,
                 hysteresis: float = 0.5,
                 ewma_alpha: float = 0.0):
        """
        T1, T2: thresholds for WARN and CRIT
        persist: number of consecutive samples to confirm entry
        hysteresis: clear at (T - hysteresis)
        ewma_alpha: smoothing alpha, 0 disables
        """
        self.T1 = T1
        self.T2 = T2
        self.persist = persist
        self.hyst = hysteresis
        self.alpha = ewma_alpha

        self.state = "NORMAL"  # current alarm state
        self.recent_vals = collections.deque(maxlen=persist)
        self.ewma_val: Optional[float] = None

    def update(self, timestamp, value: float) -> Tuple[str, Optional[Tuple[str, str, float, float]]]:
        """
        Add a new data point and check for alarm transitions.

        Returns:
          state (str): current state after update
          event (tuple or None): (level, direction, raw_value, smoothed_value)
        """
        # Update EWMA smoothing
        if self.alpha > 0:
            if self.ewma_val is None:
                self.ewma_val = value
            else:
                self.ewma_val = self.alpha * value + (1 - self.alpha) * self.ewma_val
        else:
            self.ewma_val = value

        self.recent_vals.append(self.ewma_val)
        last_smooth = self.ewma_val
        T1_clear = self.T1 - self.hyst
        T2_clear = self.T2 - self.hyst

        event = None

        if self.state == "NORMAL":
            if len(self.recent_vals) == self.persist and all(v >= self.T2 for v in self.recent_vals):
                self.state = "CRIT"
                event = ("CRIT", "up", value, last_smooth)
            elif len(self.recent_vals) == self.persist and all(v >= self.T1 for v in self.recent_vals):
                self.state = "WARN"
                event = ("WARN", "up", value, last_smooth)

        elif self.state == "WARN":
            if len(self.recent_vals) == self.persist and all(v >= self.T2 for v in self.recent_vals):
                self.state = "CRIT"
                event = ("CRIT", "up", value, last_smooth)
            elif last_smooth <= T1_clear:
                self.state = "NORMAL"
                event = ("WARN", "down", value, last_smooth)

        elif self.state == "CRIT":
            if last_smooth <= T2_clear:
                self.state = "WARN" if last_smooth >= self.T1 else "NORMAL"
                event = ("CRIT", "down", value, last_smooth)

        return self.state, event
