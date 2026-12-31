# Copyright 2026 IKU Solutions - Yan Chirino <yan.chirino@iku.solutions>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from unittest.mock import patch

from lxml import etree

from odoo.tests.common import TransactionCase


class TestInvoiceImport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.company = cls.env.ref("base.main_company")
        cls.purchase_journal = cls.env["account.journal"].search(
            [
                ("type", "=", "purchase"),
                ("company_id", "=", cls.company.id),
            ],
            limit=1,
        )
        cls.supplier = cls.env["res.partner"].create(
            {
                "name": "Test Supplier Colombia",
                "country_id": cls.env.ref("base.co").id,
                "is_company": True,
            }
        )

    def _create_purchase_move(self, move_type="in_invoice"):
        return self.env["account.move"].create(
            {
                "move_type": move_type,
                "journal_id": self.purchase_journal.id,
                "partner_id": self.supplier.id,
            }
        )

    def _import_invoice(self, move, xml):
        builder_class = type(self.env["account.edi.xml.ubl_21"])
        with patch.object(builder_class, "_import_invoice_ubl_cii", return_value=None):
            return self.env["l10n_co.dian.self.service"]._import_invoice_l10n_co(
                move,
                {"xml_tree": etree.fromstring(xml), "attachment": False},
            )

    def test_successful_import_stores_cufe_and_document_type(self):
        move = self._create_purchase_move()
        xml = (
            b'<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:'
            b'Invoice-2" xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:'
            b'CommonBasicComponents-2">'
            b"<cbc:ID>SUP-INV-1001</cbc:ID>"
            b"<cbc:ProfileID>DIAN 2.1</cbc:ProfileID>"
            b"<cbc:InvoiceTypeCode>01</cbc:InvoiceTypeCode>"
            b"<cbc:UUID>demo-cufe-1001</cbc:UUID></Invoice>"
        )

        result = self._import_invoice(move, xml)

        self.assertIsNone(result)
        self.assertEqual(move.l10n_co_edi_cufe_cude_ref, "demo-cufe-1001")
        self.assertEqual(move.l10n_latam_document_type_id.code, "01")
        self.assertEqual(move.name, "FE SUP-INV-1001")
        self.assertEqual(move.l10n_co_dian_status, "accepted")

    def test_credit_note_uses_its_own_cude(self):
        move = self._create_purchase_move("in_refund")
        xml = (
            b'<CreditNote xmlns="urn:oasis:names:specification:ubl:schema:xsd:'
            b'CreditNote-2" xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:'
            b'CommonBasicComponents-2" xmlns:cac="urn:oasis:names:specification:ubl:'
            b'schema:xsd:CommonAggregateComponents-2">'
            b"<cbc:ID>SUP-CN-1001</cbc:ID>"
            b"<cac:BillingReference><cac:InvoiceDocumentReference>"
            b"<cbc:UUID>referenced-invoice-cufe</cbc:UUID>"
            b"</cac:InvoiceDocumentReference></cac:BillingReference>"
            b"<cbc:UUID>demo-cude-1001</cbc:UUID></CreditNote>"
        )

        self._import_invoice(move, xml)

        self.assertEqual(move.l10n_co_edi_cufe_cude_ref, "demo-cude-1001")
        self.assertEqual(move.l10n_latam_document_type_id.code, "91")
        self.assertEqual(move.name, "NC SUP-CN-1001")

    def test_failed_import_returns_reason_without_writing(self):
        move = self._create_purchase_move()
        xml = (
            b'<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:'
            b'Invoice-2" xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:'
            b'CommonBasicComponents-2">'
            b"<cbc:ID>SUP-INV-1002</cbc:ID>"
            b"<cbc:InvoiceTypeCode>01</cbc:InvoiceTypeCode>"
            b"<cbc:UUID>demo-cufe-1002</cbc:UUID></Invoice>"
        )
        builder_class = type(self.env["account.edi.xml.ubl_21"])
        with patch.object(
            builder_class,
            "_import_invoice_ubl_cii",
            return_value="The XML cannot be imported",
        ):
            with patch.object(type(move), "write") as write:
                result = self.env["l10n_co.dian.self.service"]._import_invoice_l10n_co(
                    move,
                    {"xml_tree": etree.fromstring(xml), "attachment": False},
                )

        self.assertEqual(result, "The XML cannot be imported")
        write.assert_not_called()
