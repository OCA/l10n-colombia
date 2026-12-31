# Copyright 2026 IKU Solutions - Yan Chirino <yan.chirino@iku.solutions>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import base64

from lxml import etree

from odoo.tests.common import TransactionCase


class TestEdiDecoder(TransactionCase):
    def test_dian_decoder_has_priority_and_callable(self):
        tree = etree.fromstring(
            b'<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:'
            b'Invoice-2" xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:'
            b'CommonBasicComponents-2"><cbc:ProfileID>DIAN 2.1</cbc:ProfileID>'
            b"</Invoice>"
        )

        decoder_info = self.env["account.move"]._get_edi_decoder(
            {"type": "xml", "xml_tree": tree}
        )

        self.assertEqual(decoder_info["priority"], 30)
        self.assertTrue(callable(decoder_info["decoder"]))
        self.assertEqual(decoder_info["decoder"].__name__, "_import_invoice_l10n_co")

    def test_attached_document_is_unwrapped_before_decoding(self):
        embedded_xml = (
            b'<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:'
            b'Invoice-2" xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:'
            b'CommonBasicComponents-2"><cbc:ProfileID>DIAN 2.1</cbc:ProfileID>'
            b"</Invoice>"
        )
        tree = etree.fromstring(
            b'<AttachedDocument xmlns="urn:oasis:names:specification:ubl:schema:xsd:'
            b'AttachedDocument-2" xmlns:cbc="urn:oasis:names:specification:ubl:'
            b'schema:xsd:CommonBasicComponents-2" '
            b'xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:'
            b'CommonAggregateComponents-2">'
            b"<cbc:ProfileID>DIAN 2.1</cbc:ProfileID>"
            b"<cac:Attachment><cbc:EmbeddedDocumentBinaryObject "
            b'mimeCode="application/xml">'
            + base64.b64encode(embedded_xml)
            + b"</cbc:EmbeddedDocumentBinaryObject></cac:Attachment></AttachedDocument>"
        )
        file_data = {"type": "xml", "xml_tree": tree}

        decoder_info = self.env["account.move"]._get_edi_decoder(file_data)

        self.assertEqual(etree.QName(file_data["xml_tree"]).localname, "Invoice")
        self.assertEqual(decoder_info["decoder"].__name__, "_import_invoice_l10n_co")
