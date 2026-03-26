import yaml
from pathlib import Path
from dataclasses import dataclass
from typing import Optional


@dataclass
class Rule:
    client_id: str
    resource: str
    algorithm: str
    limit: int
    window_seconds: int
    refill_rate: Optional[int] = None
    burst_capacity: Optional[int] = None


class RuleEngine:
    def __init__(self, config_path: Path):
        self.rules: list[Rule] = []
        self.default: Rule = None
        self._load_rules(config_path)

    def _load_rules(self, config_path: Path):
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        defaults = config.get('defaults', {})
        self.default = Rule(
            client_id="*",
            resource="*",
            algorithm=defaults.get('algorithm', 'sliding_window'),
            limit=defaults.get('limit', 100),
            window_seconds=defaults.get('window_seconds', 60)
        )

        for rule in config.get('rules', []):
            self.rules.append(Rule(
                client_id=rule['client_id'],
                resource=rule['resource'],
                algorithm=rule['algorithm'],
                limit=rule['limit'],
                window_seconds=rule.get('window_seconds', 60),
                refill_rate=rule.get('refill_rate', None),
                burst_capacity=rule.get('burst_capacity', None)
            ))

    def get_rule(self, client_id: str, resource: str) -> Rule:
        # 1. Exact match — client_id AND resource both match
        for rule in self.rules:
            if rule.client_id == client_id and rule.resource == resource:
                return rule

        # 2. Client match — client_id matches, resource is wildcard
        for rule in self.rules:
            if rule.client_id == client_id and rule.resource == "*":
                return rule

        # 3. Resource match — resource matches, client_id is wildcard
        for rule in self.rules:
            if rule.client_id == "*" and rule.resource == resource:
                return rule

        # 4. Nothing matched — return default
        return self.default

    def list_rules(self) -> dict:
        return {
            "default": {
                "algorithm": self.default.algorithm,
                "limit": self.default.limit,
                "window_seconds": self.default.window_seconds,
            },
            "rules": [
                {
                    "client_id": r.client_id,
                    "resource": r.resource,
                    "algorithm": r.algorithm,
                    "limit": r.limit,
                    "window_seconds": r.window_seconds,
                    "refill_rate": r.refill_rate,
                    "burst_capacity": r.burst_capacity,
                }
                for r in self.rules
            ]
        }
