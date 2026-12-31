# Copyright 2026 IKU Solutions - Yan Chirino <yan.chirino@iku.solutions>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestL10nCoWithholdingAdvance(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.debit_account = cls.company_data["default_account_expense"]
        cls.credit_account = cls.company_data["default_account_revenue"]
        cls.icp = cls.env["ir.config_parameter"].sudo()

    def _enable_withholding(self, rate=1.2):
        self.icp.set_bool("l10n_co_withholding_advance.enabled", True)
        self.icp.set_int(
            "l10n_co_withholding_advance.debit_account_id", self.debit_account.id
        )
        self.icp.set_int(
            "l10n_co_withholding_advance.credit_account_id", self.credit_account.id
        )
        self.icp.set_float("l10n_co_withholding_advance.rate", rate)

    def _withholding_lines(self, move, account):
        return move.line_ids.filtered(
            lambda line: line.display_type == "tax" and line.account_id == account
        )

    def test_disabled_does_not_create_withholding_lines(self):
        self.icp.set_bool("l10n_co_withholding_advance.enabled", False)
        invoice = self._create_invoice_one_line(price_unit=1000.0, tax_ids=[])
        self.assertFalse(self._withholding_lines(invoice, self.debit_account))
        self.assertFalse(self._withholding_lines(invoice, self.credit_account))

    @mute_logger("odoo.addons.l10n_co_withholding_advance.models.account_move")
    def test_invoice_creates_debit_and_credit_lines(self):
        self._enable_withholding(rate=1.2)
        invoice = self._create_invoice_one_line(price_unit=1000.0, tax_ids=[])
        debit_line = self._withholding_lines(invoice, self.debit_account)
        credit_line = self._withholding_lines(invoice, self.credit_account)
        self.assertEqual(len(debit_line), 1)
        self.assertEqual(len(credit_line), 1)
        self.assertAlmostEqual(debit_line.debit, 12.0)
        self.assertAlmostEqual(debit_line.credit, 0.0)
        self.assertAlmostEqual(credit_line.credit, 12.0)
        self.assertAlmostEqual(credit_line.debit, 0.0)

    @mute_logger("odoo.addons.l10n_co_withholding_advance.models.account_move")
    def test_refund_inverts_debit_and_credit(self):
        self._enable_withholding(rate=1.2)
        refund = self._create_invoice_one_line(
            move_type="out_refund", price_unit=1000.0, tax_ids=[]
        )
        debit_line = self._withholding_lines(refund, self.debit_account)
        credit_line = self._withholding_lines(refund, self.credit_account)
        self.assertEqual(len(debit_line), 1)
        self.assertEqual(len(credit_line), 1)
        self.assertAlmostEqual(debit_line.credit, 12.0)
        self.assertAlmostEqual(debit_line.debit, 0.0)
        self.assertAlmostEqual(credit_line.debit, 12.0)
        self.assertAlmostEqual(credit_line.credit, 0.0)

    @mute_logger("odoo.addons.l10n_co_withholding_advance.models.account_move")
    def test_amount_update_recomputes_withholding(self):
        self._enable_withholding(rate=1.2)
        invoice = self._create_invoice_one_line(price_unit=1000.0, tax_ids=[])
        invoice.invoice_line_ids.price_unit = 2000.0
        debit_line = self._withholding_lines(invoice, self.debit_account)
        credit_line = self._withholding_lines(invoice, self.credit_account)
        self.assertEqual(len(debit_line), 1)
        self.assertEqual(len(credit_line), 1)
        self.assertAlmostEqual(debit_line.debit, 24.0)
        self.assertAlmostEqual(credit_line.credit, 24.0)

    def test_settings_roundtrip(self):
        self._enable_withholding(rate=1.2)
        settings = self.env["res.config.settings"].create({})
        self.assertTrue(settings.l10n_co_withholding_advance_enabled)
        self.assertEqual(
            settings.l10n_co_withholding_advance_debit_id, self.debit_account
        )
        self.assertEqual(
            settings.l10n_co_withholding_advance_credit_id, self.credit_account
        )
        self.assertAlmostEqual(settings.l10n_co_withholding_advance_rate, 1.2)
