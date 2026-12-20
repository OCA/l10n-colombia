# Copyright 2025 IKU Solutions - Yan Chirino <yan.chirino@iku.solutions>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api, fields, models


class CIIU(models.Model):
    _name = "l10n_co.ciiu"
    _description = "Clasificación de Actividades Económicas CIIU"
    _order = "code"
    _rec_name = "code"
    _rec_names_search = ("code", "description")

    @api.depends("code", "description")
    @api.depends_context("l10n_co_ciiu_shortname")
    def _compute_display_name(self):
        for record in self:
            if "l10n_co_ciiu_shortname" in self.env.context:
                record.display_name = record.code or ""
            else:
                record.display_name = f"{record.code} - {record.description}"

    code = fields.Char(string="Código", required=True, readonly=True)
    description = fields.Char(
        string="Descripción", required=True, readonly=True, translate=True
    )
    parent_id = fields.Many2one("l10n_co.ciiu", string="Padre", readonly=True)
    is_code = fields.Boolean(string="¿Es código?", readonly=True)
    active = fields.Boolean(string="Activo", default=True)
