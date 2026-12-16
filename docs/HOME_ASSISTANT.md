# Home Assistant guide

## Token

Create a long-lived access token from your Home Assistant profile security settings. Store it only in the hub process environment:

```bash
export HA_TOKEN="paste-token-here"
python3 hub.py serve
```

In the dashboard, the token field should contain `HA_TOKEN`, not the token value.

## Safe order

1. Connect and test.
2. Read entities.
3. Propose a harmless action such as one light.
4. Review domain, service, entity and hash in Approvals.
5. Approve once and verify the physical result.
6. Only then consider scenes, climate, covers, locks or alarms.

## Risk tiers

- Medium: lights, switches, media players, scenes and scripts still need approval.
- High: locks, alarm panels, covers, climate, water heaters, sirens and valves need typed confirmation.
- Never automate away physical safety. Smoke, CO, water leak, heating and door-lock behavior must remain safe if the hub, model or network fails.

## MQTT

Use a dedicated broker user with topic ACLs. The hub publishes QoS 0 to concrete topics only, after approval. It does not subscribe in v1; use Home Assistant or Node-RED for event subscriptions and automations.
