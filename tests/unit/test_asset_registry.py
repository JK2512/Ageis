
import unittest

from aegis.asset_registry import (
    AssetMetadata,
    AssetRegistry,
    create_default_registry,
)


class AssetRegistryTests(unittest.TestCase):

    def setUp(self):
        self.registry = create_default_registry()

    def test_registered_asset_resolves(self):
        asset = self.registry.resolve("SIM_BOND")
        self.assertEqual(asset.risk_level, 1)

    def test_unknown_asset_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.resolve("UNKNOWN")

    def test_duplicate_registration_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                AssetMetadata("SIM_BOND", "EQUITY", 1, "UNKNOWN")
            )

    def test_invalid_risk_level_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                AssetMetadata("TEST", "EQUITY", 8, "TECH")
            )

    def test_non_metadata_registration_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register({"symbol": "TEST"})

    def test_non_string_symbol_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                AssetMetadata(123, "EQUITY", 3, "TECH")
            )

    def test_empty_symbol_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                AssetMetadata("", "EQUITY", 3, "TECH")
            )

    def test_whitespace_symbol_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                AssetMetadata(" TEST ", "EQUITY", 3, "TECH")
            )

    def test_boolean_risk_level_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                AssetMetadata("TEST", "EQUITY", True, "TECH")
            )

    def test_non_integer_risk_level_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                AssetMetadata("TEST", "EQUITY", 2.5, "TECH")
            )

    def test_empty_asset_type_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                AssetMetadata("TEST", "", 3, "TECH")
            )

    def test_empty_sector_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                AssetMetadata("TEST", "EQUITY", 3, "")
            )

    def test_invalid_resolve_input_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.resolve(None)

    def test_all_assets_returns_immutable_snapshot(self):
        assets = self.registry.all_assets()
        self.assertIsInstance(assets, tuple)
        self.assertEqual(len(assets), 10)

    def test_none_asset_type_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                AssetMetadata("TEST", None, 3, "TECH")
            )

    def test_none_sector_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                AssetMetadata("TEST", "EQUITY", 3, None)
            )

    def test_whitespace_asset_type_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                AssetMetadata("TEST", "   ", 3, "TECH")
            )

    def test_whitespace_sector_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                AssetMetadata("TEST", "EQUITY", 3, "   ")
            )

    def test_risk_level_boundaries_are_enforced(self):
        for risk_level in (0, 6, -1):
            with self.subTest(risk_level=risk_level):
                with self.assertRaises(ValueError):
                    self.registry.register(
                        AssetMetadata(
                            "TEST", "EQUITY", risk_level, "TECH"
                        )
                    )

    def test_empty_lookup_symbol_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.resolve("")

    def test_whitespace_lookup_symbol_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.resolve("   ")

    def test_rejected_registration_does_not_modify_registry(self):
        before = self.registry.all_assets()

        with self.assertRaises(ValueError):
            self.registry.register(
                AssetMetadata("TEST", "EQUITY", True, "TECH")
            )

        self.assertEqual(self.registry.all_assets(), before)


if __name__ == "__main__":
    unittest.main()
