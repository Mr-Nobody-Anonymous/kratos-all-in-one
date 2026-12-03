---
name: nav2_waypoint
description: Route ground robot goals through ROS 2 Nav2 planners, costmaps, and collision monitor.
---

1. Resolve target object or coordinates in the `map` frame.
2. Clamp step distance and forward goal to `Ros2NavAdapter`.
3. Record navigation success or obstacle replan events.
