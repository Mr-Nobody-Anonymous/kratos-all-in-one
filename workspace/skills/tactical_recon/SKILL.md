---
name: tactical_recon
description: Coordinate multi-drone exploration, battery RTB thresholds, and hidden threat avoidance.
---

1. Assign `RETURN_TO_BASE` when drone battery drops below 25%.
2. Switch to `AVOID_THREATS` when threat zones exist in the world model.
3. Validate tactics inside `panopticon.BLADE` or `multi-agentic-drone` before live dispatch.
