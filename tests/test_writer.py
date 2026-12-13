import json
import tempfile
import unittest
from pathlib import Path

from currelabot.sources.loader import load_src_configs
from currelabot.sources.writer import (
    build_source_dict,
    save_source_config,
    slugify_source_name,
)


class TestSourceWriter(unittest.TestCase):
    def test_slugify_source_name(self) -> None:
        self.assertEqual(slugify_source_name("  Remotive Jobs! "), "remotive_jobs")
        self.assertEqual(slugify_source_name("Mi / Portal 2026"), "mi_portal_2026")
        self.assertEqual(slugify_source_name("---"), "custom_source")

    def test_build_source_dict_valid(self) -> None:
        data = build_source_dict(
            name="Remotive",
            url="https://remotive.com/api/remote-jobs",
            mapping={"items_path": "jobs", "external_id": "id", "title": "title"},
            method="get",
            params={"limit": 10},
        )
        self.assertEqual(data["name"], "Remotive")
        self.assertEqual(data["method"], "GET")
        self.assertEqual(data["params"], {"limit": 10})
        self.assertTrue(data["enabled"])

    def test_build_source_dict_validations(self) -> None:
        base_mapping = {"items_path": "jobs"}

        with self.assertRaises(ValueError):
            build_source_dict(name="  ", url="https://ejemplo.com", mapping=base_mapping)

        with self.assertRaises(ValueError):
            build_source_dict(name="API", url="https://ejemplo.com", mapping=base_mapping, method="DELETE")

        with self.assertRaises(ValueError):
            build_source_dict(
                name="Jooble",
                url="https://es.jooble.org/api/{api_key}",
                mapping=base_mapping,
                method="POST",
            )

    def test_save_and_load_source_config(self) -> None:
        source_data = build_source_dict(
            name="Remotive Test",
            url="https://remotive.com/api/remote-jobs",
            mapping={"items_path": "jobs", "external_id": "id"},
            params={"limit": 5},
        )

        with tempfile.TemporaryDirectory() as tmp_dir:
            sources_dir = Path(tmp_dir)
            saved_path = save_source_config(source_data, sources_dir)

            self.assertEqual(saved_path.name, "remotive_test.json")
            self.assertTrue(saved_path.exists())

            with self.assertRaises(FileExistsError):
                save_source_config(source_data, sources_dir, overwrite=False)

            saved_path_overwrite = save_source_config(source_data, sources_dir, overwrite=True)
            self.assertEqual(saved_path_overwrite, saved_path)

            loaded_raw = json.loads(saved_path.read_text(encoding="utf-8"))
            self.assertEqual(loaded_raw["name"], "Remotive Test")

            configs = load_src_configs(sources_dir)
            self.assertEqual(len(configs), 1)
            self.assertEqual(configs[0].name, "Remotive Test")


if __name__ == "__main__":
    unittest.main()
