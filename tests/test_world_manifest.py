import json
from pathlib import Path
import tempfile
import unittest

from movie_studio.world_manifest import building_layout, read_world, validate_world, world_digest


class WorldManifestTests(unittest.TestCase):
    def setUp(self):
        self.spec = {
            "schema_version": 1, "world_id": "aurora-outpost", "seed": 42,
            "rows": 3, "columns": 4, "spacing": 3.5,
            "min_height": 1.4, "max_height": 4.5,
        }

    def test_seed_and_stable_ids(self):
        a = building_layout(self.spec)
        self.assertEqual(a, building_layout(self.spec))
        b = building_layout({**self.spec, "seed": 43})
        self.assertEqual(len(a), 12)
        self.assertEqual([x["id"] for x in a], [x["id"] for x in b])
        self.assertNotEqual([x["height"] for x in a], [x["height"] for x in b])
        self.assertEqual(len({(x["x"], x["y"]) for x in a}), 12)

    def test_digest_canonical(self):
        self.assertEqual(world_digest(self.spec), world_digest(dict(reversed(list(self.spec.items())))))
        self.assertNotEqual(world_digest(self.spec), world_digest({**self.spec, "seed": 43}))
        self.assertEqual(world_digest({**self.spec, "spacing": 3}), world_digest({**self.spec, "spacing": 3.0}))

    def test_invalid_inputs(self):
        for change in (
            {"schema_version": True}, {"schema_version": 2}, {"world_id": "../x"},
            {"rows": 999}, {"seed": -1}, {"seed": False}, {"spacing": float("nan")},
            {"spacing": float("inf")}, {"max_height": 1}, {"unexpected": True},
            {"spacing": 10**400},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_world({**self.spec, **change})

    def test_file_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "world.json"
            path.write_text(json.dumps(self.spec), encoding="utf-8")
            self.assertEqual(read_world(path), validate_world(self.spec))
            path.write_text('{"seed": 1, "seed": 2}', encoding="utf-8")
            with self.assertRaises(ValueError):
                read_world(path)
            path.write_bytes(b" " * 4097)
            with self.assertRaises(ValueError):
                read_world(path)


if __name__ == "__main__":
    unittest.main()
