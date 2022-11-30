# Module 4 — Intelligent Network Traffic Optimization

**Source:** `src/arcos/traffic.py`

## Responsibility

Compute routing weights across backends (possibly on different providers) each cycle,
and open a circuit breaker on backends that stay unhealthy.

## Weight computation

```
penalty(b) = latency_norm(b) + 10 × error_rate(b) + cost_weight × cost_norm(b)
score(b)   = −penalty(b) − 2 × predicted_risk(b)
weight(b)  = softmax(score / temperature)
```

`predicted_risk` comes from the Predictive Failure Engine's risk map for the same cycle,
so traffic moves away from a backend *before* it fails, not after.

## Circuit breaker

A backend whose error rate exceeds `error_threshold` for `trip_after` consecutive
observations gets weight 0 and `traffic.breaker_open`. One healthy observation closes it.

## Integration

Weights are published as `traffic.weights`. Apply them with your load balancer or
service mesh (Istio `VirtualService` weights, Envoy clusters, cloud LB target groups).
