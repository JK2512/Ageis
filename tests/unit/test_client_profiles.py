
import unittest
from decimal import Decimal

from aegis.agents import ClientProfileAgent, AllocationAgent


class ClientProfileTests(unittest.TestCase):

    def setUp(self):
        self.agent = ClientProfileAgent()

    def test_fifty_clients_have_distinct_policies(self):
        policies = []

        archetypes = ("CONSERVATIVE", "MODERATE", "GROWTH")

        for i in range(1, 51):
            policy = self.agent.policy_for(
                f"CLIENT-{i:03d}",
                archetypes[(i - 1) % 3],
            )

            policies.append((
                policy.risk_profile,
                policy.max_asset_risk,
                policy.max_single_asset_pct,
                policy.min_cash_pct,
                policy.allowed_asset_types,
            ))

        self.assertEqual(len(set(policies)), 50)

    def test_profile_generation_is_deterministic(self):
        first = self.agent.policy_for("CLIENT-017", "MODERATE")
        second = self.agent.policy_for("CLIENT-017", "MODERATE")

        self.assertEqual(first, second)

    def test_conservative_client_has_lower_risk_limit(self):
        policy = self.agent.policy_for(
            "CLIENT-001", "CONSERVATIVE"
        )

        self.assertEqual(policy.max_asset_risk, 2)

    def test_growth_client_has_higher_risk_limit(self):
        policy = self.agent.policy_for(
            "CLIENT-003", "GROWTH"
        )

        self.assertEqual(policy.max_asset_risk, 4)

    def test_all_generated_limits_are_valid(self):
        archetypes = ("CONSERVATIVE", "MODERATE", "GROWTH")

        for i in range(1, 51):
            policy = self.agent.policy_for(
                f"CLIENT-{i:03d}",
                archetypes[(i - 1) % 3],
            )

            self.assertGreaterEqual(
                policy.max_single_asset_pct, Decimal("0.30")
            )
            self.assertLessEqual(
                policy.max_single_asset_pct, Decimal("0.40")
            )
            self.assertGreaterEqual(
                policy.min_cash_pct, Decimal("0.10")
            )
            self.assertLess(
                policy.min_cash_pct, Decimal("1")
            )

    def test_allocation_respects_individual_client_limits(self):
        allocation = AllocationAgent()

        for i in range(1, 51):
            archetype = ("CONSERVATIVE", "MODERATE", "GROWTH")[
                (i - 1) % 3
            ]

            policy = self.agent.policy_for(
                f"CLIENT-{i:03d}", archetype
            )

            weights = allocation.target_weights(policy)

            self.assertLessEqual(
                sum(weights.values(), Decimal("0")),
                Decimal("1") - policy.min_cash_pct,
            )

            for symbol, weight in weights.items():
                self.assertLessEqual(
                    weight, policy.max_single_asset_pct
                )


if __name__ == "__main__":
    unittest.main()
