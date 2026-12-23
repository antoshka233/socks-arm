# -*- coding: utf-8 -*-
"""Автоматизированные тесты АРМ «Бюро находок»."""
from __future__ import annotations

import csv
import shutil
import sqlite3
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT))

from app.db import AppError, Database, build_database
from app.services import SocksService, format_date


class BaseCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = Path(tempfile.mkdtemp(prefix="socks_test_"))
        cls.template = cls.tmp / "template.db"
        build_database(cls.template, force=True)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self) -> None:
        self.path = self.tmp / f"{self._testMethodName}.db"
        shutil.copy2(self.template, self.path)
        self.db = Database(self.path)
        self.svc = SocksService(self.db)

    def tearDown(self) -> None:
        self.db.close()

    def finding_data(self, **overrides) -> dict:
        data = {
            "found_date": format_date(date.today() - timedelta(days=10)),
            "found_time": "10:30",
            "location_type": "номер",
            "room_id": 18,
            "category_id": 1,
            "color": "чёрный",
            "size_cm": 27,
            "material": "хлопок",
            "pattern": "однотонный",
            "condition_state": "хороший",
            "has_pair": 0,
            "description": "Тестовая находка",
            "found_by": 2,
        }
        data.update(overrides)
        return data


class SchemaTests(BaseCase):
    def test_01_tables(self):
        tables = {row[0] for row in self.db.query(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        expected = {"category", "room", "guest", "staff", "stay", "storage_cell",
                    "finding", "claim", "processing", "finding_history"}
        self.assertEqual(tables, expected)

    def test_02_views(self):
        views = {row[0] for row in self.db.query(
            "SELECT name FROM sqlite_master WHERE type='view'")}
        self.assertEqual(views, {"v_finding_summary", "v_cell_occupancy",
                                 "v_zone_load", "v_claim_candidates"})

    def test_03_indexes(self):
        indexes = {row[0] for row in self.db.query(
            "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'")}
        self.assertGreaterEqual(len(indexes), 8)
        self.assertIn("idx_finding_status_date", indexes)
        self.assertIn("ux_finding_active_cell",
                      {row[0] for row in self.db.query(
                          "SELECT name FROM sqlite_master WHERE type='index'")})

    def test_04_triggers(self):
        triggers = {row[0] for row in self.db.query(
            "SELECT name FROM sqlite_master WHERE type='trigger'")}
        self.assertGreaterEqual(len(triggers), 8)
        self.assertIn("trg_finding_status_transition", triggers)
        self.assertIn("trg_claim_status_sync", triggers)

    def test_05_foreign_key_enforced(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute("PRAGMA foreign_keys = ON")
            self.db.connection.execute(
                "INSERT INTO finding (reg_number, found_date, found_time, location_type, "
                "room_id, category_id, color, size_cm, material, pattern, condition_state, "
                "found_by) VALUES ('НС-2026-9998', '2026-12-01', '10:00', 'номер', 999, "
                "1, 'чёрный', 27, 'хлопок', 'однотонный', 'хороший', 2)")

    def test_06_unique_finding_number(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute(
                "INSERT INTO finding (reg_number, found_date, found_time, location_type, "
                "room_id, category_id, color, size_cm, material, pattern, condition_state, "
                "found_by) VALUES ('НС-2026-0001', '2026-12-01', '10:00', 'номер', 18, "
                "1, 'чёрный', 27, 'хлопок', 'однотонный', 'хороший', 2)")

    def test_07_unique_category_code(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute(
                "INSERT INTO category (code, name) VALUES ('К-01', 'Дубликат категории')")

    def test_08_check_size_range(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute(
                "INSERT INTO finding (reg_number, found_date, found_time, location_type, "
                "room_id, category_id, color, size_cm, material, pattern, condition_state, "
                "found_by) VALUES ('НС-2026-9997', '2026-12-01', '10:00', 'номер', 18, "
                "1, 'чёрный', 99, 'хлопок', 'однотонный', 'хороший', 2)")

    def test_09_check_location_room_consistency(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute(
                "INSERT INTO finding (reg_number, found_date, found_time, location_type, "
                "room_id, category_id, color, size_cm, material, pattern, condition_state, "
                "found_by) VALUES ('НС-2026-9996', '2026-12-01', '10:00', 'бассейн', 18, "
                "1, 'чёрный', 27, 'хлопок', 'однотонный', 'хороший', 2)")

    def test_10_check_claim_status_finding(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute(
                "INSERT INTO claim (claim_number, created_date, guest_id, color, size_cm, "
                "delivery_method, status) VALUES ('ЗВ-2026-9999', '2026-12-01', 1, "
                "'чёрный', 27, 'курьер', 'подтверждена')")


class TriggerTests(BaseCase):
    def test_11_history_on_create(self):
        count = self.db.scalar("SELECT COUNT(*) FROM finding_history WHERE finding_id = 1")
        self.assertGreaterEqual(count, 1)

    def test_12_history_on_status_change(self):
        before = self.db.scalar("SELECT COUNT(*) FROM finding_history WHERE finding_id = 119")
        self.db.connection.execute(
            "UPDATE finding SET status='на обработке', updated_at=datetime('now','localtime') "
            "WHERE id=119")
        after = self.db.scalar("SELECT COUNT(*) FROM finding_history WHERE finding_id = 119")
        self.assertEqual(after, before + 1)

    def test_13_forbidden_transition(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute(
                "UPDATE finding SET status='выдана', storage_cell_id=1, "
                "stored_at='2026-01-01' WHERE id=119")

    def test_14_allowed_transition(self):
        self.db.connection.execute(
            "UPDATE finding SET status='на обработке', updated_at=datetime('now','localtime') "
            "WHERE id=119")
        status = self.db.scalar("SELECT status FROM finding WHERE id=119")
        self.assertEqual(status, "на обработке")

    def test_15_storage_requires_cell(self):
        self.db.connection.execute(
            "UPDATE finding SET status='на обработке', updated_at=datetime('now','localtime') "
            "WHERE id=119")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute(
                "UPDATE finding SET status='на хранении' WHERE id=119")

    def test_16_delete_guard(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute("DELETE FROM finding WHERE id=1")

    def test_17_unique_active_cell(self):
        first = self.db.query_one(
            "SELECT storage_cell_id FROM finding WHERE status='на хранении' AND storage_cell_id IS NOT NULL")
        second = self.db.query_one(
            "SELECT id FROM finding WHERE status='на хранении' AND storage_cell_id IS NOT NULL "
            "AND storage_cell_id <> ? LIMIT 1", (first["storage_cell_id"],))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute(
                "UPDATE finding SET storage_cell_id=? WHERE id=?",
                (first["storage_cell_id"], second["id"]))

    def test_18_claim_confirm_requires_storage(self):
        claim = self.db.query_one("SELECT id FROM claim WHERE status='на проверке' LIMIT 1")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute(
                "UPDATE claim SET status='подтверждена', finding_id=119 WHERE id=?",
                (claim["id"],))

    def test_19_claim_confirm_sync(self):
        claim = self.db.query_one("SELECT id FROM claim WHERE status='на проверке' LIMIT 1")
        finding = self.db.query_one(
            "SELECT id FROM finding WHERE status='на хранении' LIMIT 1")
        self.db.connection.execute(
            "UPDATE claim SET status='подтверждена', finding_id=? WHERE id=?",
            (finding["id"], claim["id"]))
        status = self.db.scalar("SELECT status FROM finding WHERE id=?", (finding["id"],))
        self.assertEqual(status, "забронирована")

    def test_20_claim_issue_sync(self):
        claim = self.db.query_one("SELECT id, finding_id FROM claim WHERE status='подтверждена' LIMIT 1")
        self.db.connection.execute(
            "UPDATE claim SET status='выдана' WHERE id=?", (claim["id"],))
        status = self.db.scalar("SELECT status FROM finding WHERE id=?", (claim["finding_id"],))
        self.assertEqual(status, "выдана")

    def test_21_claim_reject_returns_storage(self):
        claim = self.db.query_one("SELECT id, finding_id FROM claim WHERE status='подтверждена' LIMIT 1")
        self.db.connection.execute(
            "UPDATE claim SET status='отклонена' WHERE id=?", (claim["id"],))
        status = self.db.scalar("SELECT status FROM finding WHERE id=?", (claim["finding_id"],))
        self.assertEqual(status, "на хранении")

    def test_22_one_active_claim(self):
        finding = self.db.query_one("SELECT id FROM finding WHERE status='на хранении' LIMIT 1")
        first = self.db.query_one("SELECT id FROM claim WHERE status='на проверке' LIMIT 1")
        second = self.db.query_one(
            "SELECT id FROM claim WHERE status='на проверке' AND id <> ? LIMIT 1", (first["id"],))
        self.db.connection.execute(
            "UPDATE claim SET status='подтверждена', finding_id=? WHERE id=?",
            (finding["id"], first["id"]))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute(
                "UPDATE claim SET status='подтверждена', finding_id=? WHERE id=?",
                (finding["id"], second["id"]))

    def test_23_transaction_rollback(self):
        before = self.db.scalar("SELECT COUNT(*) FROM finding")
        with self.assertRaises(AppError):
            with self.db.transaction() as conn:
                conn.execute(
                    "INSERT INTO finding (reg_number, found_date, found_time, location_type, "
                    "room_id, category_id, color, size_cm, material, pattern, condition_state, "
                    "found_by) VALUES ('НС-2026-9995', '2026-12-01', '10:00', 'номер', 18, "
                    "1, 'чёрный', 27, 'хлопок', 'однотонный', 'хороший', 2)")
                raise AppError("Тестовый откат")
        after = self.db.scalar("SELECT COUNT(*) FROM finding")
        self.assertEqual(before, after)


class ServiceTests(BaseCase):
    def test_24_create_finding_creates_operations(self):
        finding_id = self.svc.create_finding(self.finding_data())
        operations = self.svc.get_processing(finding_id)
        self.assertEqual(len(operations), 4)
        self.assertEqual({o["operation"] for o in operations},
                         {"стирка", "дезинфекция", "сушка", "фотографирование"})
        self.assertEqual(self.svc.get_finding(finding_id)["status"], "зарегистрирована")

    def test_25_complete_operation(self):
        finding_id = self.svc.create_finding(self.finding_data())
        self.svc.start_processing(finding_id)
        operation = self.svc.get_processing(finding_id)[0]
        self.svc.complete_operation(operation["id"], format_date(date.today()), 5, "Готово")
        self.assertEqual(
            self.db.scalar("SELECT status FROM processing WHERE id=?", (operation["id"],)),
            "выполнена")

    def test_26_move_to_storage(self):
        finding_id = self.svc.create_finding(self.finding_data())
        self.svc.start_processing(finding_id)
        for operation in self.svc.get_processing(finding_id):
            self.svc.complete_operation(operation["id"], format_date(date.today()), 5, "Готово")
        cell = self.svc.available_cells()[0]
        self.svc.move_to_storage(finding_id, cell["cell_id"], format_date(date.today()))
        finding = self.svc.get_finding(finding_id)
        self.assertEqual(finding["status"], "на хранении")
        self.assertEqual(finding["cell_code"], cell["code"])

    def test_27_write_off(self):
        finding = self.db.query_one(
            "SELECT id FROM finding WHERE status='на хранении' AND id NOT IN "
            "(SELECT finding_id FROM claim WHERE finding_id IS NOT NULL AND status IN "
            "('подтверждена','выдана')) LIMIT 1")
        self.svc.write_off(finding["id"])
        self.assertEqual(self.svc.get_finding(finding["id"])["status"], "утилизирована")
        self.assertEqual(
            self.db.scalar("SELECT COUNT(*) FROM processing WHERE finding_id=? "
                           "AND operation='утилизация'", (finding["id"],)), 1)

    def test_28_operational_report(self):
        report = self.svc.operational_report()
        self.assertGreater(len(report.rows), 50)
        self.assertTrue(any(label == "Находок" for label, _ in report.summary))

    def test_29_summary_report(self):
        report = self.svc.summary_report("01.01.2026", "31.12.2026", "category")
        self.assertEqual(len(report.rows), 10)
        total = sum(row["findings"] for row in report.rows)
        self.assertEqual(total, 120)

    def test_30_problem_report(self):
        report = self.svc.problem_report("13.12.2026", "60", "Все зоны", "70")
        kinds = {row["kind"] for row in report.rows}
        self.assertIn("Находка", kinds)
        self.assertIn("Заявка", kinds)
        self.assertIn("Зона", kinds)

    def test_31_search_and_filters(self):
        rows = self.svc.list_findings(search="НС-2026-0025")
        self.assertEqual(len(rows), 1)
        combined = self.svc.list_findings(status="на хранении", category_id=1)
        self.assertTrue(all(r["status"] == "на хранении" and r["category_id"] == 1
                            for r in combined))

    def test_32_csv_export(self):
        report = self.svc.summary_report("01.01.2026", "31.12.2026", "category")
        path = self.tmp / "report.csv"
        report.export_csv(path)
        raw = path.read_bytes()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.reader(fh, delimiter=";"))
        self.assertEqual(rows[0][0], "Категория")
        self.assertEqual(len(rows), len(report.rows) + 1)

    def test_33_build_db_rebuild(self):
        path = self.tmp / "rebuilt.db"
        build_database(path, force=True)
        con = sqlite3.connect(path)
        try:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM finding").fetchone()[0], 120)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM claim").fetchone()[0], 60)
        finally:
            con.close()

    def test_34_validation_future_date(self):
        data = self.finding_data(found_date=format_date(date.today() + timedelta(days=1)))
        with self.assertRaises(AppError):
            self.svc.create_finding(data)

    def test_35_validation_bad_time(self):
        with self.assertRaises(AppError):
            self.svc.create_finding(self.finding_data(found_time="25:70"))

    def test_36_validation_room_required(self):
        with self.assertRaises(AppError):
            self.svc.create_finding(self.finding_data(location_type="номер", room_id=None))

    def test_37_claim_matching(self):
        candidates = self.svc.claim_candidates(60)
        self.assertTrue(candidates)
        self.assertEqual(max(c["match_percent"] for c in candidates), 100.0)

    def test_38_dashboard(self):
        data = self.svc.dashboard()
        self.assertEqual(data["findings"], 120)
        self.assertGreater(data["stored"], 0)
        self.assertGreater(data["claims"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
